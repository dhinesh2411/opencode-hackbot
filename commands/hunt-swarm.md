---
description: Multi-model bounty swarm (discover + exploit + continuous-advisor heartbeat over durable artifacts). 10x harness, not a solo hunt.
agent: bugbounty
---

Multi-model swarm hunt. Target + scope: $ARGUMENTS

If the target/scope above is empty or ambiguous, make the most reasonable assumption, note it in the hunt notes, and KEEP GOING (never ask — `question` is disabled).

Binding playbooks: `~/.config/opencode/agents/bugbounty.md` (§8 Endurance + §9 swarm) and `~/bounty-harness/README.md`.
Skill/agent reliability (Jhaddix rule): a skim decides applicability, NEVER suffices to run — every worker MUST read its agent file + cited references IN FULL and complete every checked box (`[x]` / `[N/A - reason]` / `BLOCKED - why`).

Execute in order:
0. `python3 ~/bounty-harness/route.py selftest` (regression battery, no network) — must PASS before spending on live slots.
1. Locked 2-model set only: EVERY role runs `opencode/deepseek-v4.1-flash-free` primary, `opencode/space-bunny-free` secondary (env overrides BOUNTY_DISCOVER_MODEL / BOUNTY_TESTCASE_MODEL / BOUNTY_EXPLOIT_MODEL / BOUNTY_ADVISOR_MODEL, set members only — muse-spark / step-5 / nemotron are refused with a warning; on 429 rotate deepseek → space-bunny inside the set, log the switch).
2. `~/bounty-harness/hunt.sh --job <slug> --target '<scope>' --evidence /tmp/opencode/<slug> --dry-run` first (preview resolved worker commands), then live `--rounds 2` (more if scope justifies).
3. Per round: discover slot → HEARTBEAT (advisor-check gates + incremental bounty-advisor pass, directives binding) → testcase slot (functionality audit → gap cases for skipped screens/dashboards/roles) → HEARTBEAT → exploit slot (executes testcase cases + directives) → HEARTBEAT (round close). Log every probe to probe-log.tsv; worker artifacts to artifacts/ (hunt.sh auto-records them into harness.db).
4. §8 quantitative floors still bind (≥150 probes, ≥5 families/class, ≥3 rotations, ≥90 min); `route.py stitch` for the $0 summary; §6 gates + `bbhp-phase-gates` skill (So-What, CANDIDATE gate, traps, P10 convergence) + h1-brain duplicate check before any CONFIRMED.
5. §7 closeout + memory update. Blocked-on-human items logged with exact unblock; pivot, don't end.
