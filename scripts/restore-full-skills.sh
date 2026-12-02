#!/usr/bin/env bash
# Restore the FULL original skill catalog from the six upstream collections
# recorded in ~/.agents/.skill-lock.json.
#
# The curated install already contains ~184 bug-bounty skills. Run this only if
# you want the complete 1,300+ catalog: be aware the skill catalog is injected
# into every OpenCode turn, so a huge catalog is a permanent context cost.
set -euo pipefail

YES=0
BYPASS=0
for arg in "$@"; do
  case "$arg" in
    --yes|-y) YES=1 ;;
    --bypass-audit) BYPASS=1 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

SOURCES=(
  "https://github.com/mukul975/anthropic-cybersecurity-skills.git"
  "https://github.com/akashrpatil/awesome-offensive-security-skills.git"
  "https://github.com/aradotso/security-skills.git"
  "https://github.com/uphiago/recon-skills.git"
  "https://github.com/Eyadkelleh/awesome-skills-security.git"
  "https://github.com/timsonner/autonomous-pentest-agent.git"
)

cat <<'EOF'
This will install every skill from the six upstream repositories globally
(~/.agents/skills, symlinked into OpenCode). It needs network access and can
take several minutes.

Context warning: 1,300+ skill descriptions are injected into every prompt.
Prefer the curated pack unless you really need the full catalog.
EOF

if ((!YES)); then
  read -r -p "Continue? [y/N] " reply
  [[ "$reply" =~ ^[Yy]$ ]] || { echo "aborted"; exit 0; }
fi

command -v npx >/dev/null || { echo "npx/node is required" >&2; exit 1; }

extra=()
((BYPASS)) && extra+=(--bypass-audit)

for src in "${SOURCES[@]}"; do
  echo
  echo "== $src =="
  npx -y skills@latest add "$src" --skill '*' --agent opencode -g -y "${extra[@]}"
done

echo
echo "Done. Verify with: opencode  (skills appear in the skill tool catalog)"
