---
name: video-use
description: Conversation-driven video editing — transcribe, cut, grade, caption, compose raw footage into final.mp4. Local Remotion animation slots wired in.
---

# video-use (opencode wrapper)

The upstream repo is installed at **`~/Developer/video-use`**.
Read `~/Developer/video-use/SKILL.md` before editing anything: it holds the
12 hard production rules, the subtitle styles, and the editing craft. Read
`~/Developer/video-use/helpers/` — that is where the scripts live.

This wrapper only exists so the skill is registered in opencode and so the
animation step points at the **local Remotion studio** instead of scaffolding a
new project per slot.

## Environment

| Thing | Path |
|---|---|
| Repo | `~/Developer/video-use` |
| Python (venv, has librosa/matplotlib/pillow) | `~/Developer/video-use/.venv/bin/python` |
| Remotion studio | `~/video-studio/remotion` |
| Slot wrapper | `remotion-slot` (on PATH) |
| Transcript → WordPop props | `wordpop-props` (on PATH) |
| Readiness check | `vu-doctor` |

`ffmpeg` 8.1 and `chromium` 148 are already installed. The ElevenLabs key lives in
`~/Developer/video-use/.env`; if it is empty, transcription cannot run —
say so and stop instead of inventing a transcript.

## Pipeline (run from the footage folder)

```bash
VID=/path/to/footage                 # the user's folder
mkdir -p "$VID/edit"
PY=~/Developer/video-use/.venv/bin/python

# 1. Transcribe every source (cached; one Scribe call per file)
"$PY" ~/Developer/video-use/helpers/transcribe_batch.py "$VID"

# 2. Pack to a single reading view (~12 KB) — this is what you reason over
"$PY" ~/Developer/video-use/helpers/pack_transcripts.py "$VID/edit"

# 3. Inspect a moment visually (filmstrip + waveform + word labels)
"$PY" ~/Developer/video-use/helpers/timeline_view.py \
      "$VID/source.mp4" --start 12.4 --end 16.9 --out "$VID/edit/view.png"

# 4. Write "$VID/edit/edl.json"  (schema: SKILL.md §EDL format)

# 5. Render  (preview first, final last)
"$PY" ~/Developer/video-use/helpers/render.py "$VID/edit/edl.json" \
      -o "$VID/edit/final.mp4" --preview
"$PY" ~/Developer/video-use/helpers/render.py "$VID/edit/edl.json" \
      -o "$VID/edit/final.mp4"
```

Outputs always land in `<videos_dir>/edit/`. Never write into the repo.

## Animation slots — use the local Remotion studio

**Do not run `npx create-video@latest`.** One shared project serves every slot, and
the composition duration/size come from the props file:

```bash
SLOT="$VID/edit/animations/slot_1"; mkdir -p "$SLOT"

# a) transcript-driven caption/karaoke overlay, frame-exact to Scribe words
wordpop-props --transcript "$VID/edit/transcripts/source.json" \
    --start 12.40 --end 16.10 --strip-punct --out "$SLOT/props.json"

# b) render with alpha — ProRes 4444 (default; best for compositing)
remotion-slot WordPop "$SLOT/render.mov" --props "$SLOT/props.json" --alpha

#    or VP9/WebM when the consumer wants a smaller alpha file
remotion-slot WordPop "$SLOT/render.webm" --props "$SLOT/props.json" --alpha --webm
```

Other compositions: `TitleCard`, `TitleCardVertical`, `EndCard`,
`EndCardVertical`, `Counter`, `LowerThird`. `remotion-slot list` prints them with
their default duration/size.

`durationInFrames` / `durationSeconds` / `fps` / `width` / `height` in the props
JSON override the composition defaults, so an overlay can be exactly 2.4 s long.

Then reference the render from the EDL:

```json
"overlays": [
  {"file": "edit/animations/slot_1/render.mov", "start_in_output": 12.4, "duration": 3.7}
]
```

`render.py` PTS-shifts the overlay so its frame 0 lands at `start_in_output`
(Hard Rule 4) and applies subtitles LAST (Hard Rule 1) — do not reorder that.

## Rules that actually bite

- Subtitles last, always. An overlay after subtitles hides them silently.
- Per-segment extract → `-c copy` concat → composite. Never a single-pass filtergraph
  once overlays exist.
- Use `.venv/bin/python`, not system python (PEP-668 blocks the deps).
- `timeline_view` is called at decision points, not for every second of footage.
- Verify the render with `ffprobe` and a `timeline_view` on the **output** before
  declaring done.

## Sync check

`remotion-slot` prints a JSON ffprobe summary (codec, size, fps, pix_fmt, duration).
An alpha render must show `yuva444p12le` (ProRes) or a VP9 stream with
`ALPHA_MODE=1`. If it shows `yuv420p` for ProRes, the composition painted an
opaque background.
