---
name: remotion-studio
description: Render React/Remotion motion graphics, captions and title cards locally with the pre-installed studio at ~/video-studio/remotion.
---

# Remotion studio (local)

A working Remotion 4.0.543 project is installed at
**`~/video-studio/remotion`** — React 19, TypeScript, Chromium 148 on the
box, no download step. Renders are driven by props JSON, so the same project
serves every clip.

## Quick use

```bash
remotion-slot list                                   # compositions + defaults
remotion-slot TitleCard out.mp4 --props data/title.json
remotion-slot TitleCardVertical out.mp4 --props my.json
remotion-slot Counter out.mp4 --props counter.json --quality 20

# alpha overlays for compositing on footage
remotion-slot LowerThird out.mov --alpha              # ProRes 4444
remotion-slot LowerThird out.webm --alpha --webm      # VP9 + alpha

# a single frame (thumbnails, scouting)
remotion-slot TitleCard out.png --still 42 --props my.json
```

Every render ends with a JSON ffprobe summary (codec/size/fps/pix_fmt/duration).
Read it — do not assume the render succeeded.

## Compositions

| id | size | default | props |
|---|---|---|---|
| `TitleCard` | 1920x1080 | 5 s | `title, subtitle, kicker, accent` |
| `TitleCardVertical` | 1080x1920 | 5 s | same |
| `EndCard` | 1920x1080 | 5 s | `kicker, title, lines[], accent` |
| `EndCardVertical` | 1080x1920 | 5 s | same |
| `Counter` | 1920x1080 | 5 s | `label, from, to, prefix, suffix, decimals` |
| `LowerThird` | 1920x1080 | 3.67 s | `name, role, align, background` |
| `WordPop` | 1080x1920 | 5 s | `words[{text,start,end}], maxWords, fontSize, backdrop, typewriter, position` |

All compositions also accept `durationInFrames` (or `durationSeconds`), `fps`,
`width`, `height` — they are applied through `calculateMetadata`, so a props file
can size the clip without touching code.

## Conventions baked in

- Brand tokens live in `src/theme.ts` (ink `#0B0B0F`, gold `#E8B54B`, Montserrat).
  Change them there, not per composition.
- Text over footage needs a scrim. `Scrim` (dark rounded panel + gold hairline) and
  `WordPop backdrops: 'band' | 'pill'` exist for exactly that.
- `remotion.config.ts` sets `swangle`, `/usr/bin/chromium`, PNG frames (JPEG frames
  yield `yuvj420p` and shift contrast when concatenated with camera footage).

## Authoring

```bash
cd ~/video-studio/remotion
npx remotion studio            # live preview at localhost:3000
npx tsc --noEmit               # typecheck before rendering
```

Add a composition: create `src/compositions/X.tsx`, register it in `src/Root.tsx`
with `calculateMetadata={meta<...>({...})}`. Keep prop timings in **seconds**;
Remotion converts with `useVideoConfig().fps`.

## Integration with video-use

When a video-use animation slot needs a Remotion clip, do not scaffold a project:
build the props JSON in the slot dir and call `remotion-slot` (see the `video-use`
skill). The `WordPop` + `wordpop-props` pair turns Scribe word timestamps into a
frame-exact karaoke overlay.
