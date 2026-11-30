#!/usr/bin/env python3
"""Face-aware placement for BOTH captions and stickers (YuNet, handles profiles/angles).

Captions  -> bottom-anchored inside the safe zone, then pushed CLEAR of the speaker's
             face: if the low position would touch the face it lifts above the face;
             if there is no room either way it stays low (over jaw/collar, never the
             eyes/mouth). Never sits on the middle of a face.
Stickers  -> hug just above the face / a clear side / the lower third above the caption
             / else SKIP. Final rect is rejected if it overlaps ANY part of the face.

Writes cx/cy/dir onto each element so gen_caption_track.py just renders.
Usage: face_place.py SOURCE SEGMENTS_JSON SPEC_IN SPEC_OUT H CAP_CY_FALLBACK"""
import sys, json, os, cv2, numpy as np
from PIL import ImageDraw, Image, ImageFont

SRC   = sys.argv[1]
SEG   = json.loads(sys.argv[2])
SPEC_IN, SPEC_OUT = sys.argv[3], sys.argv[4]
H     = int(sys.argv[5])
CAP_FALLBACK = int(sys.argv[6])
W = 1080
TOP   = int(H*0.14)          # top safe boundary (14%)
BOT   = int(H*0.80)          # bottom safe boundary (20% from bottom)
MARG  = 36                   # side margin from frame edge
GAP   = 24                   # breathing gap between an element and a face/caption
HERE  = os.path.dirname(os.path.abspath(__file__))

# ---- fonts: must match gen_caption_track.py sizing ----
AV = "/System/Library/Fonts/Avenir Next.ttc"
def avenir(size, weight):
    for i in range(16):
        try:
            f=ImageFont.truetype(AV,size,index=i); nm=" ".join(f.getname()).lower()
            if weight.lower() in nm and "italic" not in nm: return f
        except Exception: break
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", size)
F_BODY = avenir(58,"Demi"); F_HOOK = avenir(66,"Bold"); F_STK = avenir(31,"Bold")
_d = ImageDraw.Draw(Image.new("RGBA",(10,10)))

def caption_h(text, font):
    nlines = text.count("|")+1
    lh = font.getbbox("Ag")[3]-font.getbbox("Ag")[1]
    return nlines*lh + (nlines-1)*18 + 28*2        # gap=18, pady=28 (matches build_caption)

def sticker_size(label):                            # matches build_sticker
    tw=_d.textbbox((0,0),label.upper(),font=F_STK)[2]
    return 66+12+tw+18*2+24, 90+24

# ---- face sampling across the clip's cut segments ----
def body_to_orig(tb):
    cum=0.0
    for a,b in SEG:
        d=b-a
        if tb<=cum+d+1e-6: return a+(tb-cum)
        cum+=d
    return SEG[-1][1]-0.05

cap=cv2.VideoCapture(SRC)
det=cv2.FaceDetectorYN.create(os.path.join(HERE,"models","yunet.onnx"),"",(320,320),0.6,0.3,50)
def faces_at(orig_t):
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0,orig_t)*1000); ok,fr=cap.read()
    if not ok: return []
    h,w=fr.shape[:2]; det.setInputSize((w,h))
    _,fs=det.detect(fr)
    out=[]
    if fs is not None:
        for f in fs:
            x,y,bw,bh=f[:4]
            if bh>0.74*h or bw>0.90*w: continue       # implausibly huge (false) box
            if bh<48 or bh<0.70*bw: continue           # tiny / flat (false) box
            if y>=H: continue                          # cropped out of this frame (4:5 top-crop)
            bh=min(bh, H-y)                            # clip to visible region
            out.append((float(x),float(y),float(bw),float(bh)))
    return out

def samples(start,end,n=9):
    return [faces_at(body_to_orig(float(ts))) for ts in np.linspace(start,end,n)]

def primary(frames):                 # largest-area face per frame = the subject speaking
    return [max(fs,key=lambda b:b[2]*b[3]) for fs in frames if fs]

def union_all(frames):               # every face, unioned (for stickers: avoid them all)
    xs=[b for fs in frames for b in fs]
    if not xs: return None
    x1=min(b[0] for b in xs); y1=min(b[1] for b in xs)
    x2=max(b[0]+b[2] for b in xs); y2=max(b[1]+b[3] for b in xs)
    return (x1,y1,x2-x1,y2-y1)

def pctl(vals,p):
    vals=sorted(vals)
    if not vals: return None
    k=(len(vals)-1)*p; f=int(k); c=min(f+1,len(vals)-1)
    return vals[f]+(vals[c]-vals[f])*(k-f)

def overlaps(cx,cy,w,h,face):        # rect(center) vs face box intersect?
    if face is None: return False
    fx,fy,fw,fh=face
    ax1,ay1,ax2,ay2 = cx-w/2,cy-h/2,cx+w/2,cy+h/2
    return not (ax2 <= fx or ax1 >= fx+fw or ay2 <= fy or ay1 >= fy+fh)

# ---- CAPTIONS: compute a face-clear cy for each ----
def place_caption(text, font, frames):
    capH = caption_h(text, font)
    low_cy = BOT - GAP - capH//2                     # preferred: as low as the safe zone allows
    prim = primary(frames)
    if not prim:
        return int(low_cy)                           # no face -> sit low
    chin = pctl([b[1]+b[3] for b in prim], 0.80)     # how far down the face reaches
    ftop = pctl([b[1]      for b in prim], 0.20)     # how high the face reaches
    if low_cy - capH//2 >= chin + GAP:
        return int(low_cy)                           # low position already clears the chin
    above_cy = ftop - GAP - capH//2                  # else try lifting the caption above the face
    if above_cy - capH//2 >= TOP:
        return int(above_cy)
    return int(low_cy)                               # face fills the band -> keep low (over jaw, not eyes/mouth)

# ---- STICKERS: keep off every face AND off the co-timed caption; else skip ----
def place_sticker(label, frames, caption_floor, cap_rects):
    sw,sh = sticker_size(label)
    uni = union_all(frames)
    cands=[]
    if uni is not None:
        fx,fy,fw,fh = uni
        if fy-TOP >= sh+8:                                                   # headroom above face
            cands.append((W//2, int(min(max(TOP+sh//2+6, fy-10-sh//2), 0.42*H)), "top"))
        if (W-14)-(fx+fw+MARG) >= sw+8:                                      # clear space right
            cands.append((int(W-sw//2-18), int(min(max(TOP+sh//2+6, fy+fh*0.30), 0.52*H)), "right"))
        if (fx-MARG)-14 >= sw+8:                                             # clear space left
            cands.append((int(sw//2+18),   int(min(max(TOP+sh//2+6, fy+fh*0.30), 0.52*H)), "left"))
    up_cy = int(caption_floor - GAP - sh//2)                                 # lower third, above caption
    cands.append((W//2, up_cy, "up"))
    for cx,cy,dr in cands:
        if cy-sh//2 < TOP or cy+sh//2 > BOT+sh:                  # sane vertical range
            continue
        if overlaps(cx,cy,sw,sh,uni):                           # never cover any face
            continue
        if any(overlaps(cx,cy,sw+16,sh+16,r) for r in cap_rects):  # never sit on a caption
            continue
        return (cx,cy,dr)
    return None                                      # no safe spot -> skip the sticker

# ---- pass 1: captions (so stickers can sit above them) ----
spec = json.load(open(SPEC_IN))
captions=[]      # (start,end,cy,capH)
for s in spec:
    if s.get("kind")=="sticker": continue
    font = F_HOOK if s.get("font")=="hook" else F_BODY
    fr = samples(s["start"], s["end"])
    cy = place_caption(s["text"], font, fr)
    s["cy"] = cy
    captions.append((s["start"], s["end"], cy, caption_h(s["text"],font)))
    print("  CAP %-42s cy%4d" % (s["text"].replace("|"," / ")[:42], cy))

def cotimed(start,end):
    return [(cy,capH) for (a,b,cy,capH) in captions if not (b < start or a > end)]
def caption_floor_for(start,end):
    tops=[cy-capH//2 for (cy,capH) in cotimed(start,end)]
    return min(tops) if tops else int(H*0.70)        # above the lowest co-timed caption, else lower-third
def caption_rects_for(start,end):                    # full-width-ish caption boxes to avoid
    return [(W//2, cy, 880, capH) for (cy,capH) in cotimed(start,end)]

# ---- pass 2: stickers ----
out=[]; skipped=[]
for s in spec:
    if s.get("kind")=="sticker":
        fr = samples(s["start"], s["end"])
        pos = place_sticker(s["label"], fr, caption_floor_for(s["start"], s["end"]),
                            caption_rects_for(s["start"], s["end"]))
        if pos is None:
            skipped.append(s["label"]); continue
        cx,cy,dr = pos
        s=dict(s); s["cx"],s["cy"],s["dir"]=int(cx),int(cy),dr
        print("  STK %-16s -> %-5s cx%4d cy%4d" % (s["label"],dr,cx,cy))
    out.append(s)
json.dump(out, open(SPEC_OUT,"w"))
for lbl in skipped: print("  SKIP %-14s (no face-safe spot)" % lbl)
