#!/usr/bin/env python3
"""
context-budget-check.sh — guard against the infinite-compaction-loop failure.

WHY THIS EXISTS
---------------
opencode injects, on EVERY turn, an irreducible prompt prefix made of:
  * the skills catalog        (all SKILL.md name+description frontmatter)
  * the `instructions` files  (AGENTS.md, MEMORY.md, ...)
  * agent definitions         (agents/*.md)
  * builtin tool schemas + enabled MCP tool definitions

If that prefix exceeds the active model's context limit, opencode compacts,
but compaction only rewrites the *history* — the prefix is re-injected every
turn, so the session stays over-limit and compaction re-fires forever. The
symptom is an agent that never starts or completes a task, with nothing but
`agent=compaction` streams in the log.

This script estimates the prefix and compares it against the model's real
`limit.context` from the models.dev cache.

USAGE
    ./context-budget-check.sh                    # check current default model
    ./context-budget-check.sh opencode/deepseek-v4.1-flash-free
    ./context-budget-check.sh --worst             # check every free model

Exit codes: 0 = OK, 1 = over budget (would compaction-loop), 2 = bad usage.
"""

import glob
import json
import os
import re
import sys
from pathlib import Path

CFG = Path(os.environ.get("OPENCODE_CONFIG_DIR", "~/.config/opencode")).expanduser()
CACHE = Path("~/.cache/opencode/models.json").expanduser()

# Empirical tokens-per-char for this prompt mix (English prose + code + URLs +
# XML catalog markup). Calibrated against a real opencode session where the
# measured `tokens.cache.read` prefix was 369,536 tokens.
TOKENS_PER_CHAR = 0.279

# Fixed non-text overhead: builtin tool JSON schemas, MCP tool definitions,
# runtime system preamble, per-skill catalog XML tags (handled separately).
TOOLCHAIN_OVERHEAD_TOKENS = 20_000

# Fail at this fraction of the context window. Leaves room for a real turn.
WARN_FRACTION = 0.55
FAIL_FRACTION = 0.70


def skill_catalog_chars() -> tuple[int, int]:
    """Sum of name+description frontmatter across every registered skill."""
    root = CFG / "skills"
    if not root.is_dir():
        return 0, 0
    count = 0
    chars = 0
    for entry in sorted(root.iterdir()):
        f = entry / "SKILL.md"
        if not (entry.is_dir() and f.is_file()):
            continue
        try:
            raw = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        m = re.match(r"^---\n(.*?)\n---", raw, re.S)
        if not m:
            continue
        fm = m.group(1)
        name = re.search(r"^name:[ \t]*(.+)$", fm, re.M)
        desc = re.search(r"^description:[ \t]*(.*?)(?=\n[a-zA-Z_-]+:[ \t]|\Z)", fm, re.S | re.M)
        chars += len(name.group(1)) if name else 0
        chars += len(desc.group(1).strip()) if desc else 0
        count += 1
    return count, chars


def instructions_chars() -> tuple[int, list[str]]:
    """Chars of every file opencode injects via the `instructions` option."""
    cfg_file = CFG / "opencode.json"
    paths: list[str] = []
    try:
        paths = json.loads(cfg_file.read_text()).get("instructions", []) or []
    except Exception:
        paths = ["~/.config/opencode/AGENTS.md", "~/.config/opencode/MEMORY.md"]

    total = 0
    used: list[str] = []
    for p in paths:
        for cand_str in sorted(glob.glob(os.path.expanduser(p), recursive=True)):
            cand = Path(cand_str)
            if not cand.is_file():
                continue
            total += len(cand.read_text(encoding="utf-8", errors="replace"))
            used.append(f"{cand} ({cand.stat().st_size // 1024}K)")
    return total, used


def agents_chars() -> tuple[int, int]:
    """Prompt cost of agent definitions.

    opencode always injects every agent's frontmatter `description` (the
    subagent list), but only loads an agent's *body* when that agent runs --
    except the default/primary agent, whose body IS the system prompt.
    Counting every body would badly over-estimate the baseline.
    """
    root = CFG / "agents"
    if not root.is_dir():
        return 0, 0
    default_agent = "autonomous"
    try:
        default_agent = json.loads((CFG / "opencode.json").read_text()).get(
            "default_agent", default_agent
        )
    except Exception:
        pass

    chars = 0
    count = 0
    for f in sorted(root.glob("*.md")):
        try:
            raw = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        m = re.match(r"^---\n(.*?)\n---", raw, re.S)
        if m:
            d = re.search(
                r"^description:[ \t]*(.*?)(?=\n[a-zA-Z_-]+:[ \t]|\Z)",
                m.group(1), re.S | re.M,
            )
            chars += len(d.group(1).strip()) if d else 0
        if f.stem == default_agent:
            chars += len(raw)
        count += 1
    return count, chars


def model_limits(model_id: str) -> tuple[int, str] | None:
    """(context_limit, human_label) for 'provider/model', or None."""
    if not CACHE.is_file():
        return None
    data = json.loads(CACHE.read_text())
    provider, _, mname = model_id.partition("/")
    entry = (data.get(provider) or {}).get("models", {}).get(mname)
    if not entry:
        return None
    return int(entry.get("limit", {}).get("context", 0)), model_id


# Below this, a "model" is an embedding / image-gen / TTS endpoint, not a chat
# model, and its tiny limit.context is meaningless for prompt budgeting.
MIN_CHAT_CONTEXT = 32_000


def free_models() -> list[str]:
    """Free *chat* models only — embeddings/image/TTS endpoints are excluded."""
    if not CACHE.is_file():
        return []
    data = json.loads(CACHE.read_text())
    out = []
    for prov, pdata in data.items():
        for mid, m in (pdata.get("models") or {}).items():
            cost = m.get("cost") or {}
            if not (cost and all((cost.get(k) or 0) == 0 for k in ("input", "output"))):
                continue
            if int((m.get("limit") or {}).get("context") or 0) < MIN_CHAT_CONTEXT:
                continue
            mods = m.get("modalities") or {}
            if (mods.get("output") or ["text"]) == ["text"]:
                out.append(f"{prov}/{mid}")
    return sorted(out)


def fmt(n: int) -> str:
    return f"{n:,}"


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        return 2

    n_skills, skill_chars = skill_catalog_chars()
    instr_chars, instr_files = instructions_chars()
    n_agents, agent_chars = agents_chars()

    # Per-skill catalog XML tags: <skill><id>..</id><name>..</name><description>..</description></skill>
    catalog_markup = n_skills * 60

    est_tokens = int(
        (skill_chars + catalog_markup + instr_chars + agent_chars) * TOKENS_PER_CHAR
    ) + TOOLCHAIN_OVERHEAD_TOKENS

    print("=" * 62)
    print("CONTEXT BUDGET CHECK")
    print("=" * 62)
    print(f"  skills registered      : {n_skills}")
    print(f"  skill catalog          : {fmt(skill_chars + catalog_markup)} chars")
    print(f"  instructions files     : {fmt(instr_chars)} chars")
    for f in instr_files:
        print(f"      - {f}")
    print(f"  agent definitions       : {fmt(agent_chars)} chars ({n_agents} agents)")
    print(f"  tool/MCP overhead      : {fmt(TOOLCHAIN_OVERHEAD_TOKENS)} tokens (fixed est.)")
    print(f"  {'-' * 58}")
    print(f"  ESTIMATED BASELINE     : {fmt(est_tokens)} tokens")
    print()

    if args and args[0] == "--worst":
        targets = free_models()
        if not targets:
            print("No model cache found.")
            return 2
        rows = []
        for mid in targets:
            got = model_limits(mid)
            if got and got[0]:
                rows.append((got[0], mid))
        rows.sort()
        for limit, mid in rows[:6]:
            frac = est_tokens / limit
            flag = "FAIL" if frac >= FAIL_FRACTION else ("WARN" if frac >= WARN_FRACTION else "ok  ")
            print(f"  {flag} {mid:<42} limit={fmt(limit):>10}  used={frac:6.1%}")
        worst = rows[0]
        frac = est_tokens / worst[0]
        print()
        print(f"Smallest free window: {worst[1]} @ {fmt(worst[0])} -> baseline {frac:.1%}")
        return 1 if frac >= FAIL_FRACTION else 0

    model_id = args[0] if args else "opencode/deepseek-v4.1-flash-free"
    got = model_limits(model_id)
    if not got or not got[0]:
        print(f"Could not resolve a context limit for '{model_id}'.")
        print("Pass an explicit 'provider/model', or --worst.")
        return 2

    limit = got[0]
    frac = est_tokens / limit
    print(f"  model                  : {model_id}")
    print(f"  context limit          : {fmt(limit)}")
    print(f"  baseline / limit       : {frac:.1%}")
    print(f"  headroom for work      : {fmt(limit - est_tokens)}")
    print()

    if frac >= FAIL_FRACTION:
        print("RESULT: FAIL — baseline is too large. Compaction will NOT recover")
        print("        from this (the prefix is re-injected every turn), and the")
        print("        session will compact in an infinite loop.")
        print()
        print("FIX (highest impact first):")
        print("  1. Trim skill descriptions (biggest lever):")
        print("       for f in ~/.config/opencode/skills/*/SKILL.md; do :; done")
        print("     Keep every `description:` under ~180 chars.")
        print("  2. Shrink MEMORY.md below 15 KB. Full history belongs in")
        print("     ~/.config/opencode/memory-archive/ and is grepped on demand.")
        print("  3. Move rarely-used skills out of ~/.config/opencode/skills/ so")
        print("     they are not registered at all.")
        print("  4. Switch to a model with a larger window (see --worst).")
        return 1

    if frac >= WARN_FRACTION:
        print("RESULT: WARN — tight. Trim skill descriptions before it becomes fatal.")
        return 0

    print("RESULT: OK — ample headroom for real work.")
    return 0


if __name__ == "__main__":
    sys.exit(main())