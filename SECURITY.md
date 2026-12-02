# Security policy

## Scope

This policy covers **this repository** — the installer, scripts, harness, agents,
commands and configuration templates. It does not cover any target you test with
the tooling; report those to the affected vendor or bug-bounty program.

## Reporting a vulnerability in this repo

Open a private report through GitHub's
[Security → Report a vulnerability](https://github.com/dhinesh2411/opencode-hackbot/security/advisories/new)
flow. Please include:

- affected path or script and the commit/tag
- reproduction steps (command, input, observed vs expected)
- impact — e.g. command injection in `install.sh`, path traversal in
  `render_config.py`, or a committed secret

Do not open a public issue for an exploitable bug until a fix is released.
Expect an acknowledgement within a few days.

## What is in scope

- `install.sh` and `scripts/*` — argument handling, path construction, temp
  files, backup/restore logic, privilege assumptions
- `bounty-harness/*` — argument injection through target/scope strings, evidence
  path handling, state-file poisoning
- `config/*` — permission bypasses in the shipped OpenCode permission map
- committed credentials or personal data that should not be public

## Out of scope

- The offensive payloads in `skills/` — they are documentation for authorized
  testing, not a vulnerability in this project.
- Findings in third-party MCP servers, OpenCode itself, or bundled upstream
  skills. Report those upstream.
- "The tool can be used maliciously." It is a security testing workspace; use
  against systems you have written permission to test.

## Handling secrets

The repo runs gitleaks in CI. If you spot what looks like a real credential,
report it privately rather than in a public issue so it can be rotated and
purged from history.
