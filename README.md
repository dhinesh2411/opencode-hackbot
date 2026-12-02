# opencode-hackbot

[![ci](https://github.com/dhinesh2411/opencode-hackbot/actions/workflows/ci.yml/badge.svg)](https://github.com/dhinesh2411/opencode-hackbot/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![opencode: v2](https://img.shields.io/badge/opencode-v2-black.svg)](https://opencode.ai)

Portable **OpenCode** setup for autonomous, authorized bug-bounty hunting:
agents, slash commands, ~199 curated skills, MCP configuration, and the
multi-model bounty harness. Clone it on a new machine and get the same workspace
without rebuilding configs by hand.

> **Authorized testing only.** Every skill and agent here assumes you have
> written permission for the target and that you follow the program's rules and
> the law. The agents enforce scope, evidence and reporting discipline; legal
> responsibility remains yours.

---

## What is in the box

| Path | What it is |
|---|---|
| `config/opencode.json` | Main config: permissions, compaction, MCP servers, memory MCP |
| `config/opencode.jsonc` | Optional MCPs (reburp, rea, proofframe) |
| `config/cli.json` | TUI preferences |
| `config/AGENTS.md` | Global autonomous-agent rules + memory protocol + security routing |
| `config/MEMORY.md` | **Sanitized** memory template (no engagements, no findings) |
| `config/service.json.example` | Shape only; the real server password is never committed |
| `agents/` | `bugbounty` playbook + `autonomous` + `bounty-{discover,testcase,exploit,advisor}` |
| `commands/` | `/hunt`, `/hunt-map`, `/hunt-verify`, `/hunt-swarm` |
| `skills/` | Curated bug-bounty skill pack (hunt-*, recon, OSINT, payloads, reporting, vuln classes) |
| `bounty-harness/` | `hunt.sh`, `route.py`, `advisor-check.py`, methodology files |
| `scripts/` | `render_config.py`, `mcp_status.py`, `doctor.sh`, `restore-full-skills.sh`, context-budget guard |
| `extras/` | Optional video/Remotion skills, agents and `/video` command (not installed by default) |

### Deliberately NOT in this repo

- `~/.local/share/opencode/` (session database, logs, auth)
- `memory/memory.json` and `memory-archive/` (engagement knowledge graph / findings)
- any target data, evidence, screenshots, reports, or PoCs
- `service.json` (server password), GitHub tokens, SSH keys, browser profiles
- `node_modules/`, Python venvs, Burp project files

The memory graph is initialized empty on install, and `MEMORY.md` is installed
only if you do not already have one.

---

## Requirements

**Required**

- Linux/macOS (tested on Kali), `git`, `python3`, `node` + `npx`
- [OpenCode](https://opencode.ai) v2.x
- a provider account connected in OpenCode (`/connect` in the TUI)

**Optional (each MCP auto-disables if its dependency is missing)**

- `gh` — convenience for cloning / opening the repo
- `java` — Burp MCP bridge
- `uv`/`uvx` — `reburp` bridge and `screenshot` MCP
- Chromium via `npx playwright install chromium` — `playwright` MCP
- Chrome + BrowserMCP extension — `browsermcp`
- Interceptor CLI — `interceptor` MCP
- a local ProoFrame MCP checkout — `proofframe` MCP
- a Burp Suite install with the PortSwigger MCP extension — `BurpMCP`
- a Burp Suite install with the reburp extension (REST API on `127.0.0.1:9090`) — `reburp`

---

## Quick start (recommended)

On the new machine:

```bash
# 1. Install OpenCode
curl -fsSL https://opencode.ai/v2/install | bash

# 2. Clone (public repo — git is enough; gh is optional)
git clone https://github.com/dhinesh2411/opencode-hackbot.git ~/opencode-hackbot
cd ~/opencode-hackbot

# 3. Install
./install.sh

# 4. Check everything
./scripts/doctor.sh

# 5. Start OpenCode and connect a model
opencode
#    inside the TUI: /connect
```

Then run a hunt:

```bash
opencode run --agent bugbounty "/hunt example.com *.example.com (web)"
```

or in the TUI:

```
/hunt example.com *.example.com (web)
```

`install.sh` is idempotent and safe to re-run. It backs up existing config
files to `~/.config/opencode/backups/<timestamp>/` before replacing them, keeps
an existing `MEMORY.md`, and never touches `service.json`.

### Install options

```text
--force            overwrite existing configs/agents/commands/skills
--force-harness    replace an existing ~/bounty-harness
--with-video       also install the optional video/Remotion skills + agents
--full-skills      restore the complete 1,300+ skill catalog (network, large)
--no-backup        skip the config backup
--dry-run          print actions, change nothing
```

---

## Set it up with OpenCode itself (agent-assisted)

If OpenCode is installed on the new machine but the rest is not, paste this
prompt into a fresh session. The autonomous agent will do the setup and verify it.

```text
You are setting up my OpenCode bug-bounty workspace on a fresh machine.

1. Check that `git` and `python3` exist; install them with the system package
   manager if missing.
2. Clone https://github.com/dhinesh2411/opencode-hackbot to ~/opencode-hackbot
   (it is public, so no authentication is needed).
3. Read its README.md, then run ./install.sh (use --with-video only if I ask).
4. Read docs/MCP.md. For every MCP marked optional, check whether its command
   or path exists; do NOT enable an MCP whose dependency is missing.
5. Run ./scripts/doctor.sh and fix real failures. Report warnings separately.
6. Verify `opencode --version`, the config JSON, and the skill count.
7. Never copy session databases, findings, evidence, tokens, or ~/.local/share/
   opencode into the repository. Never commit anything.
8. Summarize what was installed, what is still optional, and the exact next step.
```

---

## Manual setup (no installer)

Use this if you prefer to place files yourself or the installer cannot run.

```bash
# 0. prerequisites
sudo apt update && sudo apt install -y git python3 nodejs npm openjdk-21-jre-headless
curl -fsSL https://opencode.ai/v2/install | bash

# 1. clone
git clone https://github.com/dhinesh2411/opencode-hackbot.git ~/opencode-hackbot
cd ~/opencode-hackbot

# 2. config directory
mkdir -p ~/.config/opencode/{agents,commands,scripts,memory,skills}

# 3. templates: replace __HOME__ and __CONFIG_DIR__ with real paths
for f in opencode.json opencode.jsonc; do
  sed -e "s|__HOME__|$HOME|g" \
      -e "s|__CONFIG_DIR__|$HOME/.config/opencode|g" \
      "config/$f" > "$HOME/.config/opencode/$f"
done
python3 -m json.tool ~/.config/opencode/opencode.json  > /dev/null
python3 -m json.tool ~/.config/opencode/opencode.jsonc > /dev/null

# 4. static config
cp config/cli.json config/AGENTS.md ~/.config/opencode/
cp config/service.json.example ~/.config/opencode/

# 5. memory (only if you do not already have one)
[ -e ~/.config/opencode/MEMORY.md ] || cp config/MEMORY.md ~/.config/opencode/MEMORY.md
[ -e ~/.config/opencode/memory/memory.json ] || printf '{"entities": [], "relations": []}\n' > ~/.config/opencode/memory/memory.json

# 6. agents, commands, scripts
cp -a agents/. ~/.config/opencode/agents/
cp -a commands/. ~/.config/opencode/commands/
cp -a scripts/. ~/.config/opencode/scripts/
chmod +x ~/.config/opencode/scripts/*.sh ~/.config/opencode/scripts/*.py

# 7. curated skills
cp -a skills/. ~/.config/opencode/skills/

# 8. optional video pack
# cp -a extras/skills-video/. ~/.config/opencode/skills/
# cp -a extras/agents-video/. ~/.config/opencode/agents/
# cp -a extras/commands-video/. ~/.config/opencode/commands/

# 9. bounty harness
[ -d ~/bounty-harness ] || cp -a bounty-harness ~/bounty-harness
chmod +x ~/bounty-harness/hunt.sh ~/bounty-harness/route.py ~/bounty-harness/advisor-check.py

# 10. verify
python3 ~/.config/opencode/scripts/mcp_status.py
cd ~/bounty-harness && python3 route.py selftest
```

### Manual MCP dependency check

`scripts/render_config.py` disables local MCP servers whose executable, jar,
or `cwd` is missing. To do the same by hand, edit the `mcp` blocks and set
`"enabled": false` for anything you have not installed yet. `scripts/mcp_status.py`
prints exactly which entries are `OK`, `BROKEN`, or `DISABLED`.

See [`docs/MCP.md`](docs/MCP.md) for each server's dependency and install hint.

---

## Using the setup

| Command | Purpose |
|---|---|
| `/hunt <target> <scope>` | Full endurance hunt, binding playbook `agents/bugbounty.md` |
| `/hunt-map <target> <scope>` | Recon and attack-surface map only, no exploitation |
| `/hunt-verify <candidate>` | Validate one candidate through all gates |
| `/hunt-swarm <target> <scope>` | Multi-model discover → testcase → exploit → advisor loop |

The swarm uses `~/bounty-harness/`:

```bash
cd ~/bounty-harness
python3 route.py selftest                 # must pass
./hunt.sh --job demo --target 'example.com' --evidence /tmp/opencode/demo --dry-run
./hunt.sh --job demo --target 'example.com' --evidence /tmp/opencode/demo --rounds 2
```

Model IDs live in the agent/command files and can be overridden with
`BOUNTY_DISCOVER_MODEL`, `BOUNTY_TESTCASE_MODEL`, `BOUNTY_EXPLOIT_MODEL`,
`BOUNTY_ADVISOR_MODEL`. Edit `config/opencode.json` if your provider names differ
(e.g. the `compaction` model).

---

## Skills

The curated pack is 199 skills, focused on bug bounty:

- `hunt-*` — one skill per vulnerability class (IDOR, SSRF, XSS, SQLi, OAuth, race, cache, smuggling, cloud, k8s, LLM, ...)
- recon / OSINT / subdomain / port / vhost / origin-IP / CMS / visual recon
- payloads, wordlists, webshell samples, secret scanning, JS mining
- evidence hygiene, triage validation, report writing, Bugcrowd mapping
- `h1-brain` (local disclosed-report retrieval) and `pentest` (authorized web pentest workflow)

**Why not all 1,300+ skills?** OpenCode injects the full skill catalog into every
turn. A huge catalog is a permanent context cost and can trigger compaction
loops on a 200k-context model. The curated pack keeps the same hunting power
with a fraction of the baseline.

To restore everything anyway:

```bash
./scripts/restore-full-skills.sh          # prompts first
./install.sh --full-skills                # same, during install
```

Each skill is a directory with a `SKILL.md`; add private skills under
`~/.config/opencode/skills/<name>/SKILL.md` (never commit target-specific ones).

---

## MCP servers

Full details and install hints: [`docs/MCP.md`](docs/MCP.md).

| MCP | Default | Dependency |
|---|---|---|
| `memory` | enabled | Node/npx; empty graph created on install |
| `jadx` | enabled | Node/npx |
| `chrome-devtools` | enabled | Node/npx |
| `browsermcp` | enabled | Node/npx + Chrome extension |
| `BurpMCP` | enabled if jar exists | Java + PortSwigger MCP jar + Burp running |
| `playwright` | enabled if `npx` exists | Node + `npx playwright install chromium` |
| `screenshot` | enabled if `uvx` exists | `uv` + display for capture (annotation works headless) |
| `interceptor` | enabled if CLI exists | Interceptor CLI |
| `reburp` | enabled if `uvx` exists | Burp + reburp extension + `mcp-openapi-proxy` bridge |
| `rea` | enabled if `npx` exists | Node; JADX jar optional |
| `proofframe` | enabled if venv exists | local ProoFrame checkout (PoC evidence) |

Missing local dependencies are automatically set to `"enabled": false` on
install, with a printed reason. Install the tool, then flip it back to `true`.

---

## Verifying an install

```bash
./scripts/doctor.sh
```

Expected shape:

- `opencode` version printed
- both config files valid JSON
- agents ≥ 2, commands ≥ 2, skills ≥ 100
- MCP table with no `BROKEN` entries (disabled is fine)
- `route.py selftest PASS`

A full end-to-end smoke test (no target traffic):

```bash
cd ~/bounty-harness && python3 route.py selftest
opencode run --agent bugbounty "Read agents/bugbounty.md §0 only and list the session-start checklist. Do not touch the network."
```

---

## Updating and keeping it portable

- Config changes: edit `~/.config/opencode/*`, test, then copy the sanitized
  version back into this repo's `config/` and re-run `render_config.py` mentally
  for `__HOME__` / `__CONFIG_DIR__` paths.
- New skills: add the directory under `skills/`, keep `SKILL.md` frontmatter short.
- Never `git add` findings, evidence, session DBs, or `service.json`.
- Re-running `./install.sh` never deletes a skill you added by hand; use
  `--force` only for the files you intend to replace.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `opencode: command not found` | `curl -fsSL https://opencode.ai/v2/install \| bash`, then reopen the shell |
| clone fails | check network access to github.com; if you forked it, clone your fork |
| MCP shows `BROKEN` | install the dependency from `docs/MCP.md`, or keep it disabled |
| `skills` not listed | check `~/.config/opencode/skills/<name>/SKILL.md` exists and frontmatter is valid YAML |
| compaction loops / huge baseline | run `python3 ~/.config/opencode/scripts/context-budget-check.sh`; remove unused skills |
| Harness selftest fails | `cd ~/bounty-harness && python3 route.py selftest`, fix reported group |
| `service.json` missing | OpenCode creates/manages it; this repo intentionally ships only the example |

---

## Contributing

Issues and pull requests are welcome — new `hunt-*` skills, MCP recipes, harness
fixes, doc improvements.

- One skill per directory; keep `SKILL.md` frontmatter short (the catalog is
  injected into every turn, so long descriptions cost everyone context).
- Never commit target data, findings, evidence, cookies, tokens or credentials.
- Before opening a PR: `./scripts/doctor.sh` and
  `gitleaks detect --config .gitleaks.toml`.
- CI must pass: shell/Python syntax, config rendering, dry-run install, harness
  selftest, and the secret scan.

See [`NOTICE.md`](NOTICE.md) before adding third-party material.

---

## License

**MIT** for the original work — installer, scripts, agents, commands, harness,
configuration templates and docs. See [`LICENSE`](LICENSE).

Bundled skills are curated from public community collections and keep their
upstream terms; see [`NOTICE.md`](NOTICE.md) and [`docs/SKILLS.md`](docs/SKILLS.md).

Use this project only against systems you are authorized to test.

