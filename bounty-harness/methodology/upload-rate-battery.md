# File-upload + rate-limit test battery (MANDATORY for every upload surface)
Distilled 2026-10-05 from: KathanP19/HowToHunt (File_Upload/file_upload.md + Rate_limit/),
swisskyrepo/PayloadsAllTheThings (Upload Insecure Files), carlospolop/hacktricks
(file-upload). Raw sources: this dir. The testcase agent MUST emit one case per
applicable row; the exploit worker MUST execute them. A hunt with an upload form
and no rows for U1–U8 is an incomplete hunt.

## U-battery (file upload)
- U1 served-file access control: upload benign file → get served URL/ID → GET it
  with NO session (fresh client, no cookies) AND as a DIFFERENT user. 200 with
  bytes = unauth/cross-user read. If no URL/ID is ever returned (vision-only,
  bytes never served) → record "no servable object" and close.
- U2 extension allowlist: svg, html, php, aspx, exe, EICAR.txt (AV canary).
- U3 content spoof: EICAR bytes + valid magic with WRONG extension each way
  (eicar-as-.png, php-in-GIF `GIF89a<?php`), double extension (`x.png.php`),
  null byte (`x.php%00.png`), case (`x.PhP`), trailing dot/space.
- U4 stored-XSS shapes: inert `<svg>`, `<img>`-less event tag, `javascript:` URI
  field — persisted + rendered raw on re-GET (never store live JS on shared surfaces).
- U5 size limits: one LARGE-but-reasonable file (single request, ~2–5MB valid
  image) → accepted without cap = missing max-size (DoS/$$ risk); tiny/empty file
  → accepted = no lower bound. NEVER pixel-flood/zip-bomb shared targets.
- U6 rate limit on upload: N rapid benign uploads inside the program's stated
  window (default: 5 in 60s, never near-hammer) → all-200 = no throttle. Then
  header-bypass differentials (X-Forwarded-For rotation) ONLY where policy allows.
- U7 metadata/XXE: SVG/XML with inert external entity (Burp-collaborator style
  canary, inert only) → OOB hit = XXE; EXIF field with quote/inert tag → SQLi/XSS.
- U8 filename injection: `sleep(10).jpg`-style names, `../../../` traversal,
  `%00`/newline/CRLF in filename → error/FS differential, body-diffed.

## R-battery (rate limiting — check program policy FIRST, many programs exclude it)
- R1 login/OTP/2FA/reset/signup/invite/comment endpoints: fixed-window burst
  (mirror the feature's real use, e.g. 5 OTP submits), uniform-vs-differential
  verdicts; bypass shapes (null bytes, path tricks, XFF rotation) only if allowed.
- R2 document EVERY untested rate surface as blocked-with-reason (never silent).

## Sourcing more methodologies (same shelf)
- OWASP WSTG (file-upload + authn chapters), OWASP API Top 10 2023, OWASP LLM Top 10
- PortSwigger Web Security Academy (file-upload labs), HackerOne Hacktivity (filter: weakness + asset),
  Intigriti/Bugcrowd disclosed writeups, PentesterLab, PwnFunction (XSS), HIP (hacker101),
  Assetnote/Yeeb0y writeups, ProjectDiscovery nuclei-templates (file-upload/tag CVEs).

## Validated on J9 chatbot (2026-10-06, 7 probes, UA Pentest)
U1 CLOSED (no file URL/ID ever returned — vision-only); U2/U3 CLOSED (allowlist +
content; EICAR/SVG/polyglot dead); U4 candidate stands (raw history echo, browser
proof pending); U5 CAPPED (5.7MB → edge 403); U6 none-observed (5 rapid all-200 —
NOT proof of absence, 60/min guardrail advertised); U7/U8 dead. Evidence:
`/tmp/opencode/chatbot/raw/r8-*.dat`.
