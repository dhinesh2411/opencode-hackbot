# MCP servers

OpenCode reads both config files from `~/.config/opencode/`:

- `opencode.json` — flat `mcp.<name>` entries (core servers)
- `opencode.jsonc` — `mcp.kinocut` plus the `mcp.servers.<name>` V2 layout
  (`rea`, `proofframe`)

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
| `opencut` | `opencode.json` | `node ~/opencut-controller/dist/index.js` | built controller | auto-disabled if dist missing |
| `interceptor` | `opencode.json` | `interceptor mcp serve` | Interceptor CLI | auto-disabled if CLI not on PATH |
| `kinocut` | `opencode.jsonc` | `uvx --from kinocut kino` | `uv` | auto-disabled if `uvx` missing |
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

### kinocut (video)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install kinocut        # provides kinocut; uvx can run it directly
```

Used by the optional video pack (`./install.sh --with-video`).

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

### opencut (video)

```bash
git clone https://github.com/JXUE0/opencut-controller.git ~/opencut-controller
cd ~/opencut-controller
npm install && npm run build
```

Needs the OpenCut app at `http://localhost:3000` (see `environment.OPENCUT_URL`).
Not needed for bug bounty.

## Security notes

- Every server is a local subprocess; none sends your data to a hosted service.
- `memory` writes only to the path in `MEMORY_FILE_PATH`.
- Do not add tokens to `opencode.json`; use provider auth (`/connect`) or
  environment variables outside this repo.
- MCP servers can execute tools on your machine. Treat third-party MCP servers
  as code you are choosing to run; pin versions when in doubt.
