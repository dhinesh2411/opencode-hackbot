# BBHP → hunt-swarm variable map (2026-10-10)

The public pack (`README.md`, `ADAPTATION.md`, `phases/`, vendored verbatim
from mdpsec/bug-bounty-hunting-prompts) is written against private helpers we
do not have. This file is the binding substitution table: every `$YOUR_*`,
`<YOUR_*>`, and `{{var}}` below resolves to OUR equivalent. A phase that still
references an unmapped integration is NOT ready to run — mark the angle
`BLOCKED`, never improvise a replacement mid-hunt.

## Identity / scope

| Pack placeholder | Our equivalent |
|---|---|
| `{{target}}` / `{{target_norm}}` / `{{target_display}}` | `hunt.sh --job <slug>` evidence dir `/tmp/opencode/<slug>` |
| `{{scope}}` / `{{scope_full}}` | `SCOPE.md` in the evidence dir (program brief is authoritative; never infer scope from discovery) |
| `{{platform}}` / `{{handle}}` | Job id + researcher handle in hunt notes (first line = engagement type) |
| `{{report_format_path}}` | `report-writing` + `bug-bounty-report-writer` skills; `REPORT-*.md` in evidence dir |
| `{{classification_catalog_path}}` | Program's own taxonomy quoted in `SCOPE.md`; else CVSS 3.1 + VRT fallback |

## Workspace roots

| Pack placeholder | Our equivalent |
|---|---|
| `$YOUR_WORKSPACE_ROOT` / `$YOUR_TARGET_ROOT` | `$HUNT_EVIDENCE` (exported by `hunt.sh`) |
| `hunt/` (phase memory) | Hunt notes file + `artifacts/*.json` in evidence dir |
| `raw/` | `raw/` in evidence dir + per-slot `raw/probe-log-<role>-<slot>.tsv` |
| `reports/` | `artifacts/` + `REPORT-*.md` in evidence dir |
| `sensitive/` | Evidence dir, `chmod 600` on creds/tokens (never committed, never logged) |
| `$YOUR_DIG_ROOT` (finding queue) | `artifacts/` + `advisor-reviews.md` directives (no separate dig tree) |
| `$YOUR_TEMP_ROOT` | `/tmp/opencode/` (cleaned after verify) |

## Orchestration (replaces `$YOUR_HUNT_BIN`)

| Pack command | Our equivalent |
|---|---|
| `hunt-phase-event start ...` | `route.py init` + `todowrite` list |
| `hunt-phase-event finish ...` | `route.py record` + `route.py stitch` + closeout notes |
| `hunt-intervention wait/continue` | BLOCKED-on-human item with exact unblock (we run autonomous; no user channel mid-hunt) |
| `$YOUR_HELPERS_ROOT/bin/endpoints` catalog | `probe-log.tsv` (merged from per-slot logs) + hunt notes route map |
| `coverage-angles.md` ledger | `probe-log.tsv` + `advisor-state.json` (`last_reviewed_row`, artifact shas) |
| `operation-candidates.py` / 47-row matrix validator | §8 quantitative floors (probes/families/rotations/minutes) + `advisor-check.py` gates |
| `threat-model.py` | Scope file + auth-model section in hunt notes |
| `stamp_report` / provenance | `record` (sha256 in `harness.db`) + `## Provenance` line in each REPORT |
| `report-format.md` | `report-writing` skill (title formula, Impact-first, <600 words) |

## Reference corpus (replaces `$YOUR_REFERENCE_ROOT`)

| Pack reference | Our equivalent |
|---|---|
| `ref-<class>-techniques.md` | `hunt-<class>` skills (loaded just-in-time, 1–2 at a time) |
| `hunt-examples-INDEX.md` (historical reports) | `~/h1-brain/query.py` (9,376 disclosed H1 reports; Phase 0 patterns, Phase 5 duplicate gate) |
| `coverage-angles.md` | `probe-log.tsv` (the coverage proof) |
| `report-format.md` | `report-writing` + `bug-bounty-report-writer` skills |

## Capabilities (replaces `$YOUR_RESOURCE_GUIDE` entries)

| Pack capability | Our equivalent / downgrade |
|---|---|
| Browser control (CDP fleet + leases) | `python-playwright` + `chromium-1234` binary (single session); BrowserMCP one-shot for bot-walled hosts. No lease fleet — one browser per slot, kill after use. |
| Traffic capture (`mitmdump` flows) | BurpMCP / Reburp (`http://172.30.16.1:19090`) proxy history; HAR via chrome-devtools |
| OOB callbacks (`<YOUR_OOB_TOOL>`) | `interactsh-client` (FOUND); canary-only where policy demands |
| Email/SMS verification | mail.tm temp mailboxes (600-perm cred files); researcher-owned numbers only — no fabricated identities |
| CAPTCHA/anti-bot solver | Bounded: benign→inert→live trio to separate IP-flag from signature-block, then STOP and report honestly (never hammer, never rotate egress to evade) |
| VPS / PoC hosting | NONE — no externally hosted PoC. Impact must be proven with local repro + screenshots. Mark VPS-dependent angles BLOCKED. |
| Platform aliases | Only where the program explicitly provides them (e.g. `@intigriti.me`); never register against guessed addresses |

## Deliberate omissions (no equivalent — BLOCKED semantics per ADAPTATION §6)

- Browser-lease fleet (`browser-lease.py`, CDP port pools, multi-profile concurrency).
- Paid-resource ladder (wallets, provisioned VPS, paid SMS pools).
- Platform-alias fallback ladders beyond what the program documents.
- Private RAG corpus (replaced by h1-brain, which is calibration only — never proof).
- Duplicate second critical branch / second escalation branch (not in public pack; our exploit+advisor loop covers it).

## Phase → our workflow

| Pack phase | Runs as |
|---|---|
| P00 recon (surface map, no vuln tests) | discover slot, TASK 1→5; emits route map, NOT findings |
| P01 access (RICH/PARTIAL/UNAUTH) | Access-verdict line in scope file; UNAUTH is productive, never an early exit |
| P02 sweep (breadth, 47-row matrix) | discover+testcase slots; §8 floors are the matrix |
| P03 closeout (orphan audit, RECON-NOTES) | §7 closeout; every lead escalated or killed with retraction entry |
| P04b browser-walk (uploads-first, one angle per file) | testcase browser pass + §8.3 thin-target rule |
| P05b critical (approaches ledger, adversarial disprove) | exploit slot; advisor plays the adversarial disprover |
| P06 triage (So-What, CANDIDATE gate, buckets) | advisor heartbeat + `bbhp-phase-gates` skill |
| P07/P08 validate-escalate (re-validate still holds) | exploit re-verify with a DIFFERENT locked-set model (Phase-09 rule) |
| P08a pre-gate (read-only) | advisor `--incremental` pass (advisor never probes — read-only by design) |
| P09 live triage gate (fresh repro, submission floors) | Pre-submit: fresh-marker re-probe + So-What + SSRF/rate-limit/credential floors |
| P10 self-duplicate check (read-only JSON) | h1-brain duplicate gate + same-run convergence NOTE in advisor-check |
