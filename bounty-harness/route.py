#!/usr/bin/env python3
"""bounty-harness router: model routing + durable SQLite artifact store + stitch.

Any model pilots any agent: role->model mapping comes from env (override per
run), never hardcoded. Defaults are free opencode models (verified 2026-10-04
via `opencode models`).

  BOUNTY_DISCOVER_MODEL  (default opencode/deepseek-v4.1-flash-free)
  BOUNTY_TESTCASE_MODEL   (default opencode/deepseek-v4.1-flash-free)
  BOUNTY_EXPLOIT_MODEL   (default opencode/deepseek-v4.1-flash-free)
  BOUNTY_ADVISOR_MODEL   (default opencode/deepseek-v4.1-flash-free)
Locked set (2026-10-15, operator-locked): only deepseek-v4.1-flash-free
(primary, every role) + space-bunny-free (secondary, every role) are used;
anything else falls back to the role default with a warning.

2026-10-15 upgrade (multimodel concept): `opencode/deepseek-v4.1-flash-free`
now exists on the free tier (verified via `opencode models`), so the tweets'
DeepSeek-V4.1-Flash reviewer runs DIRECTLY on all four roles — the
muse-spark-1.3 stand-in is retired, as are step-5-preview and both nemotrons.
Per-role FALLBACKS stay INSIDE the locked set for FreeUsageLimitError (429)
rotation: deepseek-v4.1-flash -> space-bunny, every role.

2026-10-10 upgrade (Jhaddix + Behi patterns, model history): the advisor ran
muse-spark-1.3-contributor-free as the DeepSeek-V4.1-Flash-class replacement
because the free tier carried no DeepSeek model at the time; nemotron held
exploit, then step-5-preview, then space-bunny (2026-10-14, after nemotron
504-died mid-slot). All superseded 2026-10-15.
- worker-cmd embeds the MANDATORY RUN CONTRACT (Jhaddix: a skim is enough to
  decide applicability, never enough to run) + --incremental advisor
  heartbeat mode (Behi: review after EVERY slot, not once per round).
- record accepts --verdict (overrides the file field); stitch matches verdict
  PREFIXES ("LEAD - ..." counts as LEAD; fixes the exact-equality miscount).

Usage:
  route.py init --job <name> --target <t> --evidence <dir>
  route.py worker-cmd --job <name> --role discover|exploit|advisor --slot <n>
      [--incremental]   (advisor heartbeat: review only new rows/artifacts)
      -> prints the `opencode run` command for that role (model-resolved)
  route.py record --job <name> --worker <w> --slot <n> --artifact <path>
      [--verdict V] [--strict]
  route.py state --evidence <dir> --action init|show|advance [--rows N]
      [--artifact PATH ...] [--directive TEXT ...] [--resolve-directives]
  route.py merge-probes --evidence <dir> --slot-log <path> [--slot TAG]
  route.py stitch --job <name>   (deterministic summary from artifacts, $0)
  route.py status --job <name>
  route.py selftest   (synthetic regression battery, no network)
State: <evidence>/harness.db (SQLite) + <evidence>/advisor-state.json.
No third-party deps.
"""
import argparse, hashlib, json, os, shlex, sqlite3, sys, time

DEFAULTS = {
    "discover": "opencode/deepseek-v4.1-flash-free",
    "testcase": "opencode/deepseek-v4.1-flash-free",
    "exploit": "opencode/deepseek-v4.1-flash-free",
    "advisor": "opencode/deepseek-v4.1-flash-free",
}
ALLOWED = {
    "opencode/deepseek-v4.1-flash-free",
    "opencode/space-bunny-free",
}  # user-locked 2-model set (2026-10-15): deepseek primary on every role,
# space-bunny secondary on every role. muse-spark-1.3 / step-5-preview /
# nemotron-3-ultra / nemotron-3.5-lightning removed per operator instruction —
# resolve_model() refuses them with a warning, so a stale env override can
# never silently resurrect one.
# EXPLICIT literal, not derived from DEFAULTS.values(): a model may be a rotation
# target in every chain without being any single role's PRIMARY. Deriving ALLOWED
# from DEFAULTS silently shrinks the set whenever a rotation-only model is added
# (that is how nemotron was dropped in the first place). Invariant enforced by
# selftest group "init fallback chains inside locked set": every FALLBACKS chain is
# a permutation of ALLOWED, and each role's primary is in ALLOWED.
# FreeUsageLimitError rotation order per role — always inside ALLOWED.
FALLBACKS = {
    "discover": ["opencode/deepseek-v4.1-flash-free",
                 "opencode/space-bunny-free"],
    "testcase": ["opencode/deepseek-v4.1-flash-free",
                 "opencode/space-bunny-free"],
    "exploit": ["opencode/deepseek-v4.1-flash-free",
                "opencode/space-bunny-free"],
    "advisor": ["opencode/deepseek-v4.1-flash-free",
                "opencode/space-bunny-free"],
}
ENV = {"discover": "BOUNTY_DISCOVER_MODEL", "testcase": "BOUNTY_TESTCASE_MODEL",
       "exploit": "BOUNTY_EXPLOIT_MODEL", "advisor": "BOUNTY_ADVISOR_MODEL"}
AGENT = {"discover": "bounty-discover", "testcase": "bounty-testcase",
         "exploit": "bounty-exploit", "advisor": "bounty-advisor"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, name TEXT UNIQUE,
  target TEXT, evidence TEXT, created REAL, status TEXT);
CREATE TABLE IF NOT EXISTS leases(id INTEGER PRIMARY KEY, job TEXT, worker TEXT,
  slot INTEGER, role TEXT, model TEXT, pid INTEGER, started REAL, heartbeat REAL,
  status TEXT);
CREATE TABLE IF NOT EXISTS artifacts(id INTEGER PRIMARY KEY, job TEXT, worker TEXT,
  slot INTEGER, path TEXT, sha256 TEXT, recorded REAL, verdict TEXT);
"""

# One artifact row per (job, worker, slot). Historically the table had no
# constraint, so re-recording a slot (routine when a worker is patched after
# review, or when a model rotation replays a slot) inserted a SECOND row and
# `stitch` double-listed the same finding — documented 3x in MEMORY as
# "record is non-idempotent". Migration below dedupes then enforces it.
UNIQUE_ART = "CREATE UNIQUE INDEX IF NOT EXISTS artifacts_slot ON artifacts(job,worker,slot)"


def _migrate_artifacts(c):
    """Dedupe (keep the newest row per slot), then enforce the unique index.

    Runs on every open: cheap when the index already exists (IntegrityError
    branch skipped), and it heals any pre-fix evidence dir on first touch.
    """
    try:
        c.execute(UNIQUE_ART)
    except sqlite3.IntegrityError:
        # Existing duplicates: keep the highest id per (job,worker,slot).
        c.execute(
            "DELETE FROM artifacts WHERE id NOT IN "
            "(SELECT MAX(id) FROM artifacts GROUP BY job,worker,slot)")
        c.execute(UNIQUE_ART)
    c.commit()


def db_for(evidence):
    d = os.path.abspath(evidence)
    os.makedirs(d, exist_ok=True)
    c = sqlite3.connect(os.path.join(d, "harness.db"))
    c.executescript(SCHEMA)
    _migrate_artifacts(c)
    return c


def resolve_model(role):
    m = os.environ.get(ENV[role], DEFAULTS[role])
    if m not in ALLOWED:
        sys.stderr.write(f"WARN: {m} not in locked set; falling back to {DEFAULTS[role]}\n")
        return DEFAULTS[role]
    return m


def fallback_chain(role):
    primary = resolve_model(role)
    return [primary] + [m for m in FALLBACKS[role] if m != primary]


def cmd_init(a):
    c = db_for(a.evidence)
    try:
        c.execute("INSERT INTO jobs(name,target,evidence,created,status) VALUES(?,?,?,?,?)",
                  (a.job, a.target, os.path.abspath(a.evidence), time.time(), "open"))
        c.commit()
    except sqlite3.IntegrityError:
        pass
    print(json.dumps({"job": a.job, "evidence": os.path.abspath(a.evidence),
                      "models": {r: resolve_model(r) for r in DEFAULTS},
                      "fallbacks": {r: fallback_chain(r) for r in DEFAULTS}}))


def cmd_worker_cmd(a):
    model = resolve_model(a.role)
    agent = AGENT[a.role]
    # Path to the job's SCOPE.md (next to the harness.db-less evidence dir the
    # operator points at); falls back to the CWD copy.
    ev = os.environ.get("HUNT_EVIDENCE", "").strip()
    scope = os.path.join(os.path.abspath(ev), "SCOPE.md") if ev else "SCOPE.md"
    chain = " -> ".join(fallback_chain(a.role)[1:])
    prompt = (
        f"You are slot {a.slot} ({a.role}) on job '{a.job}'.\n"
        f"MANDATORY RUN CONTRACT: FIRST read {scope} in full AND your agent file "
        f"~/.config/opencode/agents/{agent}.md in full, plus every reference it "
        f"checks. A skim is enough to decide applicability, NEVER enough to run. "
        f"Complete every checked box; each ends [x] (artifact on disk) / "
        f"[N/A - reason] / BLOCKED - why. Summarizing a step instead of "
        f"producing its artifact is a gate FAILURE, not done.\n"
        f"Evidence dir: {ev or os.getcwd()}\n"
        f"Append ONE row per live request to raw/probe-log-{a.role}-{a.slot}.tsv "
        f"(8 tab-separated columns; the harness merges it into probe-log.tsv — "
        f"never write probe-log.tsv directly).\n"
        f"Write your artifact to artifacts/{a.role}-{a.slot}.json\n"
        f"Mandatory: a benign CONTROL request before each payload family; body-diff (status "
        f"code alone is not a differential); fresh 8+ char random alphanumeric markers; own "
        f"accounts/fixtures only; never a destructive verb on an object you did not create.\n"
        f"Never file or claim a hygiene/info item - this program excludes them explicitly.\n"
        f"On FreeUsageLimitError/429: rotate model in order {chain}, log the "
        f"switch in your artifact, and keep going (quotas are per-model)."
    )
    if getattr(a, "incremental", False):
        prompt += (
            "\nHEARTBEAT MODE (incremental): read advisor-state.json "
            "(last_reviewed_row, reviewed_artifacts); review ONLY new probe-log "
            "rows + new/changed artifacts since that state; verify compliance "
            "with the previous review's directives FIRST; append to "
            "advisor-reviews.md; update advisor-state.json."
        )
    # shell-quote, do NOT json.dumps: json.dumps emits literal \n escapes which
    # `eval` then hands to the worker as backslash-n text, so every worker saw a
    # one-line prompt. shlex.quote preserves the real newlines (and is safe under
    # the `eval "$*"` in hunt.sh, including quotes and $ in paths/prompts).
    print(f"opencode run --agent {agent} -m {model} {shlex.quote(prompt)}")


# Minimal artifact schemas: base (enforced) + per-role required keys (warnings
# by default, fatal with --strict). Keeps a malformed worker artifact from
# silently entering the stitch.
ROLE_REQUIRED = {
    "discover": ["routes_mapped", "leads", "killed", "probe_count"],
    "testcase": ["functions_mapped", "gaps", "testcases", "probe_count"],
    "exploit": ["lead_ref", "verdict", "chain", "repro_commands", "probe_count"],
    "advisor": ["verdicts", "directives"],
}
TESTCASE_REQUIRED = ["id", "endpoint", "steps", "oracle"]


def _validate_artifact(worker, doc):
    """Returns (verdict, warnings). Raises ValueError on base-schema failure."""
    if not isinstance(doc, dict):
        raise ValueError("artifact root must be a JSON object")
    verdict = str(doc.get("verdict", ""))
    role = worker.split("-")[0] if "-" in worker else worker
    req = ROLE_REQUIRED.get(worker, ROLE_REQUIRED.get(role, []))
    warnings = []
    for k in req:
        if k not in doc:
            if worker.startswith("advisor") or role == "advisor":
                continue  # advisor schema is advisory-only (see below)
            warnings.append(f"missing key '{k}'")
    if worker.startswith("testcase") or role == "testcase":
        for tc in doc.get("testcases", []) or []:
            for k in TESTCASE_REQUIRED:
                if k not in tc:
                    warnings.append(f"testcase '{tc.get('id', '?')}' missing '{k}'")
                    break
    if role == "advisor" or worker.startswith("advisor"):
        if not any(k in doc for k in ("verdicts", "directives", "reviews", "summary")):
            warnings.append("advisor artifact has none of verdicts/directives/reviews/summary")
    return verdict, warnings


def cmd_chain(a):
    """Print the role's model chain, primary first, one per line.

    hunt.sh indexes into this to ROTATE AT RUNTIME when a worker slot produces
    neither an artifact nor a probe log (the historical harness had no runtime
    rotation: the model was resolved once at init and a dead slot was skipped
    with a quiet WARN, so the mandatory advisor could vanish for a whole round).
    """
    for m in fallback_chain(a.role):
        print(m)


def cmd_record(a):
    ev = None
    # find evidence dir: walk from artifact path up to harness.db
    p = os.path.abspath(a.artifact)
    d = os.path.dirname(p)
    while d != "/":
        if os.path.exists(os.path.join(d, "harness.db")):
            ev = d
            break
        d = os.path.dirname(d)
    if not ev:
        sys.exit("record: no harness.db found above artifact path")
    raw = open(p, "rb").read()
    h = hashlib.sha256(raw).hexdigest()
    try:
        doc = json.loads(raw)
    except Exception as e:
        sys.exit(f"record: artifact is not valid JSON ({e})")
    try:
        file_verdict, warnings = _validate_artifact(a.worker, doc)
    except ValueError as e:
        sys.exit(f"record: schema reject ({e})")
    verdict = getattr(a, "verdict", "") or file_verdict
    if not verdict:
        sys.exit("record: no verdict in artifact and no --verdict given")
    for w in warnings:
        print(f"WARN schema {a.worker}-{a.slot}: {w}")
    if warnings and getattr(a, "strict", False):
        sys.exit(f"record: --strict reject ({len(warnings)} schema warnings)")
    c = db_for(ev)
    # Idempotent: one row per (job,worker,slot). INSERT OR REPLACE means
    # re-recording a patched artifact UPDATES the row instead of duplicating it
    # (the 4th documented "record is non-idempotent" occurrence).
    c.execute("INSERT OR REPLACE INTO artifacts(job,worker,slot,path,sha256,recorded,verdict)"
              " VALUES(?,?,?,?,?,?,?)",
              (a.job, a.worker, a.slot, p, h, time.time(), verdict))
    # Leases: keep `status` meaningful even though hunt.sh launches the worker
    # as a plain child process (no pid we can trust). Insert-if-absent, then the
    # UPDATE below marks the slot as having produced an artifact.
    c.execute("INSERT OR IGNORE INTO leases(job,worker,slot,role,model,pid,started,"
              "heartbeat,status) VALUES(?,?,?,?,?,?,?,?,?)",
              (a.job, a.worker, a.slot, getattr(a, "role", "") or a.worker.split("-")[0], "", 0,
               time.time(), time.time(), "artifact"))
    c.execute("UPDATE leases SET heartbeat=?, status='artifact' WHERE job=? AND worker=? AND slot=?",
              (time.time(), a.job, a.worker, a.slot))
    c.commit()
    out = {"recorded": p, "sha256": h[:16], "verdict": verdict}
    if warnings:
        out["schema_warnings"] = warnings
    print(json.dumps(out))
    return out


def _stitch_collect(evidence, job):
    """Returns (confirmed, leads, killed, n) lists; shared by stitch + selftest.

    The DB `verdict` column is AUTHORITATIVE (it is what `record` resolved, and
    it is where a `--verdict` override lands). Previously the artifact FILE's
    verdict won, so `record --verdict 'LEAD - override'` was recorded as a lead
    and then stitched back as whatever the unpatched file said.
    """
    c = db_for(evidence)
    rows = c.execute("SELECT worker,slot,path,sha256,verdict FROM artifacts WHERE job=? ORDER BY slot",
                     (job,)).fetchall()
    confirmed, leads, killed = [], [], []
    seen = set()
    for worker, slot, path, sha, verdict in rows:
        # Defensive: a pre-fix DB may still hold duplicate slot rows.
        if (worker, slot) in seen:
            continue
        seen.add((worker, slot))
        try:
            doc = json.load(open(path))
        except Exception as e:
            killed.append(f"{worker}-{slot}: UNREADABLE ({e})")
            continue
        v = str(verdict or doc.get("verdict", "")).upper()
        ref = f"{worker}-{slot} [{sha[:12]}]"
        if v.startswith("CONFIRMED"):
            confirmed.append(ref + ": " + str(doc.get("chain", doc.get("routes_mapped", "")))[:160])
        elif v.startswith("LEAD"):
            leads.append(ref)
        else:
            killed.append(ref)
    return confirmed, leads, killed, len(seen)


def cmd_stitch(a):
    confirmed, leads, killed, n = _stitch_collect(a.evidence, a.job)
    print(f"== STITCH job={a.job} artifacts={n} ==")
    print(f"CONFIRMED ({len(confirmed)}):")
    for x in confirmed:
        print(f"  + {x}")
    print(f"OPEN LEADS ({len(leads)}):")
    for x in leads:
        print(f"  ? {x}")
    print(f"KILLED/OTHER ({len(killed)}):")
    for x in killed:
        print(f"  - {x}")


def _state_path(evidence):
    return os.path.join(os.path.abspath(evidence), "advisor-state.json")


def cmd_state(a):
    ev = os.path.abspath(a.evidence)
    os.makedirs(ev, exist_ok=True)
    sp = _state_path(ev)
    if a.action == "init":
        if not os.path.exists(sp):
            json.dump({"last_reviewed_row": 0, "reviewed_artifacts": {},
                       "open_directives": [], "updated": time.time()},
                      open(sp, "w"), indent=1)
        print(json.dumps(json.load(open(sp))))
        return
    if not os.path.exists(sp):
        sys.exit("state: no advisor-state.json — run `state --action init` first")
    st = json.load(open(sp))
    if a.action == "show":
        print(json.dumps(st, indent=1))
        return
    if a.action == "advance":
        if getattr(a, "rows", None) is not None:
            st["last_reviewed_row"] = int(a.rows)
        for p in getattr(a, "artifact", None) or []:
            ap = os.path.abspath(p)
            try:
                st["reviewed_artifacts"][ap] = hashlib.sha256(open(ap, "rb").read()).hexdigest()[:16]
            except Exception as e:
                sys.exit(f"state: cannot hash {p} ({e})")
        for d in getattr(a, "directive", None) or []:
            st["open_directives"].append(d)
        if getattr(a, "resolve_directives", False):
            st["open_directives"] = []
        st["updated"] = time.time()
        json.dump(st, open(sp, "w"), indent=1)
        print(json.dumps(st, indent=1))
        return
    sys.exit(f"state: unknown action {a.action}")


def cmd_merge_probes(a):
    """Merge a per-slot probe log into the shared probe-log.tsv. IDEMPOTENT.

    Valid = exactly 8 tab-separated columns (the Haufe rule: workers leak
    markdown prose into the TSV). Invalid rows are relocated — never deleted —
    to evidence/probe-log-sidecar-nonprobe.txt. Returns JSON counts.

    Idempotency (documented 3x in MEMORY as "merge-probes is NOT idempotent"):
      * an exact-duplicate line already present in probe-log.tsv is skipped;
      * a slot log already merged at the same sha256 is skipped wholesale via
        evidence/merge-state.json (use --force to re-merge anyway).
    Per-slot logs are the source of truth; probe-log.tsv is derived state.
    """
    ev = os.path.abspath(a.evidence)
    os.makedirs(ev, exist_ok=True)
    shared = os.path.join(ev, "probe-log.tsv")
    sidecar = os.path.join(ev, "probe-log-sidecar-nonprobe.txt")
    mstate_p = os.path.join(ev, "merge-state.json")
    slot = os.path.abspath(a.slot_log)
    if not os.path.exists(slot):
        sys.exit(f"merge-probes: slot log not found: {slot}")
    tag = getattr(a, "slot", "") or os.path.basename(slot)
    force = bool(getattr(a, "force", False))

    slot_raw = open(slot, "rb").read()
    slot_sha = hashlib.sha256(slot_raw).hexdigest()[:16]
    mstate = {}
    if os.path.exists(mstate_p):
        try:
            mstate = json.load(open(mstate_p))
        except Exception:
            mstate = {}
    prev = mstate.get(slot)
    if prev and prev.get("sha256") == slot_sha and not force:
        out = {"slot_log": slot, "skipped": True, "reason": "already merged at same sha256",
               "sha256": slot_sha, "merged": 0, "quarantined": 0, "shared": shared,
               "sidecar": sidecar, "rows_in_slot_log": prev.get("rows", 0)}
        print(json.dumps(out))
        return out

    existing = set()
    if os.path.exists(shared):
        existing = {l.rstrip("\n") for l in open(shared).read().splitlines() if l.strip()}
    merged, dup, quarantined = 0, 0, 0
    with open(shared, "a") as out, open(sidecar, "a") as bad:
        for line in slot_raw.decode("utf-8", "replace").splitlines():
            if not line.strip():
                continue
            cols = line.rstrip("\n").split("\t")
            if len(cols) == 8:
                norm = line.rstrip("\n")
                if norm in existing:
                    dup += 1
                    continue
                existing.add(norm)
                out.write(norm + "\n")
                merged += 1
            else:
                bad.write(f"[{tag}] {line.strip()}\n")
                quarantined += 1
    mstate[slot] = {"sha256": slot_sha, "rows": merged + quarantined, "tag": tag,
                    "merged_at": time.time()}
    json.dump(mstate, open(mstate_p, "w"), indent=1)
    out_counts = {"slot_log": slot, "sha256": slot_sha, "merged": merged,
                  "skipped_duplicates": dup, "quarantined": quarantined,
                  "shared": shared, "sidecar": sidecar,
                  "shared_rows_now": sum(1 for l in open(shared).read().splitlines() if l.strip())}
    print(json.dumps(out_counts))
    return out_counts


def cmd_status(a):
    c = db_for(a.evidence)
    print("leases:")
    for r in c.execute("SELECT worker,slot,role,model,status,heartbeat FROM leases WHERE job=?", (a.job,)):
        print("  ", r)
    print("artifacts:")
    for r in c.execute("SELECT worker,slot,verdict,sha256 FROM artifacts WHERE job=?", (a.job,)):
        print("  ", r)


def lease(a, worker, pid):
    c = db_for(a.evidence)
    c.execute("INSERT INTO leases(job,worker,slot,role,model,pid,started,heartbeat,status)"
              " VALUES(?,?,?,?,?,?,?,?,?)",
              (a.job, worker, a.slot, a.role, resolve_model(a.role), pid,
               time.time(), time.time(), "running"))
    c.commit()


def cmd_selftest(a):
    """Synthetic regression battery (no network): exercises record schema,
    verdict-prefix stitch, W4 scoping, merge-probes quarantine, and state.
    Exit 0 = all assertions hold, 2 = regression."""
    import shutil
    import tempfile
    import io
    from contextlib import redirect_stdout
    failures = []

    def check(name, cond, detail=""):
        print(("  ok " if cond else "  REGRESSION ") + name + (f" ({detail})" if detail and not cond else ""))
        if not cond:
            failures.append(name)

    ev = tempfile.mkdtemp(prefix="harness-selftest-")
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        os.makedirs(os.path.join(ev, "artifacts"))
        # init
        ns = argparse.Namespace(job="t", target="s", evidence=ev)
        cmd_init(ns)
        check("init fallback chains inside locked set",
              FALLBACKS["advisor"][0] == DEFAULTS["advisor"]
              and all(set(v) == ALLOWED for v in FALLBACKS.values()))
        # 1. NEGATIVE artifact containing the word "confirmed" must NOT trip W4
        neg = {"verdict": "NEGATIVE", "notes": "0 confirmed findings",
               "tools_used": ["python"], "marker": "abcdefgh"}
        json.dump(neg, open(os.path.join(ev, "artifacts", "discover-1.json"), "w"))
        r = cmd_record(argparse.Namespace(job="t", worker="discover", slot="1",
                                          artifact=os.path.join(ev, "artifacts", "discover-1.json"),
                                          verdict=""))
        check("record NEGATIVE", r["verdict"] == "NEGATIVE", str(r))
        # 2. LEAD with dash-suffix verdict must stitch as lead
        lead = {"verdict": "LEAD - 1 high-value lead", "tools_used": ["python", "curl"],
                "marker": "abcdefgh", "testcases": [{"id": "T1", "endpoint": "/x",
                "steps": ["s"], "oracle": "o"}]}
        json.dump(lead, open(os.path.join(ev, "artifacts", "testcase-1.json"), "w"))
        cmd_record(argparse.Namespace(job="t", worker="testcase", slot="1",
                                      artifact=os.path.join(ev, "artifacts", "testcase-1.json"),
                                      verdict=""))
        # 3. single-tool CONFIRMED records fine (gate catches it, not record)
        conf = {"verdict": "CONFIRMED", "chain": "x", "tools_used": ["curl"],
                "marker": "abcdefgh"}
        json.dump(conf, open(os.path.join(ev, "artifacts", "exploit-1.json"), "w"))
        cmd_record(argparse.Namespace(job="t", worker="exploit", slot="1",
                                      artifact=os.path.join(ev, "artifacts", "exploit-1.json"),
                                      verdict=""))
        confirmed, leads, killed, n = _stitch_collect(ev, "t")
        check("stitch counts 1/1/1", (len(confirmed), len(leads), len(killed), n) == (1, 1, 1, 3),
              f"{len(confirmed)}/{len(leads)}/{len(killed)}/{n}")
        # 4. --verdict override
        r2 = cmd_record(argparse.Namespace(job="t", worker="discover", slot="2",
                                           artifact=os.path.join(ev, "artifacts", "discover-1.json"),
                                           verdict="LEAD - override"))
        check("record --verdict override", r2["verdict"] == "LEAD - override", str(r2))
        # 5. invalid JSON rejected
        open(os.path.join(ev, "artifacts", "bad.json"), "w").write("{nope")
        try:
            cmd_record(argparse.Namespace(job="t", worker="discover", slot="9",
                                          artifact=os.path.join(ev, "artifacts", "bad.json"),
                                          verdict=""))
            check("record rejects invalid JSON", False, "no exit")
        except SystemExit as e:
            check("record rejects invalid JSON", e.code != 0, str(e.code))
        # 6. missing verdict rejected
        json.dump({"notes": "no verdict here"},
                  open(os.path.join(ev, "artifacts", "noverdict.json"), "w"))
        try:
            cmd_record(argparse.Namespace(job="t", worker="discover", slot="9",
                                          artifact=os.path.join(ev, "artifacts", "noverdict.json"),
                                          verdict=""))
            check("record rejects missing verdict", False, "no exit")
        except SystemExit as e:
            check("record rejects missing verdict", e.code != 0, str(e.code))
        # 7. advisor-check: W4 only on exploit, never on discover NEGATIVE
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "advisor_check", os.path.join(here, "advisor-check.py"))
        advisor_check = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(advisor_check)
        code = advisor_check.check(argparse.Namespace(evidence=ev, json=False))
        check("advisor-check exit 2 (W4+T0)", code == 2, str(code))
        # 7b. W12: a "host is dead" claim with no browser attempt must FAIL;
        #      W13: a CONFIRMED claim with no hunt-* skill cited must FAIL.
        ev2 = tempfile.mkdtemp(prefix="harness-w12-")
        try:
            os.makedirs(os.path.join(ev2, "artifacts"))
            open(os.path.join(ev2, "SCOPE.md"), "w").write("# scope\n")
            open(os.path.join(ev2, "probe-log.tsv"), "w").write(
                "t\tGET\thost\t/ep\tf\t200\t1\tabc\thttps://x/\n")
            dead = {"verdict": "NEGATIVE", "routes_mapped": ["/a"], "leads": [],
                    "killed": ["shop host is dead after 403 on every path"],
                    "probe_count": 1}
            json.dump(dead, open(os.path.join(ev2, "artifacts", "discover-1.json"), "w"))
            r1 = advisor_check.check(argparse.Namespace(evidence=ev2, json=True))
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                advisor_check.check(argparse.Namespace(evidence=ev2, json=True))
            out2 = buf2.getvalue()
            check("W12 FAILs a dead-host claim with no browser attempt",
                  any("W12" in f for f in json.loads(
                      out2[out2.index('{"artifacts"'):out2.rindex("}") + 1])["fails"]),
                  out2[-200:])
            # negated claim + browser evidence must NOT fail
            alive = {"verdict": "NEGATIVE", "routes_mapped": ["/a"], "leads": [],
                     "killed": ["shop host is not dead; playwright rendered the page "
                                "after AWS WAF returned 202 on every curl"],
                     "probe_count": 1}
            json.dump(alive, open(os.path.join(ev2, "artifacts", "discover-1.json"), "w"))
            buf3 = io.StringIO()
            with redirect_stdout(buf3):
                advisor_check.check(argparse.Namespace(evidence=ev2, json=True))
            out3 = buf3.getvalue()
            fails3 = json.loads(out3[out3.index('{"artifacts"'):out3.rindex("}") + 1])["fails"]
            check("W12 does not fire on a negated claim with browser evidence",
                  not any("W12" in f for f in fails3), str(fails3))
            # W13: CONFIRMED with no skill citation
            noskill = {"verdict": "CONFIRMED", "chain": "x -> y", "repro_commands": ["c"],
                       "probe_count": 1, "tools_used": ["curl", "python"],
                       "marker": "abcdefgh", "body diff": "done"}
            json.dump(noskill, open(os.path.join(ev2, "artifacts", "exploit-1.json"), "w"))
            buf4 = io.StringIO()
            with redirect_stdout(buf4):
                advisor_check.check(argparse.Namespace(evidence=ev2, json=True))
            out4 = buf4.getvalue()
            fails4 = json.loads(out4[out4.index('{"artifacts"'):out4.rindex("}") + 1])["fails"]
            check("W13 FAILs a CONFIRMED claim with no hunt-* skill cited",
                  any("W13" in f for f in fails4), str(fails4))
            # same claim WITH skills_loaded must pass W13
            json.dump(dict(noskill, skills_loaded=["hunt-xss"]),
                      open(os.path.join(ev2, "artifacts", "exploit-1.json"), "w"))
            buf5 = io.StringIO()
            with redirect_stdout(buf5):
                advisor_check.check(argparse.Namespace(evidence=ev2, json=True))
            out5 = buf5.getvalue()
            fails5 = json.loads(out5[out5.index('{"artifacts"'):out5.rindex("}") + 1])["fails"]
            check("W13 passes once skills_loaded is recorded",
                  not any("W13" in f for f in fails5), str(fails5))
        finally:
            shutil.rmtree(ev2, ignore_errors=True)
        # 8. merge-probes: 2 valid + 1 prose + blank
        slotlog = os.path.join(ev, "slot.tsv")
        open(slotlog, "w").write(
            "t1\thost\t/ep\tfam\tGET\t200\t12\tok\n"
            "# markdown prose leaked by a worker\n"
            "t2\thost\t/ep2\tfam\tGET\t404\t5\tno\n\n")
        m = cmd_merge_probes(argparse.Namespace(evidence=ev, slot_log=slotlog,
                                                slot="s1", force=False))
        check("merge-probes 2 merged/1 quarantined",
              m["merged"] == 2 and m["quarantined"] == 1, str(m))
        # 9. state lifecycle
        cmd_state(argparse.Namespace(evidence=ev, action="init", rows=None, artifact=None,
                                     directive=None, resolve_directives=False))
        cmd_state(argparse.Namespace(evidence=ev, action="advance", rows=2,
                                     artifact=[slotlog], directive=["probe /ep"],
                                     resolve_directives=False))
        st = json.load(open(os.path.join(ev, "advisor-state.json")))
        check("state advance", st["last_reviewed_row"] == 2 and len(st["open_directives"]) == 1,
              str(st))
        # 10. worker-cmd incremental flag
        old = os.environ.get("HUNT_EVIDENCE", None)
        os.environ["HUNT_EVIDENCE"] = ev
        buf = io.StringIO()
        with redirect_stdout(buf):
            cmd_worker_cmd(argparse.Namespace(job="t", role="advisor", slot="1", incremental=True))
        if old is None:
            del os.environ["HUNT_EVIDENCE"]
        else:
            os.environ["HUNT_EVIDENCE"] = old
        check("worker-cmd --incremental heartbeat text",
              "HEARTBEAT MODE" in buf.getvalue() and "MANDATORY RUN CONTRACT" in buf.getvalue())
        # 11. worker prompt is SHELL-quoted: real newlines, no literal backslash-n
        #     (json.dumps produced a one-line \n-escaped blob under eval).
        with redirect_stdout(buf):
            cmd_worker_cmd(argparse.Namespace(job="t", role="discover", slot="1",
                                              incremental=False))
        cmdout = buf.getvalue().strip()
        check("worker-cmd prompt has real newlines",
              "\n" in cmdout and "\\n" not in cmdout, cmdout[:120])
        # 12. record is IDEMPOTENT: same (job,worker,slot) twice = one row
        n_before = len(db_for(ev).execute("SELECT * FROM artifacts WHERE job='t'").fetchall())
        cmd_record(argparse.Namespace(job="t", worker="discover", slot="1",
                                      artifact=os.path.join(ev, "artifacts", "discover-1.json"),
                                      verdict=""))
        n_after = len(db_for(ev).execute("SELECT * FROM artifacts WHERE job='t'").fetchall())
        check("record idempotent (no duplicate slot row)", n_before == n_after,
              f"{n_before} -> {n_after}")
        # 13. stitch honours the RECORDED verdict, not the file's (--verdict wins)
        ov = os.path.join(ev, "artifacts", "override.json")
        json.dump({"verdict": "NEGATIVE", "tools_used": ["python"], "marker": "abcdefgh"},
                  open(ov, "w"))
        cmd_record(argparse.Namespace(job="t", worker="discover", slot="3", artifact=ov,
                                      verdict="LEAD - db verdict wins"))
        c2, l2, k2, n2 = _stitch_collect(ev, "t")
        check("stitch honours DB verdict (--verdict override)",
              any("discover-3" in x for x in l2) and not any("discover-3" in x for x in k2),
              f"leads={l2} killed={k2}")
        # 14. merge-probes is IDEMPOTENT: second merge skips; --force dedupes rows
        m2 = cmd_merge_probes(argparse.Namespace(evidence=ev, slot_log=slotlog,
                                                 slot="s1", force=False))
        check("merge-probes skips an already-merged slot log",
              m2.get("skipped") is True, str(m2))
        rows_after_skip = sum(1 for l in open(os.path.join(ev, "probe-log.tsv"))
                              .read().splitlines() if l.strip())
        m3 = cmd_merge_probes(argparse.Namespace(evidence=ev, slot_log=slotlog,
                                                 slot="s1", force=True))
        rows_after_force = sum(1 for l in open(os.path.join(ev, "probe-log.tsv"))
                               .read().splitlines() if l.strip())
        check("merge-probes --force adds no duplicate rows",
              rows_after_force == rows_after_skip == 2 and m3["skipped_duplicates"] == 2,
              f"{rows_after_skip} -> {rows_after_force} {m3}")
    finally:
        shutil.rmtree(ev, ignore_errors=True)
    if failures:
        print(f"SELFTEST FAIL ({len(failures)}): {failures}")
        return 2
    print("SELFTEST PASS: all 18 groups hold")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="c", required=True)
    p = sub.add_parser("init"); p.add_argument("--job", required=True)
    p.add_argument("--target", default=""); p.add_argument("--evidence", required=True)
    p = sub.add_parser("worker-cmd"); p.add_argument("--job", required=True)
    p.add_argument("--role", required=True, choices=list(DEFAULTS)); p.add_argument("--slot", default="0")
    p.add_argument("--incremental", action="store_true",
                   help="advisor heartbeat: review only new rows/artifacts")
    p = sub.add_parser("chain"); p.add_argument("--role", required=True,
                   choices=list(DEFAULTS), help="model chain for a role, primary first")
    p = sub.add_parser("record"); p.add_argument("--job", required=True)
    p.add_argument("--worker", required=True); p.add_argument("--slot", default="0")
    p.add_argument("--role", default="", help="role for the lease row (default: worker prefix)")
    p.add_argument("--artifact", required=True)
    p.add_argument("--verdict", default="",
                   help="override verdict (else read from the artifact file)")
    p.add_argument("--strict", action="store_true",
                   help="reject on any schema warning (default: warn only)")
    p = sub.add_parser("state"); p.add_argument("--evidence", required=True)
    p.add_argument("--action", required=True, choices=["init", "show", "advance"])
    p.add_argument("--rows", default=None, help="set last_reviewed_row")
    p.add_argument("--artifact", default=None, action="append",
                   help="mark artifact reviewed (repeatable)")
    p.add_argument("--directive", default=None, action="append",
                   help="append an open directive (repeatable)")
    p.add_argument("--resolve-directives", action="store_true",
                   help="clear the open-directives list")
    p = sub.add_parser("merge-probes"); p.add_argument("--evidence", required=True)
    p.add_argument("--slot-log", required=True)
    p.add_argument("--slot", default="")
    p.add_argument("--force", action="store_true",
                   help="re-merge even if this slot log was merged at the same sha256")
    p = sub.add_parser("stitch"); p.add_argument("--job", required=True)
    p.add_argument("--evidence", required=True)
    p = sub.add_parser("status"); p.add_argument("--job", required=True)
    p.add_argument("--evidence", required=True)
    p = sub.add_parser("selftest")
    args = ap.parse_args()
    fn = {"init": cmd_init, "worker-cmd": cmd_worker_cmd, "chain": cmd_chain,
          "record": cmd_record,
          "state": cmd_state, "merge-probes": cmd_merge_probes,
          "stitch": cmd_stitch, "status": cmd_status, "selftest": cmd_selftest}[args.c]
    r = fn(args)
    if isinstance(r, int):
        sys.exit(r)
