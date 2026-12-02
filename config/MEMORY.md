# Memory

> Portable template installed by `opencode-hackbot`. Keep this file small
> (hard cap ~15 KB) because OpenCode injects it into every turn. Add your own
> engagement notes in a project-level `MEMORY.md`, **not** here, and never commit
> findings, target data, tokens, or credentials to the setup repository.
>
> Full local history belongs in `~/.config/opencode/memory-archive/` (not in git).

## User

- Kali Linux user; works in `~`; prefers a fully autonomous agent (no clarifying questions).
- Primary workflow: authorized bug bounty / pentest / red team (HackerOne, Intigriti, public programs).

## Preferences

- Decide, act, summarize; list assumptions instead of asking. The `question` tool is disabled.
- Verify with real runs (tests/build/lint/curl) before claiming done.
- PoC screenshots: uncropped full frames at native window size; never crop to the address bar or window edges.
- No `nemotron-*` models.
- Do not gate a config change on a live-model benchmark; make the reasoned change first, benchmark detached.
- Keep skill descriptions short: the skill catalog is injected in full and is a permanent context cost.

## Toolchain

- OpenCode config: `~/.config/opencode/` (`opencode.json`, `opencode.jsonc`, `AGENTS.md`, `agents/`, `commands/`, `skills/`).
- Session DB: `~/.local/share/opencode/opencode.db` (sqlite). Model catalog cache: `~/.cache/opencode/models.json`.
- Context-budget guard: `python3 ~/.config/opencode/scripts/context-budget-check.sh` (it is Python despite the `.sh` name).
- Bounty harness: `~/bounty-harness/` (`hunt.sh`, `route.py`, `advisor-check.py`).

## Lessons — context and compaction

- A per-turn prefix larger than the context window causes an infinite compaction loop: the prefix is re-injected every turn, so compaction cannot shrink it.
- Measure the baseline from the DB: `tokens.cache.read` on an assistant message is the immutable per-turn prompt size; near `limit.context` means compaction loops.
- Skill catalogs are injected in full. N skills x description length = permanent baseline. Cap descriptions and archive unused skills.
- `MEMORY.md` must stay small; archive old entries instead of growing it forever.

## Lessons — harness and tooling

- A harness step must actually fire, not merely be permitted. Audit that each step records artifacts and calls `record_slot`.
- A wrapper that only prints a command is a no-op and looks identical to a dry run; verify a worker really launches.
- Permission granted is not capability used: a `skill: allow` entry is worthless if no contract ever names a `hunt-*` skill.
- A background job can still hold the tool output pipe; use `setsid nohup ... > log 2>&1 < /dev/null &` and check it with `pgrep` in a separate call.
- `pkill -f "<pattern>"` can match the invoking shell; use `pkill -f "[s]tub.py"`.

## Lessons — recon and finding discipline

- Never do a shallow pass on a security task; follow `agents/bugbounty.md` §8 coverage gates.
- A prober that follows redirects can manufacture "identical responses": print the final URL and check scope.
- Wildcard DNS is the inverse of a dangling CNAME: a DNS-only sweep can report dozens of fake live hosts on one round-robin IP.
- An identical 404 for every object id is fail-closed, not BOLA.
- A nuclei CVE match is not a finding until the patch delta or a version-dependent discriminator is verified.
- Status-code-only differences are not bypasses; diff bodies and repeat timing claims with interleaved trials.
- Keep raw request/response bytes and hashes as evidence; do not store cookies/PII in reports or memory.

## Projects

- Add engagement rows locally (target, path, verdict). Do not commit target data or findings to the setup repo.
