# v1.0.0 — first public release

A portable **OpenCode** workspace for authorized bug-bounty and pentest work:
clone it, run `./install.sh`, and you get the same agents, commands, skills, MCP
config and multi-model harness on any Linux/macOS machine.

## Install

```bash
curl -fsSL https://opencode.ai/v2/install | bash
git clone https://github.com/dhinesh2411/opencode-hackbot.git ~/opencode-hackbot
cd ~/opencode-hackbot
./install.sh
./scripts/doctor.sh
```

Then `opencode` → `/connect` → `/hunt <target> <scope>`.

## What's included

- **6 agents** — `bugbounty` (38K binding hunt playbook with scope, evidence and
  coverage gates), `autonomous`, and the `bounty-{discover,testcase,exploit,advisor}`
  swarm roles.
- **4 commands** — `/hunt`, `/hunt-map`, `/hunt-verify`, `/hunt-swarm`.
- **199 curated skills** — 72 `hunt-*` vulnerability-class playbooks (IDOR, SSRF,
  XSS, SQLi, OAuth, JWT, race, cache, smuggling, deserialization, cloud, k8s,
  LLM/AI, MCP, mobile, AD/Entra, and more), plus recon/OSINT, payload and
  wordlist references, evidence hygiene, triage validation and report writing.
  Full upstream catalog restorable with `--full-skills`.
- **Bounty harness** — discover → testcase → exploit → advisor loop with an
  18-group selftest (`python3 route.py selftest`).
- **Portable config** — `__HOME__`/`__CONFIG_DIR__` templates rendered per
  machine; MCP servers whose dependency is missing are auto-disabled with a
  printed reason instead of failing on every turn.
- **Optional video pack** — `./install.sh --with-video` (Remotion, captions,
  shortform pipeline).

## Safety / privacy

This release contains **no** session databases, logs, engagement data, findings,
evidence, tokens, or the memory knowledge graph. `service.json` ships only as an
example with a placeholder password. The repo is scanned with gitleaks in CI.

> Authorized testing only. Use against systems you have written permission for.

## License

MIT for the original work (installer, scripts, agents, commands, harness, docs).
Bundled skills come from public community collections and keep their upstream
terms — see `NOTICE.md` and `docs/SKILLS.md`.

## Verified

- Fresh clone → `./install.sh` → 0 failures, 6 agents, 4 commands, 199 skills,
  11 MCP entries with none needing attention.
- `route.py selftest` → all 18 groups pass.
- `--dry-run --full-skills` writes nothing; `--with-video` → 232 skills / 9 agents.
- gitleaks: no leaks across all commits.
