#!/usr/bin/env bash
# hunt.sh: multi-model bounty swarm fan-out + CONTINUOUS advisor heartbeat.
# Any model pilots any agent: models resolve via route.py env overrides.
#   BOUNTY_DISCOVER_MODEL / BOUNTY_TESTCASE_MODEL / BOUNTY_EXPLOIT_MODEL /
#   BOUNTY_ADVISOR_MODEL (locked 2-model set 2026-10-15: deepseek-v4.1-flash primary / space-bunny secondary)
# Behi pattern: the advisor reviews after EVERY worker slot (incremental
# heartbeat via advisor-state.json), not once per round. Deterministic
# advisor-check.py gates run on the same cadence; directives bind the next slot.
#
# Round flow (one round):
#   discover(N) -> [gates + advisor heartbeat] -> testcase(N) -> [hb] -> exploit(N) -> [hb]
# The advisor heartbeat is itself a SLOT: it gets its own slot id, its own
# artifact and its own probe-log rows, all recorded+merged like any worker.
#
# Usage:
#   hunt.sh --job NAME --target T --evidence DIR [--rounds N] [--dry-run]
#   hunt.sh --job NAME --evidence DIR --stitch-only
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
JOB=""; TARGET=""; EV=""; ROUNDS=2; DRY=0; STITCH_ONLY=0
while [ $# -gt 0 ]; do case "$1" in
  --job) JOB="$2"; shift 2;; --target) TARGET="$2"; shift 2;;
  --evidence) EV="$2"; shift 2;; --rounds) ROUNDS="$2"; shift 2;;
  --dry-run) DRY=1; shift;; --stitch-only) STITCH_ONLY=1; shift;;
  *) echo "unknown flag $1" >&2; exit 1;;
esac; done

# ---- validation (a malformed flag used to fail deep in the loop) -------------
case "$ROUNDS" in ''|*[!0-9]*) echo "--rounds must be a positive integer (got '$ROUNDS')" >&2; exit 1;; esac
[ "$ROUNDS" -ge 1 ] || { echo "--rounds must be >= 1" >&2; exit 1; }
[ -n "$JOB" ] && [ -n "$EV" ] || { echo "--job and --evidence required" >&2; exit 1; }
# Values are interpolated into eval'd command strings below.
case "$JOB$EV$TARGET" in
  *"'"*) echo "job/evidence/target must not contain a single quote (they are eval'd)" >&2; exit 1;;
esac

mkdir -p "$EV/artifacts" "$EV/raw"
export HUNT_EVIDENCE="$EV"
SLOT_FAILURES=0; RECORD_FAILURES=0; MODEL_SWITCHES=0

run() { if [ "$DRY" = 1 ]; then echo "DRY: $*"; else eval "$*"; fi; }

if [ "$STITCH_ONLY" = 1 ]; then
  run "python3 '$HERE/route.py' stitch --job '$JOB' --evidence '$EV'"
  run "python3 '$HERE/advisor-check.py' --evidence '$EV'"
  exit 0
fi

run "python3 '$HERE/route.py' init --job '$JOB' --target '$TARGET' --evidence '$EV'"
# Behi anchor: the incremental advisor reads this file for last_reviewed_row +
# reviewed_artifacts. Without it the heartbeat has no ground truth (and
# `route.py state` errors out), so the harness creates it up-front.
run "python3 '$HERE/route.py' state --evidence '$EV' --action init"

# Scope is gate 1 of bugbounty.md §8.2 and the first thing every worker prompt
# says to read. A live run without it sends N workers to a nonexistent file.
# Checked BEFORE any other side-effecting call so a bad run fails fast.
if [ ! -f "$EV/SCOPE.md" ]; then
  if [ "$DRY" = 1 ]; then
    echo "WARN: $EV/SCOPE.md missing — a LIVE run refuses to start without it"
  else
    echo "ERROR: $EV/SCOPE.md is missing." >&2
    echo "       Every worker prompt starts by reading it; §8.2 gate 1 is 'scope locked'." >&2
    echo "       Fix: write $EV/SCOPE.md (in-scope assets, out-of-scope list, rules," >&2
    echo "       rate cap, exclusions) and re-run. Use --dry-run to preview first." >&2
    exit 2
  fi
fi

# Puppetmaster durable store alongside (same job id): artifacts inspectable at $0 reads.
if command -v puppetmaster >/dev/null 2>&1; then
  echo "--- puppetmaster route (advisory) ---"
  run "puppetmaster route 'Security audit: $TARGET (job $JOB)' --role audit 2>&1 | head -n 8"
fi

# ---- model rotation state (one index per role, persisted in the evidence dir)
chain_of() { python3 "$HERE/route.py" chain --role "$1"; }
model_idx() { local f="$EV/raw/.modelidx-$1"; if [ -f "$f" ]; then cat "$f"; else echo 0; fi; }
set_model_idx() { echo "$2" > "$EV/raw/.modelidx-$1"; }
model_at() { chain_of "$1" | sed -n "$(($(model_idx "$1") + 1))p"; }
log_switch() { # role slot from to reason
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" "$3" "$4" "$5" \
    >> "$EV/raw/model-switches.tsv"
}

# Record a worker's artifact into harness.db (warn + count, never silently
# swallow), then merge its per-slot probe log (idempotent; prose quarantined).
record_slot() {
  local role="$1" slot="$2"
  local art="$EV/artifacts/$role-$slot.json"
  local slog="$EV/raw/probe-log-$role-$slot.tsv"
  if [ "$DRY" = 1 ]; then
    echo "DRY: python3 '$HERE/route.py' record --job '$JOB' --worker '$role' --slot '$slot' --role '$role' --artifact '$art'"
    echo "DRY: python3 '$HERE/route.py' merge-probes --evidence '$EV' --slot-log '$slog' --slot '$role-$slot'"
    return
  fi
  if [ -f "$art" ]; then
    if ! python3 "$HERE/route.py" record --job "$JOB" --worker "$role" --slot "$slot" \
         --role "$role" --artifact "$art"; then
        echo "!! record FAILED for $role/$slot ($art) — artifact missing a verdict key, or schema reject" >&2
        RECORD_FAILURES=$(( RECORD_FAILURES + 1 ))
    fi
  else
    echo "WARN: no artifact $art (worker produced nothing) — heartbeat still runs"
  fi
  if [ -f "$slog" ]; then
    python3 "$HERE/route.py" merge-probes --evidence "$EV" --slot-log "$slog" --slot "$role-$slot"
  else
    echo "WARN: no slot log $slog (worker logged nothing) — heartbeat still runs"
  fi
}

# Run ONE worker slot. Produces artifacts/<role>-<slot>.json and/or
# raw/probe-log-<role>-<slot>.tsv. If a live attempt yields NEITHER, treat it as
# a MODEL failure (route exhausted / invalid credential / crash) and retry the
# slot once on the next model in the locked set, logging the switch. Previously
# a dead slot was skipped with a quiet WARN and the round advanced — which is how
# the mandatory advisor reviewer vanished for a whole round with no error.
run_slot() { # role slot label [incremental]
  local role="$1" slot="$2" label="$3" inc="${4:-}"
  local art="$EV/artifacts/$role-$slot.json"
  local slog="$EV/raw/probe-log-$role-$slot.tsv"
  local var cmd attempt=1 maxa=2 model prev
  var="BOUNTY_$(printf '%s' "$role" | tr '[:lower:]' '[:upper:]')_MODEL"
  while [ "$attempt" -le "$maxa" ]; do
    model="$(model_at "$role")"
    echo "--- $label | role=$role slot=$slot model=$model attempt=$attempt/$maxa ---"
    # route.py resolves the rotated model from $var and PRINTS the full
    # `opencode run ...` command; that printed command is what we execute.
    # (Running `env $var=... route.py worker-cmd` and eval'ing THAT would only
    # print the worker command without ever starting the worker.)
    if [ -n "$inc" ]; then
      cmd="$(env "$var=$model" python3 "$HERE/route.py" worker-cmd --job "$JOB" --role "$role" --slot "$slot" --incremental)"
    else
      cmd="$(env "$var=$model" python3 "$HERE/route.py" worker-cmd --job "$JOB" --role "$role" --slot "$slot")"
    fi
    run "$cmd"
    [ "$DRY" = 1 ] && return 0
    if [ -f "$art" ] || [ -f "$slog" ]; then
      return 0
    fi
    if [ "$attempt" -lt "$maxa" ]; then
      prev="$model"
      # advance the role's rotation index, wrapping inside the chain
      set_model_idx "$role" "$(( ($(model_idx "$role") + 1) % $(chain_of "$role" | wc -l) ))"
      MODEL_SWITCHES=$(( MODEL_SWITCHES + 1 ))
      log_switch "$role" "$slot" "$prev" "$(model_at "$role")" "slot produced no artifact and no probe log"
      echo "!! $role/$slot produced NOTHING on $prev — rotating to $(model_at "$role") and replaying the slot" >&2
    fi
    attempt=$(( attempt + 1 ))
  done
  echo "!! SLOT FAILED: $role/$slot produced no artifact and no probe log on any model in the chain" >&2
  SLOT_FAILURES=$(( SLOT_FAILURES + 1 ))
  return 1
}

# Continuous advisor heartbeat after a worker slot: deterministic gates first
# (machine half), then the judgment pass over ONLY new rows/artifacts. The
# heartbeat is a SLOT: distinct id, own artifact, own rows, recorded+merged.
heartbeat() { # label slot
  echo "--- advisor heartbeat: $1 (slot $2) ---"
  if [ "$DRY" = 1 ]; then
    echo "DRY: python3 '$HERE/advisor-check.py' --evidence '$EV'"
  else
    python3 "$HERE/advisor-check.py" --evidence "$EV"
    case $? in
      0) : ;;
      2) echo "GATE FAIL: deterministic advisor gates reported FAILs (above) — directives bind the next slot" ;;
      *) echo "GATE ERROR: advisor-check.py exit $? (no data yet, or usage error)" ;;
    esac
  fi
  run_slot advisor "$2" "$1" incremental
  record_slot advisor "$2"
}

i=1
while [ "$i" -le "$ROUNDS" ]; do
  echo "=== round $i/$ROUNDS: discover ==="
  run_slot discover "$i" "discover round $i"
  record_slot discover "$i"
  heartbeat "after discover/$i" "${i}a"
  echo "=== round $i/$ROUNDS: testcase (gap cases for skipped functions) ==="
  run_slot testcase "$i" "testcase round $i"
  record_slot testcase "$i"
  heartbeat "after testcase/$i" "${i}t"
  echo "=== round $i/$ROUNDS: exploit ==="
  run_slot exploit "$i" "exploit round $i"
  record_slot exploit "$i"
  heartbeat "after exploit/$i (round close)" "${i}e"
  i=$((i+1))
done

echo "=== stitch ==="
run "python3 '$HERE/route.py' stitch --job '$JOB' --evidence '$EV'"
run "python3 '$HERE/advisor-check.py' --evidence '$EV'"

echo "=== harness summary ==="
echo "rounds=$ROUNDS  slot_failures=$SLOT_FAILURES  record_failures=$RECORD_FAILURES  model_switches=$MODEL_SWITCHES"
if [ -f "$EV/raw/model-switches.tsv" ]; then
  echo "model switch log ($EV/raw/model-switches.tsv):"
  sed 's/^/  /' "$EV/raw/model-switches.tsv"
fi
echo "probe rows: $(grep -c . "$EV/probe-log.tsv" 2>/dev/null || echo 0) in probe-log.tsv"
echo "status:"; run "python3 '$HERE/route.py' status --job '$JOB' --evidence '$EV'"
# Non-zero exit when the swarm lost slots or artifacts: a "clean" 0 from a swarm
# that silently dropped the reviewer is worse than a loud failure.
if [ "$SLOT_FAILURES" -gt 0 ] || [ "$RECORD_FAILURES" -gt 0 ]; then
  echo "HARNESS INCOMPLETE: $SLOT_FAILURES slot(s) produced nothing, $RECORD_FAILURES record(s) failed" >&2
  exit 3
fi
exit 0
