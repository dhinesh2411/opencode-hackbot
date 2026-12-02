---
name: bbhp-phase-gates
description: Phase-gated bug-bounty discipline (P00 recon → P10 duplicate convergence) adapted from the mdpsec prompt...
---

## MANDATORY RUN CONTRACT — read before doing anything else

Invoked (by name or by `/hunt-swarm`) → you MUST read this ENTIRE file
(120 lines, all of it) plus every file checked below. A skim decides
applicability, NEVER suffices to run. Map: `~/bounty-harness/methodology/bbhp/VARIABLE-MAP.md`.

### Must-run steps — complete every box

- [ ] **P00 Recon (map, don't hunt)** → vendored `bbhp/phases/phase-00-recon.md`
  §§3–6 via our tools (subfinder/TTL → probe-log; ≤20 JS files → route map).
  No vuln tests, no `reports/`. Emits: route map + `scope-hosts`-equivalent.
- [ ] **P01 Access verdict** → `phase-01-access.md` ladder in OUR terms: own
  accounts only; record first line `ACCESS: RICH|PARTIAL|UNAUTH`.
  UNAUTH is productive, never an early exit. Emits: access line + blockers.
- [ ] **P02 Sweep breadth** → `phase-02-sweep.md` coverage idea via §8 floors
  (probes/families/rotations/minutes). Breadth before depth; every shape gets
  a verdict. Emits: probe-log rows + per-class verdicts.
- [ ] **P03 Closeout orphans** → `phase-03-closeout.md`: every lead either
  escalated or killed with retraction entry (signal → disproof → root cause
  → date). No silent drops. Emits: §7 closeout.
- [ ] **P04b/P05b Browser + critical** → `phase-04b-browser-walk.md`,
  `phase-05b-critical.md`: uploads-first (U1–U8 battery); one angle per
  hunt file; approaches ledger `{family,mechanism,status,evidence,next}`.
  Emits: angle files + lead ledger in hunt notes.
- [ ] **P06 Triage (So-What gate)** → `phase-06-triage.md` §§82–143 IN FULL:
  "What does an attacker ACTUALLY do?" Concrete impact or NA. Proven
  primitive + ONE specific unresolved prerequisite + untested acquisition
  path = CANDIDATE (work order, never submission-ready). Buckets:
  DIG / CANDIDATE / NA / MERGED. Emits: triage verdict per candidate.
- [ ] **P06 traps** → owned-test-account trap (§§120–126: authz-broken ≠
  identifier-obtainable; prove BOTH) + rate-limit gate (§§128–135: control
  failure alone is NA until a real guess/outcome) + SSRF-external floor
  (§191: external-only fetch is NA). Emits: trap checklist per finding.
- [ ] **P07/P08 Re-validate + escalate** → `phase-07/08`: prove it STILL
  holds (fresh marker, same-day re-probe); BLOCKED (no bounded route) ≠
  DISPROVEN (searched, unreachable). Emits: re-validation rows.
- [ ] **P08a Read-only pre-gate** → advisor `--incremental` pass only: no
  new probes, verify directive compliance + evidence completeness. Emits:
  review entry.
- [ ] **P09 Live gate** → `phase-09-triage-gate.md` submission floors:
  credential (liveness + negative control, no data access), SSRF (internal
  reach demonstrated), login-CSRF (session-swap shown), low-sensitivity
  read-only (escalation chain or NA). Independent-model re-verify: a
  DIFFERENT locked-set model re-runs the repro. Emits: gate table.
- [ ] **P10 Duplicate convergence** → `phase-10-self-duplicate-check.md`:
  read-only; compare root cause + trust boundary + endpoint + primitive +
  remediation (never titles). Same-run: check `artifacts/` + `REPORT-*.md`
  first. Uncertainty = POSSIBLE_DUPLICATE. Emits: verdict + h1-brain log.
- [ ] **Step G — Completion gate** → every candidate DIG/CANDIDATE/NA/MERGED
  with reason; stray CONFIRMED-* in hunt notes without a report recovered or
  explicitly covered. Drive to ZERO untriaged candidates.

### Load-when-you-hit-that-surface — check only the ones you trigger

- [ ] Credential-shaped string → P06 §§97–107 (liveness + negative control).
- [ ] SSRF primitive → P06 §191 + P09 SSRF floor (internal reach or NA).
- [ ] Rate-limit / OTP / lockout claim → P06 §§128–135 (real outcome or NA).
- [ ] Cross-account / IDOR with A+B accounts → P06 §§120–126 (both preconditions).
- [ ] Upload surface → U1–U8 battery (`methodology/upload-rate-battery.md`).
- [ ] Stuck on a class → h1-brain `query.py "<class> <feature>" -k 5` (calibration only).

> **Rule:** every box ends `[x]` (verdict/rows on disk), `[N/A - <reason>]`,
> or `BLOCKED - <why, after all fallbacks failed>`. Claiming a severity the
> evidence doesn't show is a gate FAILURE, not optimism. If you are reading
> this checklist, you already committed to reading the rest of this file and
> every file checked here. Do that now, in order, then begin.
