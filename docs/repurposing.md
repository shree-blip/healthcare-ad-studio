# Repurposing & new-script ads

Turn an **idea or a new script** into a finished, policy-compliant ad by **reusing real clinic
footage** — cutting clips from what already exists (plus a little more you ask for) and assembling
one new video driven by a fresh voiceover. This is the "I have a new angle, make the video" flow,
not a straight trim.

## Auto-detect
Treat these as repurposing requests and run the steps below: "repurpose this", "new ad from our
footage", "turn this into a video about X", "cut a clip out of the existing video and reuse it",
"here's a new script/idea — make the video".

## 0. Research first
Before writing or correcting a script, run [`research-and-funnel.md`](research-and-funnel.md): scrape
the clinic's **website / real services** (ask for the site if you can't find it) and audit their
**currently-running ads** in the Meta Ad Library, so the new creative is grounded in their real brand
and aimed at a **funnel gap** (e.g. their ads are all top-of-funnel → propose mid-/bottom-funnel).

## 1. Script
Use the user's script, or write a short compliant, funnel-stage-matched one yourself (hook →
process/experience → soft booking CTA, 15–30 s). Keep every line inside [`compliance.md`](compliance.md).

## 2. Voice — generate it (your own staff voice)
- The voiceover is your project's **own configured voice** — a **recorded or cloned voice of your
  own staff member, with that person's written consent.** Set it up **once, at project setup** in
  `brand.json` (`voice` block) — **never use someone else's voice.**
- If no voice is configured, **ask the user to set one up** before generating.
- Any TTS / voice-cloning provider works. If a provider (e.g. an MCP voice connector) is connected,
  use it and **recommend** generating the VO there.
- Always **natural speed and tone — never speed up the voice.** Fit the edit timing to the voice.

## 3. Footage — inventory, then ask for what's missing
A new script usually needs more than one clip. Take stock, and if it's short, **ask the user to
provide (and wait for):**
- **Facility** — inside *and* outside (photos or video): reception, rooms, signage, exterior.
- **The relevant product/treatment b-roll** for the topic.
- **Staff consulting / talking-head videos** — the provider to camera or with a client.

Photos become clips (gentle push-in / Ken-Burns). Don't build on too little real footage.

## 4. Assemble
Cut **face-aware** (see [`placement.md`](placement.md)), repurpose clips freely, and assemble **one**
video on the new script — VO-driven, through the default dynamic edit ([`dynamic-edit.md`](dynamic-edit.md)).
Export 9:16 + 4:5. Verify every face and every policy rule.

## 5. Never fabricate footage (hard rule)
- **Never generate AI footage** of scenes, treatments, results, products, the facility, or people.
  Everything the viewer sees is **real** footage.
- **Only exception:** if the story needs a line delivered to camera and no real take exists, you may
  generate a **short lip-sync clip of the actual speaker** (their real, consented likeness) — with
  **no visible AI evidence**: no artifacts, no invented scene, nothing that misrepresents reality.
  Lip-sync only, used sparingly.
- When unsure, **ask for a real clip** instead of generating one. Never present AI content as a real
  event that happened.
