#!/usr/bin/env python3
"""
Render the Open Graph / social preview card — assets/og-image.png, 1200x630.

This one asset cannot be inlined the way the fonts and logos are: crawlers fetch
og:image over HTTP, so a data URI is not an option. It ships as a real file next
to index.html and must be reachable at <SITE_URL>/og-image.png.

Run this only if the logo, the price or the headline changes.

Requires: pillow
"""
import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent
PLEX = pathlib.Path("/usr/share/fonts/truetype/ibm-plex")

W, H = 1200, 630
BAND = (22, 25, 29)         # --band
BAND_TEXT = (243, 245, 247)  # --band-text
BAND_TEXT_2 = (152, 162, 173)
ACCENT = (248, 106, 16)      # --accent
BAND_LINE = (44, 51, 59)


def face(name, size):
    return ImageFont.truetype(str(PLEX / name), size)


def main():
    img = Image.new("RGB", (W, H), BAND)
    d = ImageDraw.Draw(img)

    # orange spine down the left edge — the same signal rule the page uses
    d.rectangle([0, 0, 14, H], fill=ACCENT)

    cond = face("IBMPlexSansCondensed-Bold.ttf", 78)
    cond_sm = face("IBMPlexSansCondensed-Bold.ttf", 40)
    mono = face("IBMPlexMono-Medium.ttf", 24)
    sans = face("IBMPlexSans-Regular.ttf", 26)

    x = 76
    # logo mark, top left
    mark = Image.open(ROOT / "assets" / "logo-mark-light.png").convert("RGBA")
    mark.thumbnail((92, 92), Image.LANCZOS)
    img.paste(mark, (x, 60), mark)
    d.text((x + mark.width + 22, 60 + mark.height // 2), "GYM BOO",
           font=cond_sm, fill=BAND_TEXT, anchor="lm")

    # headline
    d.text((x, 214), "Gym management", font=cond, fill=BAND_TEXT)
    d.text((x, 292), "software you own.", font=cond, fill=BAND_TEXT)

    # price line — the whole pitch in one row
    y = 402
    d.text((x, y), "₹3,999", font=face("IBMPlexSansCondensed-Bold.ttf", 56), fill=ACCENT)
    d.text((x + 196, y + 22), "once · lifetime licence", font=sans, fill=BAND_TEXT)
    d.text((x, y + 74), "₹1,000 a year for the server — at cost. Unlimited members.",
           font=sans, fill=BAND_TEXT_2)

    # footer rule + proof strip
    d.line([(x, 540), (W - 76, 540)], fill=BAND_LINE, width=1)
    d.text((x, 570), "100 GYMS SERVED", font=mono, fill=ACCENT)
    d.text((x + 250, 570), "NO HIDDEN CHARGES   ·   QR ATTENDANCE   ·   24×7 SUPPORT",
           font=mono, fill=BAND_TEXT_2)

    out = ROOT / "assets" / "og-image.png"
    img.save(out, optimize=True)
    print("assets/og-image.png  %5.1f KB  %dx%d" % (out.stat().st_size / 1024, W, H))


if __name__ == "__main__":
    main()
