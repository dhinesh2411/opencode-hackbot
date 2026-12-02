# Changelog

## v1.1.0 — 2026-12-02

MCP set refresh: dropped the two video servers, added browser automation,
screenshot annotation and a Burp REST bridge.

### Changed
- Removed `kinocut` and `opencut` from both config files. Video work now uses
  `ffmpeg` (and the optional `extras/` skill pack); no video MCP ships enabled.
- `opencode.json` gains `playwright` (`npx -y @playwright/mcp@latest`, 25 tools)
  and `screenshot` (`uvx --with 'mcp<2' mcp-screenshot-server`, 35 tools for
  capture plus boxes/arrows/text/blur annotation).
- `opencode.jsonc` gains `reburp` under `mcp.servers`: `uvx mcp-openapi-proxy`
  bridges reburp's OpenAPI spec (Burp Montoya API) into MCP tools, with
  `OPENAPI_SPEC_URL`, `SERVER_URL_OVERRIDE` (reburp declares `servers: [{"url":
  "."}]`) and `MCP_SERVER_NAME`, plus `codemode` to keep the large catalog cheap.
- `docs/MCP.md`, `README.md`, `agents/bugbounty.md`, `scripts/doctor.sh` and the
  installer's next-steps text updated for the new set.

### Fixed
- `mcp-screenshot-server` 0.1.0 crashes on MCP SDK 2.x
  (`ModuleNotFoundError: mcp.server.fastmcp`); the config pins `mcp<2` through
  `uvx --with`.

## v1.0.0 — 2026-12-02

First public release.

### Added
- `install.sh` — idempotent installer with `--force`, `--with-video`,
  `--full-skills`, `--no-backup`, `--dry-run`. Backs up replaced configs and
  never overwrites an existing `MEMORY.md` or `service.json`.
- Portable config templates (`__HOME__` / `__CONFIG_DIR__` tokens) rendered by
  `scripts/render_config.py`, which validates JSON and auto-disables MCP servers
  whose executable, jar or `cwd` is missing.
- 6 agents: `bugbounty` (binding hunt playbook), `autonomous`, and the
  `bounty-{discover,testcase,exploit,advisor}` swarm roles.
- 4 commands: `/hunt`, `/hunt-map`, `/hunt-verify`, `/hunt-swarm`.
- 199 curated skills (72 `hunt-*` vulnerability playbooks plus recon, OSINT,
  payloads, evidence hygiene, triage and reporting), with a documented path to
  restore the full upstream catalog.
- `bounty-harness/` — multi-model discover → testcase → exploit → advisor loop
  with an 18-group selftest.
- `scripts/doctor.sh`, `scripts/mcp_status.py`, `scripts/context-budget-check.sh`
  and `scripts/restore-full-skills.sh`.
- Optional video pack in `extras/` (`--with-video`).
- Docs: quick start, agent-assisted setup prompt, manual file-by-file install,
  per-MCP dependency guide, skill composition, troubleshooting.
- CI: shell/Python syntax, config rendering, dry-run install, harness selftest,
  gitleaks secret scan.
- MIT license for the original work, with third-party attribution in `NOTICE.md`.

### Security
- No session databases, logs, engagement data, findings, `service.json`, tokens
  or the memory knowledge graph are included.
- `service.json.example` ships with a `CHANGE_ME_ON_THE_NEW_MACHINE` placeholder.
