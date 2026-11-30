# Placement doctrine — graphics NEVER cover a human face

This is the rule that was learned the hard way and is now enforced in code
(`face_place.py`, OpenCV **YuNet**). Treat it as non-negotiable: a caption or sticker
that lands on someone's eyes, nose, or mouth makes the ad look amateur and gets it
scrolled past. Read this before touching any placement numbers.

## The core model
For every caption and every sticker, sample the source across the element's on-screen
window, detect faces (YuNet handles profiles/angles), and place the element so its box
**does not overlap the face box**. Positions are computed per element, not fixed per video,
because the subject moves and close-ups make the face fill the frame.

## Captions (full-width, bottom-preferred)
- Anchor the caption **low**, just inside the bottom-20% safe zone. Low captions read as
  standard Reels subtitles and naturally sit over the collar/chest, below the chin.
- If the low position would still touch the face (tight close-up where the face reaches
  far down the frame), **lift the caption above the face** when there is headroom above.
- If the face fills the whole safe band (extreme macro beauty shot) and neither low nor
  high is clear, keep it **low** — over the jaw/collar, never centred on eyes/mouth. This
  is the least-bad case and should be rare; it is still below the mouth.
- Use the **largest face per frame** (the speaker) to decide, not every background face,
  so one small face in the distance doesn't shove the caption around.

## Stickers (compact, placed around the face)
Priority order, first that fits and does not overlap any face wins:
1. **Hug just above** the face (headroom at top).
2. A **clear side** (right, then left) with real empty space beside the subject.
3. The **lower third, just above the caption** (so the two never collide).
4. **Skip the sticker entirely.** A dropped accent is always better than a covered face.

## 4:5 (Feed) is the dangerous one
The 4:5 crop (`crop=1080:1350:0:0`, top-aligned) makes close-up faces *proportionally
larger*, so a fixed caption that was fine in 9:16 lands on the chin/mouth in 4:5. Keep the
top-aligned crop (it maximises the gap between an upper face and a bottom caption) and let
the face-aware placement handle the rest. Expect more sticker **skips** in 4:5 close-ups —
that is correct behaviour.

## Things that are NOT negotiable
- No syringe / pill / vial / needle icons, ever (compliance + taste). Use the compliant
  icon set only (calendar, clipboard, target, sparkle, check, clock, pin, droplet, face).
- Phone icon on an end card = the classic handset glyph **☎**, never a smartphone outline.
- Verify every export with a contact sheet and actually look at the faces.
