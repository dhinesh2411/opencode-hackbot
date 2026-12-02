#!/usr/bin/env python3
"""advisor-check.py: deterministic weak-reasoning gates (W1-W10) over worker artifacts.

Reads artifacts/*.json + probe-log.tsv in an evidence dir and emits PASS/FAIL
per gate per claim. This is the machine half of the advisor (Behi pattern:
fast worker model + continuous reviewer); the bounty-advisor agent does the
judgment half. Stdlib only.

  advisor-check.py --evidence /tmp/opencode/<hunt> [--json]

Exit 0 = all pass. Exit 2 = FAILs present (listed). Exit 1 = usage/no data.

2026-10-10 upgrade: W4/W5 fire ONLY on verdict-field CONFIRMED (the old
substring match false-positived on NEGATIVE artifacts that merely contain the
word "confirmed"); W11 notes missing run-contract citations; --json supports
the hunt.sh continuous-heartbeat machine path.

2026-10-12 upgrade: W12 FAILs a "this host/asset is dead or closed" claim that
has no browser attempt AND no WAF-shape citation (curl 202/challenge is not
proof of death — Haufe shop.haufe.de lost 60 curl probes to an AWS-WAF 202 and
only a real browser rendered it); W13 FAILs a CONFIRMED/LEAD claim that cites no
hunt-* skill and records no skills_loaded, because `skill` being *allowed* never
made it *mandatory*.
"""
import argparse, json, os, re, sys

HYGIENE_ALONE = ["missing hsts", "no hsts", "missing csp", "weak csp", "spf", "dmarc",
                 "server banner", "version disclosure", "cookie flag", "tabnabbing",
                 "self-xss", "logout csrf", "tls 1.0", "tls1.0", "clickjacking"]
FUTURE_WORK = ["future work", "next steps", "could try", "should try", "to be tested",
               "left for later", "out of time"]
ENGLISH_MARKERS = {"test", "xss", "alert", "admin", "password", "search", "query", "hello"}


def load_artifacts(ev):
    d = os.path.join(ev, "artifacts")
    docs = []
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                try:
                    docs.append((f, json.load(open(os.path.join(d, f)))))
                except Exception as e:
                    docs.append((f, {"_unreadable": str(e)}))
    return docs


def probe_rows(ev):
    p = os.path.join(ev, "probe-log.tsv")
    if not os.path.exists(p):
        return []
    return [l for l in open(p).read().splitlines() if l.strip()]


def check(args):
    ev = os.path.abspath(args.evidence)
    docs = load_artifacts(ev)
    probes = probe_rows(ev)
    fails, notes = [], []
    if not docs:
        print("NO-DATA: no artifacts/*.json yet")
        return 1
    if not probes:
        fails.append("W0: no probe-log.tsv rows — coverage unproven")

    for fname, doc in docs:
        tag = fname
        if "_unreadable" in doc:
            fails.append(f"W?: {tag} unreadable JSON")
            continue
        text = json.dumps(doc).lower()
        # Verdict-field truth: only a verdict of CONFIRMED* is a finding claim.
        # (Substring matches on the bare word "confirmed" false-positive on
        # NEGATIVE artifacts — 2026-10-10 fix.)
        verdict_field = str(doc.get("verdict", "")).upper()
        claims_confirmed = verdict_field.startswith("CONFIRMED")
        # W1 marker discipline
        for m in re.findall(r'"marker"\s*:\s*"([^"]+)"', json.dumps(doc)):
            if len(m) < 8 or m.lower() in ENGLISH_MARKERS:
                fails.append(f"W1 {tag}: weak marker '{m}'")
        # W2 body-diff
        if any(k in text for k in ["bypass", "confirmed"]) and "body" not in text and "diff" not in text:
            notes.append(f"W2? {tag}: claims bypass/confirm without body-diff evidence")
        # W4 single-tool (verdict-field gated)
        tools = set(re.findall(r'\b(curl|burp|python|playwright|dalfox|sqlmap|nuclei|ffuf)\b', text))
        if claims_confirmed and len(tools) < 2:
            fails.append(f"W4 {tag}: CONFIRMED from <2 independent tools ({sorted(tools)})")
        # W5 hygiene-alone (verdict-field gated)
        if claims_confirmed and any(h in text for h in HYGIENE_ALONE) \
                and not any(k in text for k in ["cookie theft", "pii", "ato", "rce", "takeover"]):
            fails.append(f"W5 {tag}: hygiene-alone filed as finding")
        # W7 future-work
        fw = [s for s in FUTURE_WORK if s in text]
        if fw:
            fails.append(f"W7 {tag}: future-work language executed nothing ({fw[0]!r})")
        # W10 duplicate check
        if "confirmed" in text and "h1-brain" not in text and "duplicate" not in text:
            notes.append(f"W10? {tag}: no h1-brain duplicate check logged")
        # W12 a host written off as dead/closed without a browser attempt.
        # Curl 202/challenge/403 is NOT proof a host is dead (Haufe shop.haufe.de:
        # 60 curl probes = AWS-WAF 202, a real browser rendered the whole site).
        # Closing an in-scope asset silently loses it for the whole round.
        NEG = ("not ", "n't ", "never ", "wasn't", "isn't", "cannot", "no longer")
        for m in re.finditer(
                r"(host|asset|endpoint|domain|app|site)[^.\"]{0,40}"
                r"\b(dead|unreachable|closed off|wrote off|written off|"
                r"not reachable|no such)\b", text):
            lead_in = text[max(0, m.start() - 32):m.start()].lower()
            claim = m.group(0).lower()
            if any(n in claim for n in NEG) or any(n in lead_in for n in NEG):
                continue  # "the host is NOT dead" is not a closure claim
            browser_evidence = any(k in text for k in
                                   ["playwright", "browser", "chromium", "real browser",
                                    "headless", "rendered"])
            waf_shaped = any(k in text for k in
                             ["202", "403", "challenge", "just a moment", "awswaf",
                              "attention required", "captcha", "cf-", "waf"])
            if not (browser_evidence and waf_shaped):
                fails.append(f"W12 {tag}: claims a host/asset is dead or closed "
                             f"with no browser attempt + WAF-shape citation — "
                             f"re-probe with playwright before writing it off")
                break
        # W11 run-contract citation (Jhaddix pattern, 2026-10-10): a finding
        # claim should show which mandatory boxes were completed.
        if claims_confirmed or verdict_field.startswith("LEAD"):
            if "checklist" not in text and "must-run" not in text and "run contract" not in text:
                notes.append(f"W11? {tag}: finding/lead without run-contract checklist citation")
        # W13 skill-load: the class skill must actually have been loaded. A
        # worker can tick every box and never load one hunt-* skill, because
        # `skill` is only *allowed* — this is the Jhaddix failure the run
        # contract exists to prevent.
        if claims_confirmed or verdict_field.startswith("LEAD"):
            if ("hunt-" not in text and "battery" not in text
                    and "skills_loaded" not in text):
                fails.append(f"W13 {tag}: finding/lead with no hunt-* skill "
                             f"cited or skills_loaded recorded — load the class "
                             f"skill BEFORE payloads (run-contract Step S)")
        # W9 stale cache
        if "reflect" in text and "cache-buster" not in text and "fresh marker" not in text:
            notes.append(f"W9? {tag}: reflection without fresh-marker+cache-buster note")
        # T-gates: test-case artifacts must be executable
        if tag.startswith("testcase"):
            cases = doc.get("testcases", None)
            if not cases:
                fails.append(f"T0 {tag}: no testcases list — nothing for exploit to execute")
            else:
                for tc in cases:
                    tid = tc.get("id", "?")
                    if not tc.get("steps"):
                        fails.append(f"T1 {tag}/{tid}: test case without steps")
                    if not tc.get("oracle"):
                        fails.append(f"T1 {tag}/{tid}: test case without oracle")
                    if not tc.get("endpoint"):
                        fails.append(f"T2 {tag}/{tid}: test case without endpoint")
                # T3: upload-surface hunts must cite the methodology battery
                if "upload" in text and not any(k in text for k in ["U1", "U-battery", "upload-rate-battery"]):
                    notes.append(f"T3? {tag}: upload surface without U-battery coverage — read methodology/upload-rate-battery.md")

    # P10 same-run convergence (bbhp phase-10, lightweight): two surviving
    # claims with a normalized-identical finding key (chain/routes summary)
    # are probably one finding filed twice. NOTE only — the advisor judges.
    def _fkey(d):
        raw = str(d.get("chain", d.get("routes_mapped", d.get("lead", ""))))[:120].lower()
        return re.sub(r"[^a-z0-9]+", "", raw)
    seen_keys = {}
    for fname, doc in docs:
        if "_unreadable" in doc:
            continue
        v = str(doc.get("verdict", "")).upper()
        if not (v.startswith("CONFIRMED") or v.startswith("LEAD")):
            continue
        k = _fkey(doc)
        if len(k) >= 40:
            if k in seen_keys:
                notes.append(f"P10? {fname} converges with {seen_keys[k]} "
                             f"(identical finding key — run phase-10 duplicate check)")
            else:
                seen_keys[k] = fname

    scope = ""
    for cand in ["scope.md", "SCOPE.md", "scope.txt"]:
        sp = os.path.join(ev, cand)
        if os.path.exists(sp):
            scope = open(sp).read()
            break
    if not scope:
        notes.append("W8? no scope file in evidence dir — scope drift uncheckable")

    print(f"checked {len(docs)} artifacts, {len(probes)} probe rows")
    for n in notes:
        print("NOTE " + n)
    if getattr(args, "json", False):
        print(json.dumps({"artifacts": len(docs), "probes": len(probes),
                          "fails": fails, "notes": notes,
                          "result": "FAIL" if fails else "PASS"}))
    if fails:
        print(f"FAIL ({len(fails)}):")
        for f in fails:
            print("  FAIL " + f)
        return 2
    print("PASS: no deterministic gate failures (advisor judgment still required)")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--json", action="store_true",
                    help="also emit a machine-readable summary (heartbeat path)")
    a = ap.parse_args()
    sys.exit(check(a))
