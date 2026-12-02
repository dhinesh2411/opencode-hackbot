# NOTICE

This repository packages an OpenCode workspace for **authorized** security
testing. The original work (installer, renderer, doctor, harness, agents,
commands, docs, config templates) is MIT licensed — see `LICENSE`.

**Scope of the MIT license.** `LICENSE` covers the original work only. It does
not relicense the bundled skill content under `skills/` and `extras/`.

## Bundled third-party skill content

The skill pack is a curated subset of publicly available community
collections. Each skill keeps its upstream intent, wording, payloads, and any
upstream attribution. This project claims no ownership over that material and
grants no additional rights to it.

Primary upstream collections the pack was selected from:

| Repository | Approx. skills upstream |
|---|---|
| [`mukul975/anthropic-cybersecurity-skills`](https://github.com/mukul975/anthropic-cybersecurity-skills) | 818 |
| [`akashrpatil/awesome-offensive-security-skills`](https://github.com/akashrpatil/awesome-offensive-security-skills) | 190 |
| [`aradotso/security-skills`](https://github.com/aradotso/security-skills) | 172 |
| [`uphiago/recon-skills`](https://github.com/uphiago/recon-skills) | 145 |
| [`Eyadkelleh/awesome-skills-security`](https://github.com/Eyadkelleh/awesome-skills-security) | 7 |
| [`timsonner/autonomous-pentest-agent`](https://github.com/timsonner/autonomous-pentest-agent) | 1 |

Additional skills were adapted from Anthropic's public Claude Skills examples
and from locally authored material. Payload/wordlist references (SecLists-style
password and username lists, webshell samples) originate from their respective
public projects and remain under those projects' licenses.

`docs/SKILLS.md` lists which skills belong to which group and how the full
catalog can be restored from the upstream sources.

## Removing content

If you own material in this repository and want it removed or credited
differently, open an issue with the path and the license you rely on. It will
be removed or re-attributed promptly.
