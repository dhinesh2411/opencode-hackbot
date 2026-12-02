---
description: Recon + surface map only (no active exploitation). Produces scoped attack plan for a later /hunt.
agent: bugbounty
---

Recon-only surface map. Target + scope: $ARGUMENTS

If the target/scope above is empty or ambiguous, make the most reasonable assumption, note it, and KEEP GOING (never ask — `question` is disabled).

Binding playbook: `~/.config/opencode/agents/bugbounty.md` §§0–2 + Recon matrix R1–R4 ONLY. NO R5 active checks, NO exploitation, NO auth brute-forcing in this pass.

Deliver in an evidence dir (`/tmp/opencode/<name>/` or `~/<target>-xss/evidence/`):
1. §0 session start (MEMORY.md, memory MCP, h1-brain `--stats`, engagement type first line, todowrite list).
2. Scope file (in-scope assets, exclusions, dropped-OOS log).
3. R1 OSINT → R2 subdomains → R3 hosts → R4 web outputs under `subdomains/`, `hosts/`, `web/` (raw saved + analyzed before chaining; re-check every asset against scope).
4. Endpoint + auth-model + roles map, JS-mined routes/secrets, param inventory.
5. Ranked attack plan: top entry points × 1–2 suggested Phase-0 vuln classes each, with h1-brain hits (report IDs) per class.
6. What was NOT tested and why, blockers needing the human, residue (if any).

End with the plan + coverage statement. Do NOT claim vulnerabilities from recon alone.
