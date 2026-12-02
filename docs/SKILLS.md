# Skills

The default install ships **199 curated bug-bounty skills** in `skills/`, plus
**33 optional video/Remotion skills** in `extras/skills-video/` (only with
`--with-video`).

Every skill is a directory containing a `SKILL.md` with YAML frontmatter
(`name`, `description`). OpenCode lists all of them in the `skill` tool catalog.

---

## Why a curated pack instead of all 1,300+?

OpenCode injects the **full skill catalog** (name + description) into every
prompt. With 1,372 skills that is roughly **240k tokens of permanent baseline**
on a 200k-context model, which triggers an infinite compaction loop before any
task can start (see `config/MEMORY.md`, "context/compaction engineering").

The curated pack keeps the hunting capability with a fraction of the cost:
199 skills ≈ 32k tokens of catalog. `scripts/context-budget-check.sh` measures
the real baseline from the session DB.

If you still want everything:

```bash
./scripts/restore-full-skills.sh      # interactive
./install.sh --full-skills            # during install
```

That runs `npx skills add` for the six upstream collections listed at the
bottom of this file.

---

## Composition

### 1. `hunt-*` — vulnerability-class playbooks (72)

One skill per class, each with concrete payloads, bypass ladders, validation
gates and report criteria.

| Group | Skills |
|---|---|
| Access / auth | `hunt-idor`, `hunt-broken-function-level-auth`, `hunt-auth-bypass`, `hunt-ato`, `hunt-session`, `hunt-mfa-bypass`, `hunt-brute-force`, `hunt-forgot-password`, `hunt-jwt-crypto`, `hunt-oauth`, `hunt-saml`, `hunt-ldap` |
| Injection | `hunt-sqli`, `hunt-nosqli`, `hunt-xss`, `hunt-html-injection`, `hunt-ssti`, `hunt-xxe`, `hunt-deserialization`, `hunt-prototype-pollution`, `hunt-file-upload`, `hunt-lfi`, `hunt-rce` |
| Request layer | `hunt-ssrf`, `hunt-http-smuggling`, `hunt-host-header`, `hunt-cache-poison`, `hunt-cors`, `hunt-csrf`, `hunt-clickjacking`, `hunt-open-redirect`, `hunt-websocket`, `hunt-tls-network` |
| API / schema | `hunt-graphql`, `hunt-grpc`, `hunt-api-misconfig`, `hunt-mass-assignment`, `hunt-schema-enumeration`, `hunt-shadow-api`, `hunt-spa-api`, `hunt-write-gap` |
| Logic / race / errors | `hunt-business-logic`, `hunt-race-condition`, `hunt-captcha-bypass`, `hunt-exceptional-conditions` |
| Cloud / infra | `hunt-cloud-misconfig`, `hunt-k8s`, `hunt-firebase`, `hunt-supabase`, `hunt-cicd`, `hunt-subdomain`, `hunt-metrics-exposure`, `hunt-information-disclosure`, `hunt-source-leak` |
| AI / LLM | `hunt-llm-ai`, `hunt-rag-vector`, `hunt-mcp-security` |
| Platforms | `hunt-wordpress`, `hunt-nextjs`, `hunt-nodejs`, `hunt-django`, `hunt-fastapi`, `hunt-laravel`, `hunt-nestjs`, `hunt-springboot`, `hunt-aspnet`, `hunt-sharepoint`, `hunt-ntlm-info`, `hunt-fintech-graphql` |
| DOM | `hunt-dom` |

Supporting skills used by the dispatcher: `hunt-dispatch` (loads the right
attack set from a fingerprint), `hunt-misc` (uncategorised classes).

### 2. Deep dives and Chinese-locale mirrors

Parallel coverage of the same classes with alternate payload tables and lab
walkthroughs — useful when the primary skill's payload is filtered. Examples:
`sql-injection-complete-deep-dive`, `cross-site-scripting-xss-complete-deep-dive`,
`ssrf-complete-deep-dive`, `oauth-authentication-deep-dive`,
`web-cache-poisoning-complete-deep-dive`, `business-logic-vulnerabilities-complete-deep-dive`,
`essential-skills-deep-dive`, `websecurityacademy-solutions`.

### 3. Recon and OSINT

`web2-recon`, `recon-playbook`, `recon-sector`, `recon-sector-expansion`,
`offensive-osint`, `osint-methodology`, `subdomain-enumeration`,
`subdomain-takeover-hunt`, `staging-subdomain-hunt`, `vhost-enumeration`,
`origin-ip-discovery`, `port-mass-scan`, `port-service-discovery`,
`cms-detection`, `visual-recon`, `asn-infrastructure-mapping`,
`web-enumeration`, `source-leak-hunt`, `error-log-mining`,
`github-secret-hunting`, `gitlab-public-recon`, `js-secrets-extraction`,
`hardcoded-credential-hunt`.

### 4. Workflow, evidence and reporting

| Skill | Purpose |
|---|---|
| `bb-methodology` | session-start methodology and target switching |
| `bbhp-phase-gates` | P00 recon → P10 duplicate-convergence gates |
| `bb-local-toolkit` | full local workflow: recon → hunt → report |
| `bug-bounty` | master orchestrator |
| `bug-bounty-workflow-funnel` | funnel from surface to validated finding |
| `triage-validation` | 7-question gate before writing any report |
| `evidence-hygiene` | cookie redaction, screenshot/PoC discipline |
| `report-writing` | H1 / Bugcrowd / Intigriti / Immunefi templates |
| `bug-bounty-report-writer` | CVSS 4.0 scoring + portal formatting |
| `bugcrowd-reporting` | VRT category mapping |
| `cross-attack-chains` | combine verified findings into one impact path |
| `mid-engagement-ir-detection` | detect SOC/attacker state changes mid-test |
| `redteam-mindset`, `redteam-report-template` | operator discipline and deliverable format |
| `hunt-dispatch` | picks platform attack skills from a fingerprint |

### 5. Local/private skills

| Skill | Notes |
|---|---|
| `h1-brain` | queries a **local** HackerOne disclosed-report DB (`~/h1-brain`). Installs without the DB; retrieval returns nothing until you build it. |
| `pentest` | authorized web-pentest workflow via Burp MCP history/repeater. |

### 6. Payload and wordlist libraries

`security-payloads`, `security-fuzzing`, `security-patterns`,
`security-passwords`, `security-usernames`, `security-webshells`,
`security-arsenal`.

Use only against in-scope systems. `security-webshells` is for detection and
analysis, not deployment.

### 7. Single-technique quick hits

`jwt-attack`, `saml-sso-attack`, `xmlrpc-exploitation`, `firebase-supabase-attack`,
`flask-werkzeug-attack`, `phpinfo-to-rce` (in the upstream collection),
`cache-attack`, `deep-invade`, `iot-camera-recon`, `enterprise-vpn-attack`,
`vmware-vcenter-attack`, `m365-entra-attack`, `okta-attack`,
`wordpress-plugin-hunt`, `wp-plugin-cve-hunt`, `wp-plugin-automation`,
`wp-plugin-rest-auth-bypass`, `wp-mass-recon`, `wordpress-cors-xmlrpc-rce-chain`,
`wordpress-full-compromise`, `scada-hikvision-isapi`, `zimbra-attack`,
`exchange-owa-attack`.

### 8. Optional video pack (`extras/`, 33 skills)

Not installed by default. Enable with `./install.sh --with-video` (also copies
3 video agents and the `/video` command). Includes `claude-video-*`,
`kinocut*`, `reel-*`, `remotion-studio`, `video-use`, `short-form-video`,
`caption-animation`, `lower-thirds`, `countdown-video`, `meme`-adjacent
templates. Irrelevant to bug bounty, and each one costs catalog context.

---

## Adding your own skills

```bash
mkdir -p ~/.config/opencode/skills/my-skill
$EDITOR ~/.config/opencode/skills/my-skill/SKILL.md
```

Minimum frontmatter:

```yaml
---
name: my-skill
description: One line that tells the agent exactly when to load this.
---
```

Keep the description short and specific — it is injected into every prompt.
Never commit target-specific skills, credentials, or engagement data.

---

## Removing skills

The catalog is a permanent context cost. Remove what you do not use:

```bash
rm -rf ~/.config/opencode/skills/<name>
python3 ~/.config/opencode/scripts/context-budget-check.sh
```

`install.sh` never deletes skills you added manually; re-running it only adds
the curated ones.

---

## Upstream sources (full restore)

The curated pack is a subset of these public collections. `restore-full-skills.sh`
re-installs them all with `npx skills add`:

| Repository | Skills |
|---|---|
| `mukul975/anthropic-cybersecurity-skills` | 818 |
| `akashrpatil/awesome-offensive-security-skills` | 190 |
| `aradotso/security-skills` | 172 |
| `uphiago/recon-skills` | 145 |
| `Eyadkelleh/awesome-skills-security` | 7 |
| `timsonner/autonomous-pentest-agent` | 1 |

`scripts/restore-full-skills.sh` runs:

```bash
npx -y skills@latest add <repo>.git --skill '*' --agent opencode -g -y
```

The curated pack was selected from these collections plus the local
`h1-brain` and `pentest` skills. 32 of the `*-complete-deep-dive` /
`bbhp-phase-gates` skills were present in `~/.agents/skills` but not in the
lock file; they are copied as regular directories here so the restore is
optional, not required.
