#!/usr/bin/env python3
"""Reusable compliant icon set (stroke-based, monochrome). No needles/pills/vials."""
import math
from PIL import Image, ImageDraw

def _w(s): return max(4, int(s*0.085))

def draw_icon(d, name, cx, cy, s, color):
    """Draw icon centered at (cx,cy) fitting in s x s. color=(r,g,b)."""
    c = color+(255,); w=_w(s); r=s/2
    L=cx-r; T=cy-r; R=cx+r; B=cy+r
    if name=="clock":
        d.ellipse([L,T,R,B],outline=c,width=w); d.line([cx,cy,cx,cy-r*0.55],fill=c,width=w); d.line([cx,cy,cx+r*0.45,cy],fill=c,width=w)
    elif name=="check":
        d.line([(cx-r*0.55,cy),(cx-r*0.1,cy+r*0.5),(cx+r*0.62,cy-r*0.55)],fill=c,width=int(w*1.3),joint="curve")
    elif name=="phone":   # smartphone — unambiguous
        bw,bh=s*0.56,s*0.9; x0,y0=cx-bw/2,cy-bh/2
        d.rounded_rectangle([x0,y0,x0+bw,y0+bh],radius=s*0.14,outline=c,width=w)
        d.line([(cx-bw*0.18,y0+w*1.4),(cx+bw*0.18,y0+w*1.4)],fill=c,width=max(3,int(w*0.8)))  # speaker
        d.ellipse([cx-w*0.7,y0+bh-w*2.4,cx+w*0.7,y0+bh-w*1.0],fill=c)                          # home dot
    elif name=="calendar":
        x0,y0=cx-r*0.9,cy-r*0.8
        d.rounded_rectangle([x0,y0+r*0.18,x0+r*1.8,y0+r*1.75],radius=s*0.08,outline=c,width=w)
        d.line([(x0,y0+r*0.62),(x0+r*1.8,y0+r*0.62)],fill=c,width=w)             # header rule
        d.line([(x0+r*0.45,y0),(x0+r*0.45,y0+r*0.36)],fill=c,width=w)            # tab
        d.line([(x0+r*1.35,y0),(x0+r*1.35,y0+r*0.36)],fill=c,width=w)            # tab
        d.ellipse([cx-w*0.8,cy+r*0.2,cx+w*0.8,cy+r*0.2+w*1.6],fill=c)            # date dot
    elif name=="clipboard":
        x0,y0=cx-r*0.72,cy-r*0.85
        d.rounded_rectangle([x0,y0+r*0.22,x0+r*1.44,y0+r*1.75],radius=s*0.08,outline=c,width=w)
        d.rounded_rectangle([cx-r*0.32,y0,cx+r*0.32,y0+r*0.42],radius=s*0.05,fill=c)   # clip
        for i,yy in enumerate([0.75,1.05,1.35]):
            ln = r*(1.0 if i<2 else 0.62)
            d.line([(x0+r*0.28,y0+r*yy),(x0+r*0.28+ln,y0+r*yy)],fill=c,width=max(3,int(w*0.8)))
    elif name=="target":
        d.ellipse([L,T,R,B],outline=c,width=w); d.ellipse([cx-r*0.5,cy-r*0.5,cx+r*0.5,cy+r*0.5],outline=c,width=w)
        d.ellipse([cx-r*0.14,cy-r*0.14,cx+r*0.14,cy+r*0.14],fill=c)
    elif name=="sparkle":
        for (px,py,sc) in [(cx,cy,1.0),(cx+r*0.7,cy-r*0.7,0.42)]:
            rr=r*sc
            d.polygon([(px,py-rr),(px+rr*0.26,py-rr*0.26),(px+rr,py),(px+rr*0.26,py+rr*0.26),
                       (px,py+rr),(px-rr*0.26,py+rr*0.26),(px-rr,py),(px-rr*0.26,py-rr*0.26)],fill=c)
    elif name=="face":
        d.ellipse([L,T,R,B],outline=c,width=w)
        d.ellipse([cx-r*0.42,cy-r*0.28,cx-r*0.22,cy-r*0.04],fill=c)
        d.ellipse([cx+r*0.22,cy-r*0.28,cx+r*0.42,cy-r*0.04],fill=c)
        d.arc([cx-r*0.5,cy-r*0.25,cx+r*0.5,cy+r*0.55],20,160,fill=c,width=w)
    elif name=="droplet":
        d.pieslice([cx-r*0.6,cy-r*0.2,cx+r*0.6,cy+r*0.7],0,360,outline=c,width=w)
        d.polygon([(cx-r*0.52,cy+r*0.12),(cx+r*0.52,cy+r*0.12),(cx,cy-r*0.75)],fill=(0,0,0,0))
        d.line([(cx-r*0.52,cy+r*0.1),(cx,cy-r*0.78)],fill=c,width=w); d.line([(cx+r*0.52,cy+r*0.1),(cx,cy-r*0.78)],fill=c,width=w)
    elif name=="pin":
        d.ellipse([cx-r*0.55,cy-r*0.75,cx+r*0.55,cy+r*0.35],outline=c,width=w)
        d.polygon([(cx-r*0.38,cy+r*0.1),(cx+r*0.38,cy+r*0.1),(cx,cy+r*0.8)],fill=c)
        d.ellipse([cx-r*0.17,cy-r*0.37,cx+r*0.17,cy-r*0.03],fill=c)

if __name__=="__main__":
    names=["phone","calendar","clipboard","target","sparkle","face","droplet","check","clock","pin"]
    pad=30; cell=150; cols=len(names)
    im=Image.new("RGBA",(cols*cell, cell+60),(245,245,242,255)); d=ImageDraw.Draw(im)
    for i,n in enumerate(names):
        cx=i*cell+cell//2; cy=cell//2+10
        # chip
        d.rounded_rectangle([cx-55,cy-55,cx+55,cy+55],radius=24,fill=(0,48,18,255))
        draw_icon(d,n,cx,cy,70,(255,255,255))
    im.save("/private/tmp/claude-501/-Users-focus-Desktop-App-FullStack-Video-Editing/138f4224-60f6-4f15-b6fb-4a30d309472d/scratchpad/icon_test.png")
    print("wrote icon_test.png")
