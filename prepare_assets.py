#!/usr/bin/env python3
"""
Prepare Gym Boo brand assets from the source logo.

Takes the stacked source logo (dark charcoal + orange artwork on a white background)
and produces transparent, trimmed PNGs — including a horizontal lockup, since the
source lockup is stacked and won't sit in a nav bar. Also subsets the IBM Plex faces
the page uses down to the glyphs it actually needs.

Outputs assets/*.png plus the base64 payloads in .build/ that build.py inlines.
Run this only if the logo or the page's font roster changes; build.py is enough
for copy edits.

Requires: pillow, numpy, fonttools[woff]
"""
import base64
import json
import pathlib

import numpy as np
from PIL import Image
from fontTools import subset

ROOT = pathlib.Path(__file__).parent
SRC = ROOT / "de461fb6-803f-430f-a6a0-19fd08d41921.png"
ASSETS = ROOT / "assets"
BUILD = ROOT / ".build"

CHARCOAL = (31, 34, 39)     # #1F2227 — logo's cool near-black
ORANGE = (248, 106, 16)     # #F86A10 — logo's orange
WHITE = (255, 255, 255)

# component boxes within the source artwork, measured from the white background
MARK = (410, 342, 844, 620)
WORDMARK = (170, 681, 1088, 795)

PLEX = pathlib.Path("/usr/share/fonts/truetype/ibm-plex")
LATIN = ("U+0020-007E,U+00A0,U+00D7,U+2010-2015,U+2018-201D,U+2022,U+2026,"
         "U+2032,U+20B9,U+2190-2193,U+2713,U+2717,U+25CF,U+00B7,U+2009,U+202F,U+FEFF")
DEVA = "U+0900-097F,U+200C,U+200D,U+0020,U+2013,U+2014"
FACES = {
    "cond-bold": ("IBMPlexSansCondensed-Bold.ttf", LATIN),
    "sans-reg":  ("IBMPlexSans-Regular.ttf", LATIN),
    "sans-semi": ("IBMPlexSans-SemiBold.ttf", LATIN),
    "mono-med":  ("IBMPlexMono-Medium.ttf", LATIN),
    "deva-reg":  ("IBMPlexSansDevanagari-Regular.ttf", DEVA),
    "deva-semi": ("IBMPlexSansDevanagari-SemiBold.ttf", DEVA),
}
# Devanagari needs its shaping tables kept or conjuncts break
LAYOUT = ("kern,liga,calt,rlig,locl,akhn,rphf,blwf,half,pstf,vatu,pres,abvs,"
          "blws,psts,haln,nukt,ccmp,init,abvf")


def cut(box, dark):
    """Crop a component and lift it off the white background.

    Alpha comes from each pixel's distance from white; the colour is then
    unpremultiplied and snapped back to the two brand inks, so anti-aliased edges
    stay clean instead of carrying a white fringe onto dark backgrounds.
    """
    rgb = np.asarray(Image.open(SRC).convert("RGB").crop(box), dtype=np.float32)
    alpha = 255.0 - rgb.min(axis=2)
    k = np.clip(alpha / 255.0, 1e-6, 1.0)[..., None]
    flat = np.clip((rgb - 255.0 * (1.0 - k)) / k, 0, 255)
    is_orange = (flat[..., 0] > 140) & (flat[..., 0] - flat[..., 2] > 60)
    ink = np.zeros(rgb.shape, np.uint8)
    ink[is_orange] = ORANGE
    ink[~is_orange] = dark
    img = Image.fromarray(np.dstack([ink, np.clip(alpha, 0, 255).astype(np.uint8)]), "RGBA")
    return img.crop(img.getbbox())


def lockup(dark, height=132):
    """Horizontal mark + wordmark lockup, optically balanced."""
    mark = cut(MARK, dark)
    word = cut(WORDMARK, dark)
    mark = mark.resize((round(mark.width * height / mark.height), height), Image.LANCZOS)
    wh = round(height * 0.50)
    word = word.resize((round(word.width * wh / word.height), wh), Image.LANCZOS)
    gap = round(height * 0.30)
    canvas = Image.new("RGBA", (mark.width + gap + word.width, height), (0, 0, 0, 0))
    canvas.paste(mark, (0, 0), mark)
    canvas.paste(word, (mark.width + gap, (height - wh) // 2 + 1), word)
    return canvas


def build_logos():
    ASSETS.mkdir(exist_ok=True)
    lockup(CHARCOAL).save(ASSETS / "logo-lockup.png")
    lockup(WHITE).save(ASSETS / "logo-lockup-light.png")

    for name, dark in [("logo-mark.png", CHARCOAL), ("logo-mark-light.png", WHITE)]:
        m = cut(MARK, dark)
        m.thumbnail((176, 176), Image.LANCZOS)
        m.save(ASSETS / name)

    ico = cut(MARK, CHARCOAL)
    ico.thumbnail((64, 64), Image.LANCZOS)
    ico.save(ASSETS / "favicon.png")

    payload = {}
    for name in ("logo-lockup", "logo-lockup-light", "logo-mark", "logo-mark-light"):
        payload[name] = base64.b64encode((ASSETS / (name + ".png")).read_bytes()).decode()
        print("%-20s %6.1f KB b64" % (name, len(payload[name]) / 1024))
    (BUILD / "logos.json").write_text(json.dumps(payload))


def build_fonts():
    payload = {}
    for key, (filename, unicodes) in FACES.items():
        src = PLEX / filename
        if not src.exists():
            raise SystemExit("missing font: %s — install fonts-ibm-plex" % src)
        dst = BUILD / (key + ".woff2")
        subset.main([
            str(src), "--unicodes=" + unicodes, "--flavor=woff2",
            "--output-file=" + str(dst), "--layout-features=" + LAYOUT,
            "--no-hinting", "--desubroutinize", "--drop-tables+=DSIG",
        ])
        payload[key] = base64.b64encode(dst.read_bytes()).decode()
        print("%-11s %6.1f KB b64" % (key, len(payload[key]) / 1024))
    (BUILD / "fonts.json").write_text(json.dumps(payload))


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    build_logos()
    build_fonts()
    print("\nassets ready — now run build.py")
