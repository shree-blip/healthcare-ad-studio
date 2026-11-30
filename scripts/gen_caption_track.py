#!/usr/bin/env python3
"""Lively, face-aware caption + sticker track -> PNG sequence.
Captions render WORD-POP karaoke: all words visible, the active word
scales up + turns the accent color as it is spoken (synced to the voice when word
timings are injected; even time-share across the window otherwise).
Set WORDPOP=0 for the old whole-phrase style.
Usage: gen_caption_track.py OUTDIR DUR SPEC.json [HEIGHT] [CAP_CY] [STK_CY]
Captions: {start,end,text(|lines),font,cy,emph[]}
Stickers: {kind:"sticker",start,end,icon,label,cx?,cy?,dir?}  (cx/cy/dir usually set by face_place.py)"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
from icon_lib import draw_icon

OUTDIR, DUR, SPEC = sys.argv[1], float(sys.argv[2]), sys.argv[3]
H = int(sys.argv[4]) if len(sys.argv) > 4 else 1920
CAP_CY = int(sys.argv[5]) if len(sys.argv) > 5 else None
STK_CY = int(sys.argv[6]) if len(sys.argv) > 6 else None
WORDPOP = os.environ.get("WORDPOP","1") != "0"
os.makedirs(OUTDIR, exist_ok=True)
W = 1080; FPS = 24000/1001; N = int(round(DUR*FPS))

# optional bottom scrim (hides residual baked-in subtitles on top-cropped clips)
SCRIM_PX = int(os.environ.get("SCRIM_PX","0"))
SCRIM = None
if SCRIM_PX > 0:
    SCRIM = Image.new("RGBA",(W,H),(0,0,0,0)); _sd = ImageDraw.Draw(SCRIM)
    for yy in range(H-SCRIM_PX, H):
        p = (yy-(H-SCRIM_PX))/SCRIM_PX
        a = min(252, int(252*(p/0.72)**1.25))
        _sd.line([(0,yy),(W,yy)], fill=(9,13,11,a))
GREEN=(0,48,18); GOLD=(255,200,58); WHITE=(255,255,255)
AV="/System/Library/Fonts/Avenir Next.ttc"
def avenir(size, weight="Demi"):
    for i in range(16):
        try:
            f=ImageFont.truetype(AV,size,index=i); nm=" ".join(f.getname()).lower()
            if weight.lower() in nm and "italic" not in nm: return f
        except Exception: break
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", size)
FONTS={"body":avenir(58,"Demi"),"hook":avenir(66,"Bold")}
F_STK=avenir(31,"Bold")
_d0=ImageDraw.Draw(Image.new("RGBA",(10,10)))

def rounded(size,r,fill):
    im=Image.new("RGBA",size,(0,0,0,0)); ImageDraw.Draw(im).rounded_rectangle([0,0,size[0]-1,size[1]-1],radius=r,fill=fill); return im
def tok(s, emph):
    return [[(w, w.strip('.,"“”’?!&') in emph) for w in line.split()] for line in s.split("|")]

def ease_out(x): return 1-(1-max(0,min(1,x)))**3

# ---- whole-phrase caption (fallback, WORDPOP=0) ----
def build_caption(lines, font):
    lh=font.getbbox("Ag")[3]-font.getbbox("Ag")[1]; gap=18; spw=_d0.textbbox((0,0)," ",font=font)[2]
    def lw(toks):
        w=0
        for i,(t,_) in enumerate(toks):
            bb=_d0.textbbox((0,0),t,font=font); w+=bb[2]-bb[0]
            if i<len(toks)-1: w+=spw+2
        return w
    bw=max(lw(ln) for ln in lines); bh=len(lines)*lh+(len(lines)-1)*gap
    padx,pady=46,28; W2,H2=bw+padx*2,bh+pady*2
    img=rounded((W2,H2),34,(12,18,14,180)); d=ImageDraw.Draw(img)
    y=pady
    for toks in lines:
        x=(W2-lw(toks))//2
        for t,emph in toks:
            col=GOLD if emph else WHITE
            for dx,dy in ((0,2),(2,1),(-2,1)): d.text((x+dx,y+dy),t,font=font,fill=(0,0,0,150))
            d.text((x,y),t,font=font,fill=col+(255,))
            bb=_d0.textbbox((0,0),t,font=font); x+=(bb[2]-bb[0])+spw+2
        y+=lh+gap
    return img

# ---- word-pop caption: lay out words, cache per-word images, karaoke highlight ----
def word_glyph(text, font, col):
    bb=_d0.textbbox((0,0),text,font=font); w=bb[2]-bb[0]; h=bb[3]-bb[1]; m=10
    im=Image.new("RGBA",(w+2*m,h+2*m),(0,0,0,0)); dd=ImageDraw.Draw(im)
    ox,oy=m-bb[0],m-bb[1]
    for sdx,sdy in ((0,3),(2,2),(-2,2),(0,0)): dd.text((ox+sdx,oy+sdy),text,font=font,fill=(0,0,0,185))
    dd.text((ox,oy),text,font=font,fill=col+(255,))
    return im

def build_wordpop(lines, font, s, e, wtimes=None):
    lh=font.getbbox("Ag")[3]-font.getbbox("Ag")[1]; gap=18
    spw=_d0.textbbox((0,0)," ",font=font)[2]+14          # extra slack so the pop never collides
    def lw(toks):
        w=0
        for i,(t,_) in enumerate(toks):
            bb=_d0.textbbox((0,0),t,font=font); w+=bb[2]-bb[0]
            if i<len(toks)-1: w+=spw+2
        return w
    bw=max(lw(ln) for ln in lines); bh=len(lines)*lh+(len(lines)-1)*gap
    padx,pady=46,28; W2,H2=bw+padx*2,bh+pady*2
    pill=rounded((W2,H2),34,(12,18,14,180))
    words=[]; y=pady
    for toks in lines:
        x=(W2-lw(toks))//2
        for t,emph in toks:
            bb=_d0.textbbox((0,0),t,font=font); ww=bb[2]-bb[0]
            words.append(dict(t=t,emph=emph,cx=x+ww/2.0,cy=y+lh/2.0,
                              gw=word_glyph(t,font,GOLD), ww_=word_glyph(t,font,WHITE)))
            x+=ww+spw+2
        y+=lh+gap
    if wtimes and len(wtimes) == len(words):
        # SYNC to real voice: each word activates when it is actually spoken (rel to caption start)
        appear = [max(0.03, float(t)) for t in wtimes]
        for i in range(1, len(appear)):            # keep monotonic non-decreasing
            if appear[i] < appear[i-1]: appear[i] = appear[i-1]
        appear.append(e - s)
    else:
        # fallback: even, length-weighted share across the window (no voice to sync to)
        weights=[len(w["t"])+1 for w in words]; tot=sum(weights)
        span=max(0.3,(e-s)-0.18); cum=0.0; appear=[]
        for wt in weights:
            appear.append(0.18+(cum/tot)*span); cum+=wt
        appear.append(e-s)
    return dict(W2=W2,H2=H2,pill=pill,words=words,appear=appear)

def wordpop_img(cap, tr):
    img=cap["pill"].copy(); words=cap["words"]; ap=cap["appear"]
    for i,wd in enumerate(words):
        active = ap[i] <= tr < ap[i+1]
        age = tr - ap[i]
        # transient pop on becoming active, then settle to 1.0 (steady state = gold colour only -> no reflow collision)
        sc = 1.0 + 0.16*(1-ease_out(age/0.14)) if (active and age < 0.14) else 1.0
        g = wd["gw"] if (active or wd["emph"]) else wd["ww_"]
        if sc != 1.0:
            g = g.resize((max(1,int(g.width*sc)), max(1,int(g.height*sc))), Image.LANCZOS)
        lift = int(6*(1-ease_out(age/0.14))) if (active and age < 0.14) else 0
        img.alpha_composite(g, (int(wd["cx"]-g.width/2), int(wd["cy"]-g.height/2-lift)))
    return img

# ---- build element list ----
els=[]
for s in json.load(open(SPEC)):
    if s.get("kind")=="sticker":
        cy = s.get("cy", STK_CY if STK_CY is not None else 300)
        cx = s.get("cx", W//2); dr = s.get("dir","top")
        els.append(dict(kind="sticker",s=s["start"],e=s["end"],img=None,
                        icon=s["icon"],label=s["label"],cx=cx,cy=cy,dir=dr))
    else:
        cy = s.get("cy", CAP_CY if CAP_CY is not None else 1200)   # per-caption cy (face_place) wins
        lines=tok(s["text"],set(s.get("emph",[]))); font=FONTS[s.get("font","body")]
        if WORDPOP:
            els.append(dict(kind="capwp",s=s["start"],e=s["end"],cap=build_wordpop(lines,font,s["start"],s["end"],s.get("wt")),cx=W//2,cy=cy,dir="up"))
        else:
            els.append(dict(kind="caption",s=s["start"],e=s["end"],img=build_caption(lines,font),cx=W//2,cy=cy,dir="up"))

def build_sticker(icon,label):
    label=label.upper(); bb=_d0.textbbox((0,0),label,font=F_STK); tw=bb[2]-bb[0]
    ic=66; pad=18; h=90; w=ic+12+tw+pad*2
    img=Image.new("RGBA",(w+24,h+24),(0,0,0,0)); d=ImageDraw.Draw(img)
    d.rounded_rectangle([14,17,14+w,17+h],radius=h//2,fill=(0,38,15,85))
    d.rounded_rectangle([10,10,10+w,10+h],radius=h//2,fill=(255,255,255,255))
    cxi=10+pad+ic//2; cyi=10+h//2
    d.ellipse([cxi-ic//2,cyi-ic//2,cxi+ic//2,cyi+ic//2],fill=GREEN+(255,))
    draw_icon(d,icon,cxi,cyi,int(ic*0.62),WHITE)
    d.text((cxi+ic//2+12, cyi-(bb[3]-bb[1])//2-bb[1]), label, font=F_STK, fill=GREEN+(255,))
    return img
for el in els:
    if el["kind"]=="sticker": el["img"]=build_sticker(el["icon"],el["label"])

# ---- animation ----
def ease_back(p):
    c1=2.0; c3=c1+1; return 1+c3*(p-1)**3+c1*(p-1)**2
def amul(im,a):
    if a>=0.999: return im
    r,g,b,al=im.split(); return Image.merge("RGBA",(r,g,b,al.point(lambda v:int(v*a))))
def place(frame,img,cx,cy,scale,rot,alpha):
    im=img
    if abs(rot)>0.15: im=im.rotate(rot,expand=True,resample=Image.BICUBIC)
    if abs(scale-1)>0.01:
        nw,nh=max(1,int(im.width*scale)),max(1,int(im.height*scale)); im=im.resize((nw,nh),Image.LANCZOS)
    if alpha<0.999: im=amul(im,alpha)
    frame.alpha_composite(im,(int(cx-im.width/2),int(cy-im.height/2)))

SIN,SOUT=0.44,0.26
DIRV={"up":(0,70),"top":(0,-70),"left":(-150,0),"right":(150,0)}
for n in range(N):
    t=n/FPS; frame=Image.new("RGBA",(W,H),(0,0,0,0))
    if SCRIM is not None: frame.alpha_composite(SCRIM)
    for el in els:
        s,e=el["s"],el["e"]
        if not (s<=t<=e+SOUT): continue
        sticker = el["kind"]=="sticker"
        base = wordpop_img(el["cap"], max(0.0,min(t-s, e-s))) if el["kind"]=="capwp" else el["img"]
        cx,cy=el["cx"],el["cy"]; dx=dy=0; rot=0.0
        if t < s+SIN:
            p=(t-s)/SIN
            if sticker: sc=ease_back(p)
            else:       sc=0.72+0.28*ease_back(p)
            alpha=min(1,p/0.42)
            ox,oy=DIRV.get(el["dir"],(0,0)); k=1-ease_out(p)
            dx=ox*k; dy=oy*k
            if sticker: rot=13*math.exp(-4.2*p)*math.cos(15*p)
        elif t >= e:
            q=min(1,(t-e)/SOUT); sc=1-0.28*q; alpha=1-q; dy=20*q
        else:
            sc=1.0; alpha=1.0; ph=t-s
            dy=3.0*math.sin(2*math.pi*0.7*ph)
            if sticker: rot=1.3*math.sin(2*math.pi*0.5*ph); sc=1.0+0.012*math.sin(2*math.pi*0.8*ph)
        place(frame,base,cx+dx,cy+dy,sc,rot,alpha)
    frame.save(os.path.join(OUTDIR,"f%05d.png"%n))
print("track: %d frames (%.2fs) from %s  wordpop=%s"%(N,DUR,os.path.basename(SPEC),WORDPOP))
