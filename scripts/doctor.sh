#!/usr/bin/env bash
# Post-install health check for the opencode-hackbot setup.
set -uo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${OPENCODE_CONFIG_DIR:-$HOME/.config/opencode}"
HARNESS_DIR="${BOUNTY_HARNESS_DIR:-$HOME/bounty-harness}"
FAIL=0
WARN=0

ok()   { printf '  [ok]   %s\n' "$*"; }
bad()  { printf '  [FAIL] %s\n' "$*"; FAIL=$((FAIL+1)); }
miss() { printf '  [warn] %s\n' "$*"; WARN=$((WARN+1)); }

have() { command -v "$1" >/dev/null 2>&1; }

echo "== opencode-hackbot doctor =="
echo "config:  $TARGET"
echo "harness: $HARNESS_DIR"
echo

echo "-- core tools --"
if have opencode; then ok "opencode $(opencode --version 2>/dev/null | head -1)"; else miss "opencode not installed (curl -fsSL https://opencode.ai/v2/install | bash)"; fi
for t in git gh python3 node npx; do
  if have "$t"; then ok "$t $(command -v "$t")"; else bad "$t missing"; fi
done
for t in uv uvx java; do
  if have "$t"; then ok "$t $(command -v "$t")"; else miss "$t missing (optional: Burp MCP, reburp, screenshot MCP)"; fi
done

echo
echo "-- config files --"
for f in opencode.json opencode.jsonc cli.json AGENTS.md MEMORY.md; do
  if [[ -f "$TARGET/$f" ]]; then
    if [[ "$f" == *.json ]]; then
      if python3 -m json.tool "$TARGET/$f" >/dev/null 2>&1; then ok "$f (valid JSON)"; else bad "$f is invalid JSON"; fi
    else
      ok "$f"
    fi
  else
    bad "$f missing"
  fi
done

echo
echo "-- agents / commands / skills --"
a=$(find "$TARGET/agents" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l)
c=$(find "$TARGET/commands" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l)
s=$(find "$TARGET/skills" -maxdepth 2 -name SKILL.md 2>/dev/null | wc -l)
[[ "$a" -ge 2 ]] && ok "agents: $a" || miss "agents: $a"
[[ "$c" -ge 2 ]] && ok "commands: $c" || miss "commands: $c"
[[ "$s" -ge 100 ]] && ok "skills: $s" || miss "skills: $s (curated pack is 199)"

echo
echo "-- MCP status --"
OPENCODE_CONFIG_DIR="$TARGET" python3 "$REPO_DIR/scripts/mcp_status.py" || WARN=$((WARN+1))

echo
echo "-- bounty harness --"
if [[ -x "$HARNESS_DIR/route.py" || -f "$HARNESS_DIR/route.py" ]]; then
  if (cd "$HARNESS_DIR" && python3 route.py selftest >/dev/null 2>&1); then
    ok "route.py selftest PASS"
  else
    miss "route.py selftest did not pass"
  fi
else
  miss "harness missing at $HARNESS_DIR"
fi

echo
if ((FAIL)); then
  echo "RESULT: $FAIL failure(s), $WARN warning(s). Fix the failures above."
  exit 1
fi
echo "RESULT: no failures, $WARN warning(s). OpenCode is ready once providers are connected."
exit 0
