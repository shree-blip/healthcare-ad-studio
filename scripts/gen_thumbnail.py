#!/usr/bin/env python3
"""Bold, scroll-stopping but brand-safe thumbnail / cover, driven by brand.json.
Must pass the SAME compliance rules as the video (no body/results claims, drug names,
needles, before/after). Usage:
  gen_thumbnail.py SRC_FRAME OUT KICKER HEADLINE1 HEADLINE2 BADGE1 BADGE2 CROP(9x16|4x5|1x1)
Brand (colours, cream logo) via $BRAND_JSON or ./brand.json."""
import sys, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
from brandlib import load_brand, font as bfont

SRC_FRAME = sys.argv[1]; OUT = sys.argv[2]
B = load_brand()
KICK  = sys.argv[3] if len(sys.argv)>3 else B["clinic_name"].upper()
H1    = sys.argv[4] if len(sys.argv)>4 else "WHAT HAPPENS AT"
H2    = sys.argv[5] if len(sys.argv)>5 else "YOUR FIRST VISIT?"
BADGE1= sys.argv[6] if len(sys.argv)>6 else "FREE"
BADGE2= sys.argv[7] if len(sys.argv)>7 else "CONSULT"
CROP  = sys.argv[8] if len(sys.argv)>8 else "9x16"

W = 1080
H = {"9x16":1920,"4x5":1350,"1x1":1080}.get(CROP,1080)
GREEN=B["colors"]["green"]; GOLD=B["colors"]["gold"]; WHITE=(255,255,255)
def avenir(size, weight="Heavy"): return bfont(B,size,weight)

im = Image.open(SRC_FRAME).convert("RGB")
scale = max(W/im.width, H/im.height)
im = im.resize((int(im.width*scale), int(im.height*scale)), Image.LANCZOS)
x = (im.width-W)//2; y = max(0, int(im.height*0.06))
im = im.crop((x,y,x+W,y+H))
im = ImageEnhance.Contrast(im).enhance(1.18)
im = ImageEnhance.Color(im).enhance(1.28)
im = ImageEnhance.Brightness(im).enhance(1.03)
im = im.filter(ImageFilter.UnsharpMask(radius=3, percent=90, threshold=2))

d = ImageDraw.Draw(im, "RGBA")
grad = Image.new("L",(1,H),0)
for yy in range(H):
    v = min(247, int(255 * max(0,(yy-H*0.40)/(H*0.42))**1.3))
    grad.putpixel((0,yy), v)
grad = grad.resize((W,H))
scrim = Image.new("RGBA",(W,H),(6,10,8,255)); scrim.putalpha(grad)
im = Image.alpha_composite(im.convert("RGBA"), scrim).convert("RGB")
d = ImageDraw.Draw(im,"RGBA")

def stroke_text(d, pos, text, font, fill, stroke=(0,0,0), sw=10, center=True, anchor_x=None):
    tb = d.textbbox((0,0),text,font=font); tw=tb[2]-tb[0]; x = (W-tw)//2 if center else anchor_x
    yy = pos
    for dx in range(-sw,sw+1,2):
        for dy in range(-sw,sw+1,2):
            if dx*dx+dy*dy<=sw*sw: d.text((x+dx-tb[0],yy+dy-tb[1]),text,font=font,fill=stroke+(255,))
    d.text((x-tb[0],yy-tb[1]),text,font=font,fill=fill+(255,))
    return tw

fk = avenir(34,"Bold")
def spaced(d, text, font, y, fill, ls=6, sw=6):
    tot=sum((d.textbbox((0,0),c,font=font)[2]-d.textbbox((0,0),c,font=font)[0])+ls for c in text)-ls
    x=(W-tot)//2
    for c in text:
        for dx in(-sw,0,sw):
            for dy in(-sw,0,sw): d.text((x+dx,y+dy),c,font=font,fill=(6,10,8,255))
        d.text((x,y),c,font=font,fill=fill+(255,))
        x+=(d.textbbox((0,0),c,font=font)[2]-d.textbbox((0,0),c,font=font)[0])+ls

H_BASE = {"9x16":1430,"4x5":1055,"1x1":760}.get(CROP,760)
maxw = W-120
def fit_font(base):
    for sz in range(base, 48, -3):
        f=avenir(sz,"Heavy")
        if max(d.textbbox((0,0),H1,font=f)[2], d.textbbox((0,0),H2,font=f)[2]) <= maxw:
            return f, sz
    return avenir(50,"Heavy"), 50
fh, fsz = fit_font({"9x16":96,"4x5":90,"1x1":84}.get(CROP,84))
line_gap = int(fsz*1.12)
spaced(d, KICK, fk, H_BASE-70, GOLD, ls=5, sw=5)
stroke_text(d, H_BASE, H1, fh, WHITE, sw=max(7,int(fsz*0.11)))
stroke_text(d, H_BASE+line_gap, H2, fh, GOLD, sw=max(7,int(fsz*0.11)))

bx,R = W-180, 150
by = {"9x16":250,"4x5":200,"1x1":190}.get(CROP,200)
pts=[]
for i in range(28):
    ang=math.pi*2*i/28; r=R if i%2==0 else R*0.74
    pts.append((bx+r*math.cos(ang), by+r*math.sin(ang)))
d.polygon(pts, fill=GREEN+(255,))
pts2=[(bx+(R-10 if i%2==0 else (R-10)*0.74)*math.cos(math.pi*2*i/28),
       by+(R-10 if i%2==0 else (R-10)*0.74)*math.sin(math.pi*2*i/28)) for i in range(28)]
d.polygon(pts2, outline=WHITE+(255,), width=5)
fb1=avenir(66,"Heavy"); fb2=avenir(44,"Bold")
tb=d.textbbox((0,0),BADGE1,font=fb1); d.text((bx-(tb[2]-tb[0])//2, by-58),BADGE1,font=fb1,fill=WHITE+(255,))
tb=d.textbbox((0,0),BADGE2,font=fb2); d.text((bx-(tb[2]-tb[0])//2, by+14),BADGE2,font=fb2,fill=GOLD+(255,))

logo_path = B.get("logo_cream_png") or B.get("logo_lockup_png")
if logo_path and os.path.exists(logo_path):
    logo=Image.open(logo_path).convert("RGBA")
    lw=330; logo=logo.resize((lw,int(logo.height*lw/logo.width)),Image.LANCZOS)
    im_rgba=im.convert("RGBA"); im_rgba.alpha_composite(logo,((W-lw)//2, H-logo.height-60))
    im = im_rgba.convert("RGB")
im.save(OUT, quality=92)
print("thumbnail ->", OUT, im.size)
