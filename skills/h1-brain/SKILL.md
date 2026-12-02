---
name: h1-brain
description: Retrieve patterns from the hunter's local HackerOne disclosed-report DB (~/h1-brain) before probing or...
---

## What I do
I turn your local H1 disclosed-report database into in-context knowledge for
muse-spark. I do NOT train model weights — I retrieve the 3–5 most relevant
past reports so the hunt uses proven patterns and avoids duplicates.

## When to use me
- Start of any bug bounty hunt (after Phase 0 Define, before Phase 3 Discover).
- When stuck on a vuln class — pull how others broke the same pattern.
- Before writing ANY report — duplicate check against disclosed reports.

## How (bash tool, stdlib only)
```bash
python3 ~/h1-brain/query.py --stats
python3 ~/h1-brain/query.py "<vuln class> <feature keyword>" -k 5
python3 ~/h1-brain/query.py --weakness "IDOR" -k 5
```
DB: `~/h1-brain/data/h1.db`. Ingest new data:
`python3 ~/h1-brain/ingest.py --source /path/to/db.json|jsonl|csv|db|md-dir/`

## Rules
- Retrieve FIRST, then load the matching `hunt-*` skill for payloads.
- Distill hits to a 5-line checklist (entry → sink → bypass → impact proof).
  Never claim a hit as your finding; never replay payloads verbatim.
- Duplicate-looking hit = re-scope or chain to new impact, per `triage-validation`.
- Only publicly disclosed reports belong in the DB. Scope comes from the
  live program policy (see `hackerone-brain-mcp-server`), never from the DB.
- Keep hits short: titles + snippets only, so context stays lean for muse-spark.
