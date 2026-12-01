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

The commands above are unchanged. New checks are optional and do not stop `scripts/render.py`.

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

## Optional checks, a shared link, and deploy

These sit beside the pipeline. They do not replace it.

**Policy check (warns, does not render):**

```bash
python3 scripts/compliance_gate.py examples/creative.example.json
```

A failed line prints `FAIL` and still exits 0, so it cannot knock over a render. Add `--strict` only if you want a non-zero exit. The rules the team can edit are in `compliance/rules.json`. Clinic profiles for Irving and Naperville are in `compliance/entities.json`. The reading of Meta, LegitScript, FTC, FDA, and Google, with dates and what was not verified, is in [`docs/compliance-research.md`](docs/compliance-research.md).

**Same sample the old commands already use.** From a checkout with ffmpeg, Pillow, OpenCV, and the usual fonts:

```bash
python3 scripts/run_legacy_sample.py --out /tmp/legacy-sample
```

That calls `face_place.py`, `gen_caption_track.py`, `gen_endcard.py`, `build_audio.py`, `gen_thumbnail.py`, `render.py`, and `make_static_ads.py` on a one-second generated clip. `transcribe.py` runs only when `faster-whisper` is installed.

**Optional agency export** (separate command, separate file). `python3 scripts/sample_pipeline.py` builds a short synthetic file and a QA report. It is not what `scripts/render.py` does.

## Clinic footage folders

Each clinic’s videos stay on that computer, in a folder on the Desktop. The tool does not sign in to Google Drive. Download the Drive folder as a zip, then let the tool unpack it locally. `scripts/render.py` does not read these folders.

```bash
python3 scripts/footage_library.py setup
```

That creates `Desktop/Healthcare-Ad-Studio/` with one tree per clinic:

```
Desktop/Healthcare-Ad-Studio/
  Irving-Health-and-Wellness/
    raw/  working/  exports/  cleared.json  deny.json
  Naperville-Health-and-Wellness/
    raw/  working/  exports/  cleared.json  deny.json
```

On a Mac that is the Desktop in your home folder. On Windows it is the Desktop for your user (including OneDrive’s Desktop when that is the one that exists). On Linux it is `~/Desktop`, or `XDG_DESKTOP_DIR` when that is set. Set `STUDIO_WORKSPACE` if the folder should live somewhere else.

**What the team does**

1. In Google Drive, download that clinic’s footage folder as a zip. Do not mix two clinics in one zip.
2. Put the zip in that clinic’s `raw` folder. Irving zips go only in `Irving-Health-and-Wellness/raw`. Naperville zips go only in `Naperville-Health-and-Wellness/raw`.
3. Run `python3 scripts/footage_library.py index --clinic naperville` (or `irving`). The tool unpacks videos from the zip into `raw`, skips other files, and skips anything that would write outside `raw`. The zip stays where you put it. Nothing already in `raw` is edited or deleted.
4. The index lists each clip’s name, length, shape, and a topic guessed from the file name. Picks for a script come from that clinic only.
5. Watch each clip for a patient’s face or any identifiable client. Until you add the file name to that clinic’s `cleared.json`, it is not cleared and a final export of those picks will stop and warn you. `scripts/render.py` is not part of that stop.
6. Finished files belong in `exports/`. Scratch files belong in `working/`. Do not tidy by deleting the originals in `raw`.

**Naperville deny list.** New setups write `Botox 101.mov` and `Myth Monday Botox.mov` into Naperville’s `deny.json`. Those files are indexed and then refused. Irving’s deny list starts empty. You can add names in the JSON file.

**Higgsfield.** A file with Higgsfield in the name is treated as raw output, not a finished clip, even if someone marks it cleared.

**Irving.** There is no shared Drive folder for Irving yet. The Irving tree is still created so the team has a place to drop a zip when one exists. Until then, use a file you already have, the same as before.

Drive sign-in is not required for this path. A service-account connection was not added.

**Shared link, on your own computer:**

```bash
export STUDIO_ACCESS_TOKEN='choose-a-team-password'
python3 web/server.py
```

Open `http://127.0.0.1:8787`. The password is only the environment variable. There is no default.

**Deploy on Vercel, when you are ready.** This repo does not deploy itself.

1. Import the GitHub repo as a Vercel project. Framework preset can stay “Other”.
2. In project settings, set `STUDIO_ACCESS_TOKEN` to the team password. Do not commit it.
3. Turn on Vercel Authentication (Deployment Protection) so the link is not public. Password Protection is the extra lock on plans that include it.
4. `vercel.json` sends every visit to `api/index.py`, which serves the same pages as `web/server.py`.

Teammates open the one link, sign in, pick Irving or Naperville, and review a script. The page does not store footage and it does not run the ffmpeg render.

**Env vars**

| Name | Used for |
|---|---|
| `STUDIO_ACCESS_TOKEN` | Team password for the web app. Required. |
| `BRAND_JSON` | Optional path to a clinic `brand.json` for the existing generators. |
| `IHWC_PROVIDER_VOICE_ID` | Optional voice id for Irving. Never commit the value. |
| `NAPERVILLE_PROVIDER_VOICE_ID` | Optional voice id for Naperville. Never commit the value. |

Copy `.env.example` to `.env` locally. `.env` is gitignored.

## The two hard rules (reject the cut if either fails)

- **Policy** — [`docs/compliance.md`](docs/compliance.md). Sell process, people, and place.
- **Placement** — [`docs/placement.md`](docs/placement.md). **Graphics never cover a human face.**
  Enforced in code (`face_place.py`, YuNet), non-negotiable.

## License

Code: [MIT](LICENSE). The bundled `yunet.onnx` is from the OpenCV Zoo under its own license;
`faster-whisper`, `Pillow` and `opencv-python-headless` are under their respective licenses.
The example logo and brand file are placeholders — bring your own brand assets.
