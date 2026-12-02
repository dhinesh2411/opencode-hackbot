# Manual setup

The installer automates everything below; this page is the exact reference if
you prefer to place files yourself, are on a machine without bash, or want to
audit each step.

## 0. Prerequisites

| Tool | Why | Install |
|---|---|---|
| `opencode` v2 | the agent | `curl -fsSL https://opencode.ai/v2/install \| bash` |
| `python3` | config rendering, memory MCP, harness | `sudo apt install python3` |
| `node` + `npx` | MCP servers (jadx, browsermcp, chrome-devtools, playwright, memory) | `sudo apt install nodejs npm` |
| `git` | clone | `sudo apt install git` |
| `gh` | optional convenience | `sudo apt install gh && gh auth login` |
| `java` | Burp MCP + reburp (optional) | `sudo apt install openjdk-21-jre-headless` |
| `uv` | reburp bridge + screenshot MCP (optional) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

Connect a model inside OpenCode with `/connect` after installation.

## 1. Get the files

```bash
git clone https://github.com/dhinesh2411/opencode-hackbot.git ~/opencode-hackbot
cd ~/opencode-hackbot
```

No network on the new machine? Copy the folder over USB/SSH and carry on from
step 2 — nothing in the install requires GitHub at that point.

## 2. Create the config tree

```bash
mkdir -p ~/.config/opencode/{agents,commands,scripts,memory,skills}
```

## 3. Render the two JSON configs

The templates use `__HOME__` and `__CONFIG_DIR__` so they are not tied to any
particular home directory or to the default config location:

```bash
for f in opencode.json opencode.jsonc; do
  sed -e "s|__HOME__|$HOME|g" \
      -e "s|__CONFIG_DIR__|$HOME/.config/opencode|g" \
      "config/$f" > "$HOME/.config/opencode/$f"
done
python3 -m json.tool ~/.config/opencode/opencode.json  >/dev/null
python3 -m json.tool ~/.config/opencode/opencode.jsonc >/dev/null
```

If you skip the renderer, also set `"enabled": false` for every local MCP whose
command/jar/cwd does not exist on this machine. `scripts/mcp_status.py` lists
them.

## 4. Static config and memory

```bash
cp config/cli.json config/AGENTS.md ~/.config/opencode/
cp config/service.json.example ~/.config/opencode/

# Do not overwrite an existing memory file:
[ -e ~/.config/opencode/MEMORY.md ] || cp config/MEMORY.md ~/.config/opencode/MEMORY.md
[ -e ~/.config/opencode/memory/memory.json ] || \
  printf '{"entities": [], "relations": []}\n' > ~/.config/opencode/memory/memory.json
```

`service.json` is created by OpenCode's server when needed. The repository only
ships `service.json.example`; never copy the old machine's real password.

## 5. Agents, commands, scripts

```bash
cp -a agents/.   ~/.config/opencode/agents/
cp -a commands/. ~/.config/opencode/commands/
cp -a scripts/.  ~/.config/opencode/scripts/
chmod +x ~/.config/opencode/scripts/*.sh ~/.config/opencode/scripts/*.py
```

Agent files are Markdown with YAML frontmatter (`description`, `mode`,
`permission`). Commands are Markdown with `description` and `agent`.

## 6. Skills

```bash
cp -a skills/. ~/.config/opencode/skills/
find ~/.config/opencode/skills -name SKILL.md | wc -l   # expect 199
```

Optional video pack:

```bash
cp -a extras/skills-video/.   ~/.config/opencode/skills/
cp -a extras/agents-video/.   ~/.config/opencode/agents/
cp -a extras/commands-video/. ~/.config/opencode/commands/
```

## 7. Bounty harness

```bash
[ -d ~/bounty-harness ] || cp -a bounty-harness ~/bounty-harness
chmod +x ~/bounty-harness/hunt.sh ~/bounty-harness/route.py ~/bounty-harness/advisor-check.py
cd ~/bounty-harness && python3 route.py selftest
```

Expected: `SELFTEST PASS: all 18 groups hold`.

## 8. Verify

```bash
~/.config/opencode/scripts/doctor.sh
```

A healthy install prints:

- config files valid
- agents/commands present, skills ≥ 100
- an MCP table with no `BROKEN` rows (disabled optional servers are fine)
- `route.py selftest PASS`

Then:

```bash
opencode
# /connect -> choose provider -> model
# /hunt <target> <scope>
```

## File-by-file reference

| Repo file | Destination | Notes |
|---|---|---|
| `config/opencode.json` | `~/.config/opencode/opencode.json` | render `__HOME__` / `__CONFIG_DIR__` |
| `config/opencode.jsonc` | `~/.config/opencode/opencode.jsonc` | render `__HOME__` / `__CONFIG_DIR__` |
| `config/cli.json` | `~/.config/opencode/cli.json` | TUI settings |
| `config/AGENTS.md` | `~/.config/opencode/AGENTS.md` | global rules |
| `config/MEMORY.md` | `~/.config/opencode/MEMORY.md` | only if absent |
| `config/service.json.example` | `~/.config/opencode/service.json.example` | never the real one |
| `agents/*.md` | `~/.config/opencode/agents/` | 6 files |
| `commands/*.md` | `~/.config/opencode/commands/` | 4 hunt commands |
| `scripts/*` | `~/.config/opencode/scripts/` | doctor, MCP status, context guard |
| `skills/*/` | `~/.config/opencode/skills/` | 199 curated |
| `bounty-harness/` | `~/bounty-harness/` | keep executable bits |
| `extras/` | optional | video only |

## Moving without git

```bash
# old machine
tar --exclude='node_modules' --exclude='.venv' -czf opencode-hackbot.tgz opencode-hackbot

# new machine
tar -xzf opencode-hackbot.tgz -C ~
cd ~/opencode-hackbot && ./install.sh
```
