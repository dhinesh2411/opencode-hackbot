---
description: Video editing entry point — routes to the claude-video sub-skills or Kinocut (trim/transcode/caption/shorts/export/QC)
---

Video task: $ARGUMENTS

## Routing (load the matching skill, not all of them)

1. Load the `claude-video` skill first — it is the router — then ONLY the sub-skill that matches:
   - trim / cut / split / merge / speed / crop / overlay / stabilize / transition → `claude-video-edit`
   - convert / compress / codec / remux / smaller file → `claude-video-transcode`
   - loudness / LUFS / noise / mix / extract audio / silence → `claude-video-audio`
   - transcribe / subtitle / caption / whisper / SRT / ASS / burn-in → `claude-video-caption`
   - inspect / ffprobe / metadata / quality / VMAF / scene detect → `claude-video-analyze`
   - export for youtube / tiktok / instagram / linkedin / web / gif / podcast → `claude-video-export`
   - download from a URL → `claude-video-download`
   - title card / motion graphics / Remotion → `claude-video-create`
   - longform → clips / reels / shorts → `claude-video-shorts`
   - upscale / interpolate / face restore / remove background (video) → `claude-video-enhance`
   - AI audio (separate stems, denoise, TTS, diarize) → `claude-video-enhance-audio`
   - AI image / AI video generation → `claude-video-image` / `claude-video-generate`
   - social reel polish → `reel-produce`, `reel-srt`, `reel-overlay`, `reel-igcaption`
   - brand promo from stock footage → `claude-video-promo` or `create-ai-promo-video`

2. For structured/guarded edits with receipts, prefer **Kinocut** (`kinocut` skill; MCP tools or the `kino` CLI):
   `kino doctor` → `kino --format json info <file>` → plan/intent → render → `video-quality-check` → human review.

## Rules

- Verify inputs exist; never write over the source (new output file every time).
- Kinocut global flags go **before** the subcommand: `kino --format json trim in.mp4 -s 5 -d 12 -o out.mp4`.
- Report the exact command(s) used and the final output path; state duration/resolution/codec of the result.
- Missing optional deps (jq, `whisper-ctranslate2`, `~/.video-skill` venv) are not blockers: degrade to FFmpeg-only, say which path was used, and give the one-line install fix.
