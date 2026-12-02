#!/usr/bin/env bash
# opencode-hackbot installer
#
# Installs the portable OpenCode + bug-bounty setup into ~/.config/opencode
# (override with OPENCODE_CONFIG_DIR) and the bounty harness into ~/bounty-harness
# (override with BOUNTY_HARNESS_DIR).
set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${OPENCODE_CONFIG_DIR:-$HOME/.config/opencode}"
HARNESS_DIR="${BOUNTY_HARNESS_DIR:-$HOME/bounty-harness}"
# Export so child helpers (doctor.sh, render_config.py) target the same dirs.
export OPENCODE_CONFIG_DIR="$TARGET"
export BOUNTY_HARNESS_DIR="$HARNESS_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="$TARGET/backups/$STAMP"

FORCE=0
DRY_RUN=0
WITH_VIDEO=0
FULL_SKILLS=0
FORCE_HARNESS=0
SKIP_BACKUP=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [options]

Options:
  --force            Overwrite existing configs/agents/commands/skills.
  --force-harness    Overwrite an existing ~/bounty-harness (default: skip).
  --with-video       Also install the optional video/Remotion skills and agents.
  --full-skills      After installing the curated pack, restore ALL original
                     skill collections with `npx skills add` (network, large;
                     increases the permanent skill-catalog context cost).
  --no-backup        Do not back up the existing config files.
  --dry-run          Show what would change; write nothing.
  -h, --help         This help.

Environment:
  OPENCODE_CONFIG_DIR   default: ~/.config/opencode
  BOUNTY_HARNESS_DIR    default: ~/bounty-harness
EOF
}

while (($#)); do
  case "$1" in
    --force) FORCE=1 ;;
    --force-harness) FORCE_HARNESS=1 ;;
    --with-video) WITH_VIDEO=1 ;;
    --full-skills) FULL_SKILLS=1 ;;
    --no-backup) SKIP_BACKUP=1 ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

run() {
  if ((DRY_RUN)); then
    printf '  [dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

say() { printf '\n== %s ==\n' "$*"; }
warn() { printf '!! %s\n' "$*" >&2; }

say "opencode-hackbot -> $TARGET"
command -v python3 >/dev/null || { echo "python3 is required" >&2; exit 1; }

# ---------------------------------------------------------------- backup
if ((!SKIP_BACKUP)) && [[ -d "$TARGET" ]]; then
  existing=()
  for f in opencode.json opencode.jsonc cli.json AGENTS.md MEMORY.md service.json; do
    [[ -e "$TARGET/$f" ]] && existing+=("$f")
  done
  for d in agents commands scripts; do
    [[ -d "$TARGET/$d" ]] && existing+=("$d")
  done
  if ((${#existing[@]})); then
    say "Backing up existing files -> $BACKUP_DIR"
    run mkdir -p "$BACKUP_DIR"
    for f in "${existing[@]}"; do
      run cp -a "$TARGET/$f" "$BACKUP_DIR/"
    done
  fi
fi

# ---------------------------------------------------------------- configs
say "Rendering configs (paths + MCP dependency check)"
render_args=(--repo "$REPO_DIR" --target "$TARGET")
((FORCE)) && render_args+=(--force)
((DRY_RUN)) && render_args+=(--dry-run)
python3 "$REPO_DIR/scripts/render_config.py" "${render_args[@]}"

if ((!DRY_RUN)); then
  mkdir -p "$TARGET"
  cp -a "$REPO_DIR/config/cli.json" "$TARGET/cli.json"
  cp -a "$REPO_DIR/config/AGENTS.md" "$TARGET/AGENTS.md"
  cp -a "$REPO_DIR/config/service.json.example" "$TARGET/service.json.example"
  echo "+ wrote cli.json, AGENTS.md, service.json.example"
fi

# ---------------------------------------------------------------- memory
if [[ ! -e "$TARGET/MEMORY.md" ]]; then
  say "Installing MEMORY.md template"
  run mkdir -p "$TARGET"
  run cp -a "$REPO_DIR/config/MEMORY.md" "$TARGET/MEMORY.md"
else
  warn "MEMORY.md exists - kept (template available at $REPO_DIR/config/MEMORY.md)"
fi

if ((!DRY_RUN)); then
  mkdir -p "$TARGET/memory"
  if [[ ! -e "$TARGET/memory/memory.json" ]]; then
    printf '{"entities": [], "relations": []}\n' > "$TARGET/memory/memory.json"
    echo "+ initialised empty memory graph"
  fi
fi

# ---------------------------------------------------------------- agents/commands/scripts
install_tree() {
  local src="$1" dst="$2" label="$3"
  [[ -d "$src" ]] || return 0
  run mkdir -p "$dst"
  local n=0 s=0
  while IFS= read -r -d '' f; do
    local rel="${f#"$src"/}"
    local out="$dst/$rel"
    if [[ -e "$out" ]] && ((!FORCE)); then
      s=$((s+1)); continue
    fi
    if ((DRY_RUN)); then
      printf '  [dry-run] copy %s -> %s\n' "$rel" "$out"
    else
      mkdir -p "$(dirname "$out")"
      cp -a "$f" "$out"
    fi
    n=$((n+1))
  done < <(find "$src" -type f -print0)
  printf '  %s: %d installed, %d kept\n' "$label" "$n" "$s"
}

say "Installing agents, commands, scripts"
install_tree "$REPO_DIR/agents" "$TARGET/agents" "agents"
install_tree "$REPO_DIR/commands" "$TARGET/commands" "commands"
install_tree "$REPO_DIR/scripts" "$TARGET/scripts" "scripts"

# ---------------------------------------------------------------- skills
say "Installing curated bug-bounty skills"
SKILL_DST="$TARGET/skills"
run mkdir -p "$SKILL_DST"
if ((!DRY_RUN)); then
  installed=0; kept=0
  for src in "$REPO_DIR"/skills/*/; do
    [[ -f "$src/SKILL.md" ]] || continue
    name="$(basename "$src")"
    dst="$SKILL_DST/$name"
    if [[ -e "$dst" ]] && ((!FORCE)); then
      kept=$((kept+1)); continue
    fi
    if [[ -e "$dst" ]]; then rm -rf -- "$dst"; fi
    cp -a "$src" "$dst"
    installed=$((installed+1))
  done
  printf '  skills: %d installed, %d kept\n' "$installed" "$kept"
fi

if ((WITH_VIDEO)); then
  say "Installing optional video skills (--with-video)"
  install_tree "$REPO_DIR/extras/agents-video" "$TARGET/agents" "video agents"
  install_tree "$REPO_DIR/extras/commands-video" "$TARGET/commands" "video commands"
  video_n=0
  for src in "$REPO_DIR"/extras/skills-video/*/; do
    [[ -f "$src/SKILL.md" ]] || continue
    name="$(basename "$src")"
    dst="$SKILL_DST/$name"
    if [[ -e "$dst" ]] && ((!FORCE)); then continue; fi
    if ((DRY_RUN)); then
      printf '  [dry-run] skill %s\n' "$name"
    else
      [[ -e "$dst" ]] && rm -rf -- "$dst"
      cp -a "$src" "$dst"
    fi
    video_n=$((video_n+1))
  done
  printf '  video skills: %d installed\n' "$video_n"
fi

# ---------------------------------------------------------------- harness
if [[ -f "$HARNESS_DIR/hunt.sh" ]] && ((!FORCE_HARNESS)); then
  warn "bounty harness already at $HARNESS_DIR - kept (use --force-harness to replace)"
else
  say "Installing bounty harness -> $HARNESS_DIR"
  run mkdir -p "$HARNESS_DIR"
  if ((!DRY_RUN)); then
    cp -a "$REPO_DIR"/bounty-harness/. "$HARNESS_DIR"/
    chmod +x "$HARNESS_DIR/hunt.sh" "$HARNESS_DIR/route.py" "$HARNESS_DIR/advisor-check.py" 2>/dev/null || true
  fi
fi

# ---------------------------------------------------------------- post
if ((FULL_SKILLS)); then
  if ((DRY_RUN)); then
    say "Would restore the full original skill catalog (network)"
  else
    say "Restoring the full original skill catalog (network)"
    "$REPO_DIR/scripts/restore-full-skills.sh" --yes || warn "full skill restore failed; curated pack is still installed"
  fi
fi

if ((!DRY_RUN)); then
  say "Doctor"
  "$REPO_DIR/scripts/doctor.sh" || true
fi

cat <<EOF

Done. Next steps:
  1. Install OpenCode if needed:
       curl -fsSL https://opencode.ai/v2/install | bash
  2. Authenticate providers inside OpenCode:  opencode  ->  /connect
  3. Optional: gh auth login (only needed for other private repos)
  4. Start a hunt:  opencode run --agent bugbounty "/hunt <target> <scope>"
     or in the TUI:  /hunt <target> <scope>
  5. Install the optional local tools (Burp MCP jar, reburp jar, proofframe,
     Playwright browsers) and re-enable their MCP entries in
     $TARGET/opencode.json[c]:
       $REPO_DIR/scripts/doctor.sh
EOF
if [[ -d "$BACKUP_DIR" ]]; then
  printf '  Config backup: %s\n' "$BACKUP_DIR"
fi
