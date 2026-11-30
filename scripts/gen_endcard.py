#!/usr/bin/env python3
"""Animated designed end card (opaque) -> PNG sequence, driven by brand.json.
Logo + city + CTA button + ☎ phone + address. Brand config via brandlib.load_brand().
Usage: gen_endcard.py OUTDIR DUR [H]   (brand from $BRAND_JSON or ./brand.json)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
from brandlib import load_brand, font as bfont

OUTDIR = sys.argv[1]; DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 3.4
H = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
os.makedirs(OUTDIR, exist_ok=True)
W = 1080; FPS = 24000/1001; N = int(round(DUR*FPS))

B = load_brand()
GREEN = B["colors"]["green"]; WHITE = (255,255,255); BG = B["colors"]["bg"]; INK = B["colors"]["ink"]
F_BTN = bfont(B,46,"Bold"); F_PHONE = bfont(B,50,"Bold"); F_ADDR = bfont(B,31,"Medium")

logo = Image.open(B["logo_lockup_png"]).convert("RGBA")
lw = 600 if H>=1920 else 470; logo = logo.resize((lw,int(logo.height*lw/logo.width)),Image.LANCZOS)
def ease(x): return 1-(1-max(0,min(1,x)))**3

def make_button():
    d0=ImageDraw.Draw(Image.new("RGBA",(10,10))); txt=B["cta"]
    bb=d0.textbbox((0,0),txt,font=F_BTN); tw,th=bb[2]-bb[0],bb[3]-bb[1]
    bw,bh=tw+128, th+64
    im=Image.new("RGBA",(bw,bh),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,bw-1,bh-1],radius=bh//2,fill=GREEN+(255,))
    d.text(((bw-tw)//2-bb[0],(bh-th)//2-bb[1]),txt,font=F_BTN,fill=WHITE+(255,))
    return im
btn=make_button()

def glyph_img(ch, fontpath, size, color):
    f=ImageFont.truetype(fontpath,size); bb=f.getbbox(ch)
    im=Image.new("RGBA",(bb[2]-bb[0]+8,bb[3]-bb[1]+8),(0,0,0,0))
    ImageDraw.Draw(im).text((4-bb[0],4-bb[1]),ch,font=f,fill=color+(255,)); return im

def phone_layer():
    im=Image.new("RGBA",(W,96),(0,0,0,0)); d=ImageDraw.Draw(im)
    num=B["phone"]
    if not num: return None
    bb=d.textbbox((0,0),num,font=F_PHONE); tw=bb[2]-bb[0]
    ph=glyph_img("☎",B["fonts"]["symbols"],58,GREEN)   # ☎ classic phone, never a smartphone
    total=ph.width+14+tw; x0=(W-total)//2
    im.alpha_composite(ph,(x0,48-ph.height//2))
    d.text((x0+ph.width+14,30-bb[1]),num,font=F_PHONE,fill=GREEN+(255,))
    return im
phone=phone_layer()

def line_layer(text, fnt, color, h):
    if not text: return None
    im=Image.new("RGBA",(W,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    bb=d.textbbox((0,0),text,font=fnt); tw=bb[2]-bb[0]
    d.text(((W-tw)//2-bb[0],(h-(bb[3]-bb[1]))//2-bb[1]),text,font=fnt,fill=color+(255,))
    return im
# address line, then optional website line under it
addr = line_layer(B["address"], F_ADDR, INK, 70)
site = line_layer(B["website"],  F_ADDR, GREEN, 60)

if H>=1920: LOGO_Y,BTN_Y,PHONE_Y,ADDR_Y,SITE_Y = 470,1000,1180,1290,1352
else:       LOGO_Y,BTN_Y,PHONE_Y,ADDR_Y,SITE_Y = 250, 640, 800, 888, 946
def amul(im,a):
    if a>=0.999: return im
    r,g,b,al=im.split(); return Image.merge("RGBA",(r,g,b,al.point(lambda v:int(v*a))))

for n in range(N):
    t=n/FPS; frame=Image.new("RGBA",(W,H),BG+(255,))
    p=ease(t/0.5);            frame.alpha_composite(amul(logo,p),((W-logo.width)//2,int(LOGO_Y+30*(1-p))))
    p=ease((t-0.55)/0.4)
    if p>0: frame.alpha_composite(amul(btn,p),((W-btn.width)//2,int(BTN_Y+24*(1-p))))
    p=ease((t-0.8)/0.4)
    if p>0 and phone: frame.alpha_composite(amul(phone,p),(0,int(PHONE_Y+16*(1-p))))
    p=ease((t-0.95)/0.4)
    if p>0 and addr: frame.alpha_composite(amul(addr,p),(0,int(ADDR_Y+14*(1-p))))
    p=ease((t-1.05)/0.4)
    if p>0 and site: frame.alpha_composite(amul(site,p),(0,int(SITE_Y+14*(1-p))))
    frame.convert("RGB").save(os.path.join(OUTDIR,"e%05d.png"%n))
print("endcard: %d frames, %.2fs (%s)"%(N,DUR,B["clinic_name"]))
