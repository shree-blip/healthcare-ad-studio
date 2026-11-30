# The dynamic edit (the default look)

This is a **high-retention, scroll-stopping** treatment and it is the **default**, not an option.
Every clip gets it unless there's a reason not to. The goal: earn the first second, hold the
next three, and never look like a slideshow — while staying fully inside ad policy and never
covering a face.

## Two golden rules (break the edit if either fails)
1. **A graphic never covers a human face.** Captions and stickers are placed by `face_place.py`
   (YuNet) clear of the eyes/nose/mouth. See [`placement.md`](placement.md).
2. **Never speed up the voice.** The voiceover always plays at natural pace and tone. Fit the
   *timing to the voice*, never the voice to the timing. You may slow *b-roll video* (below),
   never the speech.

## 1. Motion (locked)
Per cut segment, build: a gentle **push-in zoom** plus a **decaying cut-shake** that settles fast,
on a prescaled frame so concatenation stays clean. In `render.py` this is one `zoompan`:

```
scale=1215:2160,
zoompan=z='1.03+0.05*on/{frames}':d=1:
  x='iw/2-(iw/zoom/2)+13*sin(on*1.9)*exp(-on/6)':
  y='ih/2-(ih/zoom/2)+13*sin(on*2.4)*exp(-on/6)':s=1080x1920
```
The zoom ramps ~3%→8% across the segment; the shake is a damped sine (`exp(-on/6)`) so it hits
on the cut and calms. Then a **punchy grade** on the concatenated body:
`eq=contrast=1.07:saturation=1.18:brightness=0.015:gamma=0.98,unsharp=5:5:0.4`.

## 2. Per-segment tools
- **top-crop** (`topcrop:[i]`) — a top-biased crop that drops a bottom **baked-in subtitle** or a
  **foreground object you must hide** (e.g. a loaded tray) while pushing in on the faces. Use it
  instead of a scrim when the thing to hide is too tall for a gradient.
- **slow-mo** (`speed:{"i":1.4}`) — stretch quiet b-roll to fill a line of VO *without reusing
  footage and without touching the voice*. Factor > 1 = slower.

## 3. Captions — word-pop, synced to the voice
Captions animate **word by word** (the active word scales + turns the accent color, then settles).
The highlight must track **when the voice actually says each word** — never an even timer, or it
drifts and looks amateur. `inject_wt.py` transcribes each voice line with word-level timestamps
(faster-whisper) and writes per-word activation times into the spec; `gen_caption_track.py`
(`WORDPOP=1`, the default) renders the track. One accent keyword per line (`emph`). Even
distribution is only a fallback for captions with no voice.

If the footage already has **baked-in subtitles**, don't add your own in 9:16 (they double up) —
add stickers only; in 4:5 the top-crop usually removes them, else hide a surviving sliver with the
track's optional bottom scrim (`SCRIM_PX=…`).

## 4. Stickers & icons
Small labelled chips with a **spring pop-in** and a settle wiggle, placed face-aware (above/beside
the face, above the caption, or skipped). Icons come from `icon_lib.py` only (calendar, clipboard,
target, sparkle, check, clock, pin). **Never** a syringe/pill/vial. End-card phone glyph is ☎.

## 5. Sound design
`build_audio.py` mixes: the voice/room track (or a soft music bed), the VO lines placed at natural
speed, and a light SFX kit — **whoosh** on hard cuts, **pop** on caption/line onsets, **ding** on
the end-card reveal — then `amix` + a limiter so nothing clips. Options: keep the original on-camera
audio + SFX; a licensed music bed; or a cloned/synthesised VO (authorized voices only, natural speed).

## 6. End card, cover, export
Opaque designed **end card** from the brand file (logo, city, animated CTA button, ☎ phone, address);
let the VO tail play over it. A **thumbnail/cover** that passes the same policy rules, embedded as
`attached_pic`. Export **9:16** (1080×1920) and **4:5** (1080×1350) with the matching caption set.

## 7. Verify
Contact-sheet every export and **actually look at the faces**. Confirm every violation is gone, no
graphic on a face, safe zones respected, and the end-card details correct.
