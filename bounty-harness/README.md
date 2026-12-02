# Bounty harness — multi-model hackbots for opencode (free models)

Mirrors the X-post playbook: **fast discoverer + exploit writer 10x'd by a
CONTINUOUS advisor** that reviews after every slot, catches weak reasoning,
and directs what to investigate next — with the **harness doing
the hunting orchestration** and agents doing the work. Puppetmaster is the
durable control plane (job store, router, dashboard); this harness is the
opencode-native worker layer that runs on **free models today** and any
provider model tomorrow.

Skill/agent reliability follows the Jhaddix rule: harnesses load only the
description at startup and ~150 lines on invocation, so every swarm agent
carries a MANDATORY RUN CONTRACT + must-run checklist up front — a skim
decides applicability, NEVER suffices to run.

## Roles (locked 2-model set, 2026-10-15 — deepseek primary, space-bunny secondary; either pilots any agent)

| Role | Agent | Model | Override |
|---|---|---|---|
| Discover (wide recon, JS mining, patch-diff leads) | `bounty-discover` | `opencode/deepseek-v4.1-flash-free` | `BOUNTY_DISCOVER_MODEL` |
| Test-case (functionality audit → gap test cases) | `bounty-testcase` | `opencode/deepseek-v4.1-flash-free` | `BOUNTY_TESTCASE_MODEL` |
| Exploit (PoC writing, chains) | `bounty-exploit` | `opencode/deepseek-v4.1-flash-free` | `BOUNTY_EXPLOIT_MODEL` |
| Advisor (continuous review, weak-reasoning catches, directives) | `bounty-advisor` | `opencode/deepseek-v4.1-flash-free` | `BOUNTY_ADVISOR_MODEL` |

Only `deepseek-v4.1-flash` (primary, every role) + `space-bunny` (secondary,
every role) are used — overrides outside this set fall back with a warning. On
FreeUsageLimitError/429 rotate INSIDE the set (deepseek-v4.1-flash →
space-bunny, every role), log the switch in the artifact, keep going —
quotas are per-model. **hunt.sh does this automatically**
(`raw/model-switches.tsv`) whenever a slot produces no artifact and no probe log.

**Why deepseek-v4.1-flash everywhere (2026-10-15, operator-locked):** the
tweets' DeepSeek-V4.1-Flash reviewer now has a real free opencode route
(`opencode/deepseek-v4.1-flash-free`, verified via `opencode models`), so it
runs directly on all four roles with `space-bunny` as the only fallback.
`muse-spark-1.3`, `step-5-preview`, `nemotron-3-ultra` and
`nemotron-3.5-lightning` are excluded from the router entirely and can never
be selected as a primary or a fallback. (History: muse-spark-1.3 served as
the DeepSeek-class stand-in reviewer 2026-10-10→2026-10-15; nemotron held
exploit until it 504-died mid-slot on 2026-10-14.)

Round flow (continuous heartbeat): discover → HEARTBEAT → testcase →
HEARTBEAT → exploit → HEARTBEAT per round (`--rounds N`, `--dry-run`,
`--stitch-only`). A heartbeat = `advisor-check.py` gates + incremental
`bounty-advisor` pass over ONLY new rows/artifacts (via `advisor-state.json`);
directives bind the next slot.

**The heartbeat is a SLOT, not a side effect.** Each heartbeat gets a distinct
id (`1a` after discover, `1t` after testcase, `1e` after exploit), writes
`artifacts/advisor-<id>.json` + `raw/probe-log-advisor-<id>.tsv`, and is
`record`ed + `merge`d like any worker. (They previously all shared slot `1`,
so they overwrote each other's artifact and their probe rows were never merged —
the "advisor rows sat unmerged in raw/" bug.)

**Runtime model rotation.** A live slot that produces neither an artifact nor a
probe log is treated as a MODEL failure (route exhausted / invalid credential /
crash): the role's index into `route.py chain` advances, the slot is replayed
once on the next model in the locked set, and the switch is logged to
`raw/model-switches.tsv`. A slot that fails on every model prints
`!! SLOT FAILED` and the run exits 3.

## Files

- `route.py` — model router + SQLite store (`harness.db` in evidence dir):
  `init | worker-cmd [--incremental] | chain | record [--verdict V] [--strict] |
  state (init|show|advance) | merge-probes [--force] | stitch | status | selftest`.
  Worker prompts are **shell-quoted** (real newlines survive `eval`) and embed
  the run contract; workers log to per-slot `raw/probe-log-<role>-<slot>.tsv`
  (merged + validated into `probe-log.tsv`, prose quarantined to the sidecar);
  `record` enforces the artifact schema and is **idempotent**
  (`UNIQUE(job,worker,slot)` + `INSERT OR REPLACE`); `stitch` treats the
  **recorded** verdict as authoritative (so `--verdict` overrides stick);
  `merge-probes` is **idempotent** (sha256 skip via `merge-state.json` +
  exact-line dedupe). Stdlib only.
- `advisor-check.py` — deterministic W1–W13 gates (+W11 run-contract note, W12 dead-host/browser, W13 skill-load) over
  `artifacts/*.json` + `probe-log.tsv` (`--json` for the machine path).
  Machine half of the advisor (exit 2 = FAILs listed). W4/W5 fire only on
  verdict-field CONFIRMED (no more NEGATIVE-artifact false positives).
- `hunt.sh` — fan-out with heartbeat after EVERY slot + auto-`record` of each
  worker artifact into `harness.db` (`--rounds N`, `--dry-run`,
  `--stitch-only`). Exports `HUNT_EVIDENCE` so workers resolve `SCOPE.md`, and
  **refuses a live run without `$EVIDENCE/SCOPE.md`** (exit 2). Workers run via
  `opencode run --agent <role-agent> -m <resolved-model>`.
- `bounty-swarm.yml.CI-TEMPLATE` — copy to `.github/workflows/` for
  Puppetmaster-automatic CI.

## Exit codes (hunt.sh)

| code | meaning |
|---|---|
| 0 | every slot produced an artifact or probe log; all records committed |
| 1 | bad flags (missing `--job`/`--evidence`, non-integer `--rounds`, quote in a value) |
| 2 | live run refused: `$EVIDENCE/SCOPE.md` missing |
| 3 | HARNESS INCOMPLETE: ≥1 slot produced nothing on any model, or ≥1 `record` failed |

## Quick start

```bash
python3 route.py selftest   # regression battery first (no network, ~seconds)
mkdir -p /tmp/opencode/demo && $EDITOR /tmp/opencode/demo/SCOPE.md
./hunt.sh --job demo --target 'example scope' --evidence /tmp/opencode/demo --dry-run
./hunt.sh --job demo --target 'example scope' --evidence /tmp/opencode/demo --rounds 1
python3 route.py stitch --job demo --evidence /tmp/opencode/demo
python3 advisor-check.py --evidence /tmp/opencode/demo
puppetmaster artifacts <job_id>   # when run under Puppetmaster store
python -m puppetmaster dashboard  # inspect jobs at $0 reads
```

## How it maps to Puppetmaster

Puppetmaster pattern: supervisor → model router → independent workers →
SQLite artifacts → stitched summary (no shared growing transcript).
This harness implements exactly that with opencode workers:
`route.py` = router + store, `opencode run --agent/-m` = leased workers,
`advisor-check.py` + `bounty-advisor` (heartbeat) = monitor, `stitch` =
deterministic summary. Run `puppetmaster route ... --role audit` first
(hunt.sh does) so the durable store sees the same goal.
