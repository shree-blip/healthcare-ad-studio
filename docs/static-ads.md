# Static ads

Bold, high-contrast poster statics that match the video ads — built from clean, caption-free
stills, with the **same two hard rules**: the subject's face is the hero and is **never covered**,
and only the brand mark appears, sitting low. Driven by `make_static_ads.py` + a JSON config.

## The look
- **Punchy grade + vignette** on the photo (contrast/saturation up, edges darkened) so the subject
  pops — kept tasteful; skin stays natural, not orange.
- **Heavy outlined headline** (condensed extra-bold), rendered at 2× then downscaled so the ink
  outline is crisp, with **one accent-color keyword** (the same accent the video captions use).
- **Auto-fit** — the headline is scaled to a safe width and the panel is sized to the text with
  even padding, so nothing ever clips an edge.
- **Face-safe, always.** On a two-person/consult still the headline sits on a rounded panel in a
  clear zone (a wall, off both faces). On a close-up it sits in the lower third over a soft bottom
  scrim, below the chin — never on the eyes/nose/mouth, and clear of any wall lettering.
- **Logo low.** The brand mark only (never a secondary/partner logo), small, bottom, off the headline.

## Two layouts per still
- **A — headline over image** (1080×1350, 4:5 Feed): the bold headline laid over the photo.
- **B — image + brand band** (1080×1920, 9:16 Stories/Reels): the subject fills the top; a
  brand-color band below carries the headline + logo, with a thin accent line at the seam. Native
  vertical with no extra footage needed.

A still with little to say (a strong portrait) can run **logo-only** (`"lines": null`) — sometimes
the cleanest image converts best.

## Config

```json
{
  "logo": "assets/logo.png",
  "colors": { "gold": [255,201,60], "ink": [11,24,16], "band": [9,38,24] },
  "out_4x5": "out/4x5", "out_9x16": "out/9x16",
  "posters": [
    { "src": "stills/consult.jpg", "out": "Consult", "kind": "consult",
      "lines": ["Tired of", "one-size-fits-all", "plans?"], "emph": ["plans"],
      "cx45": 735, "cy45": 300, "maxw45": 470 },
    { "src": "stills/closeup.jpg", "out": "Closeup", "kind": "close",
      "lines": ["Book your", "free consult"], "emph": ["free"],
      "sub": "With a board-certified provider" },
    { "src": "stills/portrait.jpg", "out": "Portrait", "kind": "close", "lines": null }
  ]
}
```

- `kind` `"consult"` → panel over a clear zone (`cx45`,`cy45` center it; `maxw45` caps width).
- `kind` `"close"` → lower-third over a scrim (`bot45` = bottom anchor; `maxw45` caps width).
- `lines: null` → logo-only.
- Keep copy **policy-safe** — questions about the *experience* ("Tired of guessing?"), the booking,
  the personalized plan; never a drug name, a results promise, or talk about the viewer's body.

## Compliance carries over
Every rule in [`compliance.md`](compliance.md) applies to statics too: no vials/needles/boxes in
frame, no before/after, no body-shaming headline, brand mark only, text off every face.
