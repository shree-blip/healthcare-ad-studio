#!/usr/bin/env python3
"""Shared brand/config loader for the healthcare-video Meta-ad compliance skill.

Every generator (end card, thumbnail, captions) reads one brand.json so the SAME
pipeline works for any clinic — swap the config, keep the engine. Resolution order:
    1. explicit path argument
    2. $BRAND_JSON
    3. ./brand.json in the current working directory (next to the footage)
    4. the bundled assets/brand.example.json  (so nothing crashes out of the box)

Colours are stored as [r,g,b] lists in JSON and returned as tuples.
"""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
_EXAMPLE = os.path.normpath(os.path.join(HERE, "..", "assets", "brand.example.json"))

def _resolve(path=None):
    for cand in (path, os.environ.get("BRAND_JSON"),
                 os.path.join(os.getcwd(), "brand.json"), _EXAMPLE):
        if cand and os.path.exists(cand):
            return cand
    raise FileNotFoundError("No brand.json found (set $BRAND_JSON or pass a path).")

def load_brand(path=None):
    b = json.load(open(_resolve(path)))
    b.setdefault("colors", {})
    for k, v in list(b["colors"].items()):
        if isinstance(v, (list, tuple)):
            b["colors"][k] = tuple(int(c) for c in v)
    # sensible fallbacks so a partial config still renders
    b["colors"].setdefault("green", (0, 48, 18))
    b["colors"].setdefault("gold",  (255, 200, 58))
    b["colors"].setdefault("ink",   (70, 86, 74))
    b["colors"].setdefault("bg",    (250, 250, 247))
    b.setdefault("clinic_name", "Your Clinic")
    b.setdefault("cta", "Schedule Your Free Consultation")
    b.setdefault("phone", "")
    b.setdefault("address", "")
    b.setdefault("website", "")
    b.setdefault("fonts", {})
    b["fonts"].setdefault("family_ttc", "/System/Library/Fonts/Avenir Next.ttc")
    b["fonts"].setdefault("symbols",    "/System/Library/Fonts/Apple Symbols.ttf")
    b["fonts"].setdefault("fallback_bold", "/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    b.setdefault("logo_lockup_png", "")   # colour logo on light bg (end card)
    b.setdefault("logo_cream_png", "")    # cream/white logo for dark thumbnails
    return b

def font(brand, size, weight="Demi"):
    """Pick a named weight from the brand's variable .ttc, else a bold fallback."""
    from PIL import ImageFont
    fam = brand["fonts"]["family_ttc"]
    for i in range(16):
        try:
            f = ImageFont.truetype(fam, size, index=i)
            nm = " ".join(f.getname()).lower()
            if weight.lower() in nm and "italic" not in nm:
                return f
        except Exception:
            break
    return ImageFont.truetype(brand["fonts"]["fallback_bold"], size)
