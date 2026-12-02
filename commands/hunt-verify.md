---
description: Validate one candidate finding through the full correctness gates (duplicate check + multi-tool repro).
agent: bugbounty
---

Validate this candidate finding through the non-negotiable gates. Candidate: $ARGUMENTS

If the candidate description is thin, reconstruct the most reasonable repro from hunt notes/evidence and VALIDATE it (never ask — `question` is disabled). Do NOT go hunting new surface in this pass — one candidate, full rigor.

Binding playbook: `~/.config/opencode/agents/bugbounty.md` §6 gates + §2 Phase 5:
1. h1-brain duplicate check FIRST (`query.py "<bug class> <endpoint>"`) — log closest matches even when clear; disclosed match = kill or re-scope to impact BEYOND the known one.
2. 7-Question Gate via `triage-validation` skill — one wrong answer kills THIS finding (not the engagement): record the kill as a retraction appendix entry (signal → disproof → root cause → date).
3. Reproduce the full chain ≥2× via ≥2 independent tools (e.g. curl + BurpMCP + Python/headed browser). Body-diff rule: status-code-only is NOT a bypass. Timing claims need n≥10 interleaved trials.
4. `evidence-hygiene` BEFORE any PoC screenshot/HAR with cookies/PII.
5. Severity honesty (marketing-page reflected XSS caps at Medium; WAF-gated/unwitnessed exec flagged explicitly).
6. If it survives: `report-writing` + `bug-bounty-report-writer` report (<600 words, impact-first, copy-paste repro, CVSS 3.1). If Bugcrowd: `bugcrowd-reporting` mapping.

Verdict output: CONFIRMED (report + evidence paths) or KILLED (retraction entry + root cause). No middle ground, no "possible/potential".
