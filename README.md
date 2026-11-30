# Healthcare Ad Studio

**Turn raw clinic footage into policy-compliant, high-retention paid social ads — video *and* static — for any healthcare / medical-aesthetics brand.**

Built for medspas, weight-loss, hormone, skincare, dental, derm and wellness clinics that run
Meta (Facebook / Instagram) ads and keep getting rejected or under-performing. It does two
things most editors get wrong:

1. **Keeps you inside health-ad policy.** No prescription vials / needles / injections, no drug
   names, no before/after, no body-shaming, no results promises, no disease-prevention claims,
   no readable patient data. It sells the *experience and the booking*, never the drug or the result.
2. **Edits for retention.** A dynamic, scroll-stopping treatment is the **default**, not an add-on —
   push-in zoom + a decaying cut-shake, a punchy grade, word-by-word captions synced to the voice,
   light sound design, and face-aware graphics that **never cover a face**.

It is local and dependency-light: `ffmpeg` + Python (Pillow, OpenCV, faster-whisper). No cloud, no
API keys. One `brand.json` drives every clinic — drop in your palette, logo, phone and address.

> **Not legal advice.** Ad policies change and vary by region and product. This encodes common
> Meta health-ad rules as sane defaults; always have your own compliance/clinical team sign off
> before you spend.

---

## What it makes

| Output | Sizes | Notes |
|---|---|---|
| **Video ad** | 9:16 (Reels/Stories) + 4:5 (Feed) | dynamic edit, synced captions, end card, embedded cover |
| **Static ad** | 4:5 + 9:16 | two layouts (below), auto-fit headlines, logo low |

**Static layout A — headline over image** (4:5): bold outlined headline with one accent-color
keyword, sat in a clear zone or lower-third; the face is the hero and is never covered.

**Static layout B — image + brand band** (9:16): the subject fills the top, a brand-color band
below carries the headline + logo. A clean, native 1080×1920 that needs no extra footage.

---

## Install

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# ffmpeg must be on PATH (brew install ffmpeg / apt install ffmpeg)
```

The face model (`scripts/models/yunet.onnx`, OpenCV Zoo) ships with the repo. OpenCV 4.x is
required (5.x dropped YuNet).

## Configure (once per clinic)

Copy `brand.example.json` to `brand.json` and fill in your clinic name, colors, CTA copy, phone,
address, website, and a path to a clean transparent logo PNG. **Never hardcode a clinic's name,
colors or details into the scripts** — everything reads the brand file.

## Quickstart

```bash
# 1. look + listen: contact sheet + transcript, find policy violations
python3 scripts/transcribe.py input.mov

# 2. write a cut + caption/sticker spec (JSON), place it face-aware
python3 scripts/face_place.py input.mov '[[0,15.2],[29,31]]' spec.json spec.placed.json 1920 1560

# 3. (optional) sync the word-pop captions to the actual voice timing
python3 scripts/inject_wt.py wt_config.json          # faster-whisper word timestamps

# 4. render the animated caption/sticker track, the end card, the audio
WORDPOP=1 python3 scripts/gen_caption_track.py track/ 20.9 spec.placed.json 1920
python3 scripts/gen_endcard.py endcard/ 3.1 1920
python3 scripts/build_audio.py audio_config.json

# 5. render the dynamic video (9:16 and 4:5)
python3 scripts/render.py render_9x16.json
python3 scripts/render.py render_4x5.json

# 6. static ads from clean, caption-free stills (both sizes, both layouts)
python3 scripts/make_static_ads.py examples/statics.example.json
```

See [`docs/`](docs/) for the full recipe: **compliance rules** (+ a **weekly policy refresh**),
**face-safe placement**, the **dynamic edit** standard, the **static ad** system,
**repurposing / new-script ads**, and **research & funnel strategy** (brand scrape + Meta Ad
Library audit before any script). Example configs are in [`examples/`](examples/).

## Repurposing & new-script ads
Have a new idea or script? The toolkit **reuses your existing footage** to make a brand-new ad:
write a compliant script → generate the voiceover in **your own staff voice** (configured once in
`brand.json`, with that person's written consent — never anyone else's) → gather any missing **real**
footage (facility inside/out, product b-roll, staff talking-head) → assemble one video on the new
script. **No AI-generated footage** — everything is real; the one narrow exception is a short,
artifact-free lip-sync clip of the real speaker when the story truly needs it. See
[`docs/repurposing.md`](docs/repurposing.md).

## Pipeline

```
probe → see it (contact sheet) + hear it (transcript) → cut policy violations →
face-aware captions & stickers → voice-synced word-pop → sound design + music/VO →
end card → export 9:16 & 4:5 → thumbnail/cover → verify every face → static ads
```

## The two hard rules (reject the cut if either fails)

- **Policy** — [`docs/compliance.md`](docs/compliance.md). Sell process, people, and place.
- **Placement** — [`docs/placement.md`](docs/placement.md). **Graphics never cover a human face.**
  Enforced in code (`face_place.py`, YuNet), non-negotiable.

## License

Code: [MIT](LICENSE). The bundled `yunet.onnx` is from the OpenCV Zoo under its own license;
`faster-whisper`, `Pillow` and `opencv-python-headless` are under their respective licenses.
The example logo and brand file are placeholders — bring your own brand assets.
