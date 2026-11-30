#!/usr/bin/env python3
"""Static ad posters from clean, caption-free stills — two layouts per still:
  4:5  (1080x1350) : bold outlined headline laid over the image, one accent keyword
  9:16 (1080x1920) : image on top + a brand-color band carrying the headline + logo
Rules baked in: the subject's face is the hero and is NEVER covered by type; the logo sits
low; headlines auto-fit so nothing clips. Drive it with a JSON config.

config.json:
  logo    : transparent PNG of the brand mark (dark art on transparent)
  colors  : {gold:[r,g,b], ink:[r,g,b], band:[r,g,b], white:[r,g,b]}   (optional)
  out_4x5, out_9x16 : output directories
  posters : [ {src, out, kind:"consult"|"close", lines:[...] | null, emph:[...],
               sub?, cx45?, cy45?, maxw45?, hi45?, bot45?} ]
             kind "consult": headline on a rounded panel over a wall/clear zone
             kind "close"  : headline in a lower-third over a bottom scrim; lines=null => logo only
Usage: make_static_ads.py config.json"""
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
import os, sys, json
cfg = json.load(open(sys.argv[1])); base = os.path.dirname(os.path.abspath(sys.argv[1]))
def P(p): return p if os.path.isabs(p) else os.path.join(base, p)
col = cfg.get("colors", {})
WHITE=tuple(col.get("white",[255,255,255])); GOLD=tuple(col.get("gold",[255,201,60]))
INK=tuple(col.get("ink",[11,24,16])); BAND=tuple(col.get("band",[9,38,24])); GLINE=GOLD
O45=P(cfg["out_4x5"]); O916=P(cfg["out_9x16"]); os.makedirs(O45,exist_ok=True); os.makedirs(O916,exist_ok=True)
FUT="/System/Library/Fonts/Supplemental/Futura.ttc"; AV="/System/Library/Fonts/Avenir Next.ttc"
def font(sz, want="condensed extra bold"):
    for p in (FUT, AV):
        for i in range(24):
            try:
                f=ImageFont.truetype(p,sz,index=i); nm=" ".join(f.getname()).lower()
                if all(w in nm for w in want.split()) and "italic" not in nm: return f
            except Exception: break
    for cand in ("/System/Library/Fonts/Supplemental/Arial Black.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(cand): return ImageFont.truetype(cand, sz)
    return ImageFont.load_default()
logo_src=Image.open(P(cfg["logo"])).convert("RGBA")
def tint(img,c):
    a=img.split()[3]; s=Image.new("RGBA",img.size,tuple(c)+(0,)); s.putalpha(a); return s
logo_cream=tint(logo_src,(247,242,230)); _D=ImageDraw.Draw(Image.new("RGBA",(10,10)))
def grade(im):
    im=ImageEnhance.Color(im).enhance(1.15); im=ImageEnhance.Contrast(im).enhance(1.11)
    im=ImageEnhance.Brightness(im).enhance(1.015); im=im.filter(ImageFilter.UnsharpMask(2.2,72,2))
    w,h=im.size; v=Image.new("L",(w,h),0)
    ImageDraw.Draw(v).ellipse([-w*0.30,-h*0.24,w*1.30,h*1.24],fill=255); v=v.filter(ImageFilter.GaussianBlur(int(h*0.1)))
    return Image.composite(im,ImageEnhance.Brightness(im).enhance(0.74),v)
def mark(lines, emph):
    es=set(w.strip(",?.!") for w in (emph or []))
    return [[(w, w.strip(",?.!") in es) for w in ln.split()] for ln in lines]
def fit_size(lines,max_w,hi,lo=28):
    for sz in range(hi,lo-1,-2):
        f=font(sz); sw=max(2,int(sz*0.075))
        if all(_D.textlength(" ".join(w for w,_ in ln),font=f)+sw*2<=max_w for ln in lines): return sz
    return lo
def render_block(lines,sz,lh=1.04,ss=2):
    f=font(sz*ss); sw=max(2,int(sz*ss*0.075)); rows=[]; bw=0; bh=0
    for ln in lines:
        full=" ".join(w for w,_ in ln); bb=_D.textbbox((0,0),full,font=f,stroke_width=sw)
        w=bb[2]-bb[0]; h=bb[3]-bb[1]; rows.append((full,ln,w,h,bb)); bw=max(bw,w); bh+=int(h*lh)
    layer=Image.new("RGBA",(bw+sw*2,bh+sw*2),(0,0,0,0)); dl=ImageDraw.Draw(layer); y=sw
    for full,ln,w,h,bb in rows:
        x=(layer.width-w)//2-bb[0]; dl.text((x,y-bb[1]),full,font=f,fill=WHITE,stroke_width=sw,stroke_fill=INK)
        cx=x
        for word,gold in ln:
            if gold: dl.text((cx,y-bb[1]),word,font=f,fill=GOLD)
            cx+=_D.textlength(word+" ",font=f)
        y+=int(h*lh)
    return layer.resize((layer.width//ss,layer.height//ss),Image.LANCZOS)
def paste_center(im,blk,cx,cy): im.alpha_composite(blk,(int(cx-blk.width/2),int(cy-blk.height/2)))
def panel(im,cx,cy,bw,bh,padx=52,pady=42,rad=34):
    x0,y0,x1,y1=cx-bw/2-padx,cy-bh/2-pady,cx+bw/2+padx,cy+bh/2+pady
    sh=Image.new("RGBA",im.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([x0+6,y0+9,x1+6,y1+9],radius=rad,fill=(0,0,0,70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    p=Image.new("RGBA",im.size,(0,0,0,0)); ImageDraw.Draw(p).rounded_rectangle([x0,y0,x1,y1],radius=rad,fill=BAND+(214,)); im.alpha_composite(p)
def scrim(im,y0,W,Himg,strength=210,color=(6,14,9)):
    sc=Image.new("RGBA",(W,Himg),(0,0,0,0)); px=sc.load()
    for y in range(y0,Himg):
        a=int(strength*min(1,(y-y0)/(Himg-y0)*1.4)**1.3)
        for x in range(W): px[x,y]=color+(a,)
    im.alpha_composite(sc)
def logo(im,tw,cx,cy):
    lh=int(logo_cream.height*tw/logo_cream.width); im.alpha_composite(logo_cream.resize((tw,lh),Image.LANCZOS),(int(cx-tw/2),int(cy-lh/2)))
def base45(src):
    return grade(Image.open(P(src)).convert("RGB").resize((1080,1350),Image.LANCZOS)).convert("RGBA")

for c in cfg["posters"]:
    lines = mark(c["lines"], c.get("emph")) if c.get("lines") else None
    kind=c["kind"]; W=1080
    # ---- 4:5 : headline over image ----
    im=base45(c["src"])
    if kind=="close": scrim(im,965 if lines else 1050,W,1350)
    if lines:
        mw=c.get("maxw45", 470 if kind=="consult" else 880); hi=c.get("hi45", 66)
        sz=fit_size(lines,mw,hi); blk=render_block(lines,sz)
        if kind=="consult":
            cx,cy=c.get("cx45",735),c.get("cy45",300); panel(im,cx,cy,blk.width,blk.height); paste_center(im,blk,cx,cy)
        else:
            cx=c.get("cx45",540); cy=c.get("bot45",1200)-blk.height/2
            if c.get("sub"):
                cy-=42; paste_center(im,blk,cx,cy); sf=font(26,"medium"); sw=_D.textlength(c["sub"],font=sf)
                ImageDraw.Draw(im).text((cx-sw/2,int(cy+blk.height/2+10)),c["sub"],font=sf,fill=WHITE,stroke_width=3,stroke_fill=INK)
            else: paste_center(im,blk,cx,cy)
    logo(im, 300 if (kind=="close" and not lines) else (240 if kind=="consult" else 190),
         540 if kind=="close" else 198, (1215 if (kind=="close" and not lines) else (1285 if kind=="close" else 1258)))
    im.convert("RGB").save(os.path.join(O45,c["out"]+"_4x5.jpg"),quality=94)
    # ---- 9:16 : image + brand band ----
    img=base45(c["src"]); canvas=Image.new("RGBA",(W,1920),BAND+(255,)); canvas.alpha_composite(img,(0,0)); d=ImageDraw.Draw(canvas)
    d.rectangle([0,1350,W,1356],fill=GLINE+(255,))
    sh=Image.new("RGBA",(W,1920),(0,0,0,0)); ImageDraw.Draw(sh).rectangle([0,1356,W,1470],fill=(0,0,0,90)); canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(40)))
    if lines:
        sz=fit_size(lines,940,78); blk=render_block(lines,sz); cy=1560 if not c.get("sub") else 1545
        paste_center(canvas,blk,540,cy)
        if c.get("sub"):
            sf=font(30,"medium"); sw=_D.textlength(c["sub"],font=sf); d.text((540-sw/2,int(cy+blk.height/2+14)),c["sub"],font=sf,fill=(230,236,230))
        logo(canvas,230,540,1810)
    else:
        logo(canvas,340,540,1635)
    canvas.convert("RGB").save(os.path.join(O916,c["out"]+"_9x16.jpg"),quality=94)
    print("->", c["out"])
print("DONE")
