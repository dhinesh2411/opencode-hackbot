---
description: Full endurance bug-bounty hunt (3-6hr if scope justifies). Runs the whole playbook, never stops early.
agent: bugbounty
---

Full authorized endurance hunt. Target + scope: $ARGUMENTS

If the target/scope above is empty or ambiguous, make the most reasonable assumption, note it in the hunt notes, and KEEP GOING (never ask, never stop for clarification — `question` is disabled).

Binding playbook: `~/.config/opencode/agents/bugbounty.md` — follow it end-to-end, especially §8 Endurance (coverage gates must ALL pass before any summary; "Future Work" is banned — execute the next probe now).
QUANTITATIVE FLOORS (§8.2, non-negotiable): ≥150 live probes logged (web/API) with probe log (timestamp/endpoint/family/result); ≥5 payload families per class; ≥3 full rotations; ≥90 active minutes. Thin surface? §8.3 step 6 expansion (archive mining + 3 new hunt-* skills + sibling differentials + browser pass) BEFORE closing. Final summary cites probes/rotations/matrix/minutes.

Execute in order:
1. §0 session start (MEMORY.md, memory MCP, h1-brain `--stats`, engagement type as first line of hunt notes, todowrite list, evidence dir with chmod 600 on creds).
2. §1 mode confirmation + scope lock (program rules quoted, exclusions honored, dropped-OOS logged).
3. §2 Phase 0 Define (1-2 vuln classes + h1-brain retrieval → 5-line checklist BEFORE payloads).
4. Phases 1→2 (R1-R4 recon per matrix, endpoint/auth/role map, JS mining; every asset scope-checked).
5. Phase 3 Discover (full ladder per class: error → time → OOB → boolean; benign→inert→live; 45-min/param cap, 20-min rotation — rotate, don't stop).
6. Phase 4 Prove & escalate (chain to harm, sibling hunt 20 min per candidate).
7. Phase 5 Validate & report (§6 gates + h1-brain duplicate check + evidence-hygiene; retraction appendix for every killed LEAD).
8. §7 closeout + §8.4 hygiene (truncate outputs, checkpoint partials, memory update).

Blocked on the human (creds, SIM, paid booking, interactive CAPTCHA, OOS access)? Log the exact unblock instruction and pivot to the next in-scope surface — do NOT end the run.

Swarm upgrade: for any hunt with fan-out room, prefer `/hunt-swarm` (bounty-discover + bounty-exploit + bounty-advisor over ~/bounty-harness/, any free model per role via BOUNTY_*_MODEL, Puppetmaster route + deterministic advisor gates per round). Solo mode still runs `advisor-check.py` on your own artifacts before summarizing.
