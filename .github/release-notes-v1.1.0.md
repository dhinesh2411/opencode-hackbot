# v1.1.0 — MCP refresh: browser, screenshots, Burp REST

Config-only release. The agent/command/skill set is unchanged.

## Changed MCP servers

| | Before | After |
|---|---|---|
| Video | `kinocut`, `opencut` | removed (use `ffmpeg` / the optional `extras/` pack) |
| Browser | `browsermcp`, `chrome-devtools` | **+ `playwright`** (`npx -y @playwright/mcp@latest`, 25 tools) |
| Evidence | `proofframe`, `BurpMCP` | **+ `screenshot`** (`uvx --with 'mcp<2' mcp-screenshot-server`, 35 tools) |
| Burp REST | curl only | **+ `reburp`** (`uvx mcp-openapi-proxy` bridging reburp's OpenAPI spec) |

### `playwright`

Clean-profile Chromium automation alongside BrowserMCP and chrome-devtools.
One-time browser install: `npx playwright install chromium`. Add `--headless`
or `--isolated` to the command array if you don't want a persistent profile.

### `screenshot`

Capture (`capture_screenshot`, X11/WSLg) plus annotation that works headless:
`load_image` an existing frame, then `annotate` / `batch_annotate` /
`label_regions` / `add_box` / `add_arrow` / `add_text` / `blur_region` /
`quick_save`. `mcp<2` is pinned because upstream 0.1.0 imports
`mcp.server.fastmcp`, removed in MCP SDK 2.x.

### `reburp`

`forefy/reburp` exposes the full Montoya API as a local REST API with an
OpenAPI spec; `mcp-openapi-proxy` turns that spec into MCP tools:

- spec `http://127.0.0.1:9090/openapi.json`, Swagger at `/docs`, status at
  `/api/status`
- `SERVER_URL_OVERRIDE` is required — reburp declares `servers: [{"url": "."}]`
- `codemode: true` keeps the large catalog cheap
- jar must match Burp: 1.0.x for Burp 2025.12+, 1.1.x for Burp 2026.7+
- start Burp + reburp **before** OpenCode; if reburp is down the bridge connects
  with 0 tools and no crash
- WSL: point both URLs at the forwarder (`http://<wsl-host>:19090`)

## Verification

- rendered templates: 11 MCP entries valid JSON, no missing-dependency disables
  on this machine
- live: `playwright` → 25 tools, `screenshot` → 35 tools, `reburp` bridge →
  0 tools (Burp down) and 2/2 tools against a mock spec
- `route.py selftest` → all 18 groups hold
- `install.sh --dry-run --full-skills` writes nothing
- gitleaks: no leaks

> Authorized testing only.
