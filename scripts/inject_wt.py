#!/usr/bin/env python3
"""Transcribe each caption's voice clip for word-level timestamps and inject per-caption
word activation times (`wt`, relative to caption start) into placed caption specs, so the
word-pop highlight syncs to when the voice actually says each word.
Run with the faster-whisper venv python. Usage: inject_wt.py config.json"""
import sys, json, os
from faster_whisper import WhisperModel
cfg = json.load(open(sys.argv[1]))
model = WhisperModel("small", device="cpu", compute_type="int8")
_cache = {}
def words_of(clip):
    if clip not in _cache:
        segs, _ = model.transcribe(clip, word_timestamps=True)
        ws = [(w.word.strip(), float(w.start)) for s in segs for w in (s.words or [])]
        _cache[clip] = ws
    return _cache[clip]
def norm(x): return ''.join(c for c in x.lower() if c.isalnum())
def sub(ws, frm, upto):
    i0, i1 = 0, len(ws)
    if frm:
        for i,(w,_) in enumerate(ws):
            if norm(w) and (norm(frm) in norm(w) or norm(w) in norm(frm)): i0 = i; break
    if upto:
        for i,(w,_) in enumerate(ws):
            if norm(w) and (norm(upto) in norm(w) or norm(w) in norm(upto)): i1 = i; break
    return ws[i0:i1]

for vid in cfg["videos"]:
    caps = vid["captions"]
    for specpath in vid["specs"]:
        spec = json.load(open(specpath)); ci = 0
        for s in spec:
            if s.get("kind") == "sticker": continue
            cc = caps[ci]; ci += 1
            ws = sub(words_of(cc["clip"]), cc.get("from"), cc.get("upto"))
            place, cstart = cc["place"], s["start"]
            capwords = [w for line in s["text"].split("|") for w in line.split()]
            N, M = len(capwords), len(ws)
            wt = []
            for i in range(N):
                if M == 0: wt.append(round(0.18 + i*0.28, 3)); continue
                vj = min(M-1, round(i * M / max(1, N)))
                wt.append(round(place + ws[vj][1] - cstart, 3))
            s["wt"] = wt
        json.dump(spec, open(specpath, "w"))
        print(f"  {os.path.basename(specpath)}: wt for {ci} captions")
print("INJECT DONE")
