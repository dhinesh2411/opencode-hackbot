# MCP servers

OpenCode reads both config files from `~/.config/opencode/`:

- `opencode.json` — flat `mcp.<name>` entries (core + browser/evidence servers)
- `opencode.jsonc` — `mcp.servers.<name>` V2 layout (`reburp`, `rea`,
  `proofframe`)

All servers are **local** (`type: "local"`). No hosted MCP or API token is
embedded in this repo.

## Status and dependencies

| MCP | Config file | Command (summary) | Dependency | On a fresh install |
|---|---|---|---|---|
| `memory` | `opencode.json` | `npx -y @modelcontextprotocol/server-memory` | Node | enabled, empty graph |
| `jadx` | `opencode.json` | `npx -y jadx-headless-mcp@latest` | Node | enabled |
| `chrome-devtools` | `opencode.json` | `npx -y chrome-devtools-mcp@latest` | Node + Chrome | enabled |
| `browsermcp` | `opencode.json` | `npx -y @browsermcp/mcp@latest` | Node + Chrome extension | enabled |
| `BurpMCP` | `opencode.json` | `java -jar <jar> --sse-url http://127.0.0.1:9876` | Java + PortSwigger MCP + running Burp | auto-disabled if jar missing |
| `playwright` | `opencode.json` | `npx -y @playwright/mcp@latest` | Node + Chromium browser | enabled if `npx` exists |
| `screenshot` | `opencode.json` | `uvx --with 'mcp<2' mcp-screenshot-server` | `uv` + X11 display (capture only) | enabled if `uvx` exists |
| `interceptor` | `opencode.json` | `interceptor mcp serve` | Interceptor CLI | auto-disabled if CLI not on PATH |
| `reburp` | `opencode.jsonc` | `uvx mcp-openapi-proxy` (OpenAPI → MCP bridge) | `uv` + Burp with the reburp extension | enabled if `uvx` exists; empty catalog until reburp answers |
| `rea` | `opencode.jsonc` | `npx -y rea-agents@6.7.0 mcp` | Node; JADX jar optional | enabled if `npx` exists |
| `proofframe` | `opencode.jsonc` | `<venv>/bin/python server.py` | local ProoFrame checkout | auto-disabled if path missing |

`scripts/render_config.py` performs the auto-disable at install time and prints
the reason. `scripts/mcp_status.py` shows the live picture at any time:

```bash
python3 ~/.config/opencode/scripts/mcp_status.py
```

To enable a server after installing its dependency, set `"enabled": true` in the
relevant config file (or remove the `"enabled": false` line) and restart OpenCode.

## Install hints

### memory

Nothing to install beyond Node. The installer creates
`~/.config/opencode/memory/memory.json` with `{"entities": [], "relations": []}`.
The graph is intentionally **not** copied from the old machine (it contains
engagement data).

### jadx / chrome-devtools / browsermcp

`npx` downloads them on first use. For BrowserMCP, install the Chrome extension
from <https://browsermcp.io>; it connects to the local MCP server.

### BurpMCP

The config expects the PortSwigger MCP proxy jar at
`~/hack/mcp-server/libs/mcp-proxy-all.jar` and a Burp instance exposing the MCP
extension on `127.0.0.1:9876`.

```bash
git clone https://github.com/PortSwigger/mcp-server.git ~/hack/mcp-server
cd ~/hack/mcp-server
./gradlew build          # or download a release jar
ls libs/mcp-proxy-all.jar
```

Load the extension in Burp, enable the MCP listener, then restart OpenCode.
If you keep the jar elsewhere, edit the `command` path in `opencode.json`
(it is rendered as `__HOME__/hack/mcp-server/libs/mcp-proxy-all.jar` from the
template).

### interceptor

Install the Interceptor CLI and browser extension, then either keep
`"interceptor mcp serve"` enabled or set `"enabled": false`. The template leaves
it enabled only if the `interceptor` binary is on PATH.

### playwright (real-browser automation)

`npx` fetches the server on first use; the browser binaries are a separate
download:

```bash
npx -y @playwright/mcp@latest            # 25 tools: navigate, click, snapshot, network, screenshot
npx playwright install chromium          # once, ~150 MB
```

It launches a persistent Chromium profile by default (logins survive restarts).
Add `--headless` to the `command` array for headless runs, or `--isolated` to
drop state between sessions. Use it when BrowserMCP needs a per-tab click, when
you need a clean browser profile, or for DOM/CORS/clickjacking validation.

### screenshot (capture + annotation)

```bash
uvx --with 'mcp<2' mcp-screenshot-server
```

`mcp<2` is pinned because the package still imports `mcp.server.fastmcp`, which
MCP SDK 2.x removed (upstream 0.1.0 has no upper bound). Without the pin the
server exits with `ModuleNotFoundError`.

35 tools: `capture_screenshot` (fullscreen / region / window), `load_image`,
`annotate` / `batch_annotate` / `label_regions`, `add_box` / `add_line` /
`add_arrow` / `add_text` / `add_numbered_callout`, `blur_region`, `crop_image`,
`quick_save`, `save_image`.

Capture uses PIL `ImageGrab`, so it needs a display: X11 (`DISPLAY=:0`, WSLg on
Windows 11). On a headless host, skip `capture_screenshot` and feed it an
existing file with `load_image` (e.g. a Playwright or chrome-devtools
screenshot), then annotate. Annotations never touch the original unless you
`save_image` over it — prefer `quick_save` and keep originals for PoC evidence.

### reburp (Burp REST API → MCP)

Reburp is a Burp extension that exposes the Montoya API as a local REST API plus
an OpenAPI spec. It is **not** an MCP server; the template bridges it with
`mcp-openapi-proxy`:

```bash
# 1. grab the jar that matches your Burp from github.com/forefy/reburp/releases
#    (1.0.x needs Burp 2025.12+; 1.1.x needs Burp 2026.7+)
# 2. Burp -> Extensions -> Add -> Java -> select the jar
# 3. verify the listener (default 127.0.0.1:9090)
curl -s http://127.0.0.1:9090/api/status
curl -s http://127.0.0.1:9090/openapi.json | head -c 200   # spec fetched at startup
```

| Env var | Value | Why |
|---|---|---|
| `OPENAPI_SPEC_URL` | `http://127.0.0.1:9090/openapi.json` | spec the bridge turns into tools |
| `SERVER_URL_OVERRIDE` | `http://127.0.0.1:9090` | reburp declares `servers: [{"url": "."}]`; the bridge needs an absolute base |
| `MCP_SERVER_NAME` | `reburp` | avoids a generic `openapi-proxy` identity |

`codemode: true` keeps the large Montoya catalog cheap: only a few tools are
listed and the rest are reached through `search`. Swagger UI lives at
`/docs`. Start Burp + reburp **before** OpenCode: the spec is read at startup.
If reburp is down the server still connects but exposes 0 tools (no crash);
start it and restart OpenCode.

WSL: Burp runs on Windows, so `127.0.0.1:9090` is the wrong side. With the
reburp forwarder, set **both** URLs to the forwarded base (for example
`http://<wsl-host>:19090`). `127.0.0.1:9090` is correct only with WSL mirrored
networking. See `~/reburp/reburp-wsl.sh` for the forwarder and
`REBURP_BASE_URL`.

### rea (reverse engineering)

```bash
npx -y rea-agents@6.7.0 mcp --help
# optional JADX backend:
mkdir -p ~/.local/share/rea-tools
# put jadx-headless-mcp-<version>-all.jar there and update REA_JADX_MCP_JAR
```

The template sets `REA_MCP_OUTPUT_SCHEMA_PROFILE=off`, `codemode: true` and long
timeouts so its large tool catalog stays cheap. It requires OpenCode V2 config
support (`mcp.servers`).

### proofframe (PoC evidence)

ProoFrame is a separate local Python project, not shipped here. If you have it:

```bash
cd ~/mcp/proofframe-mcp
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
mkdir -p ~/Pictures/ProofFrame
```

Keep the checkout at `~/mcp/proofframe-mcp` (or edit the three paths in
`opencode.jsonc`: `command[0]`, `command[1]`, `cwd`). Used for byte-exact PoC
evidence capture; it is optional for hunting.

## Security notes

- Every server is a local subprocess; none sends your data to a hosted service.
- `memory` writes only to the path in `MEMORY_FILE_PATH`.
- Do not add tokens to `opencode.json`; use provider auth (`/connect`) or
  environment variables outside this repo.
- MCP servers can execute tools on your machine. Treat third-party MCP servers
  as code you are choosing to run; pin versions when in doubt.
