#!/usr/bin/env python3
"""
iconos.py: draws Vigía's icons (assets/icon.svg: a spyglass on a rounded tile), one for each
theme colour, the same drawing as Vigía for Windows (its tools/make_icons.py).

Copyright (C) 2026 Gabriel Castiglia. Licensed under the GNU GPL, version 2 only.
Date: December 14, 2026
SPDX-License-Identifier: GPL-2.0-only

    python3 scripts/iconos.py        (needs Google Chrome; sips is part of macOS)

The drawing uses #3FA9E6 for the tile and #9FD4F3 for the glass of the lens. For each theme
colour both are replaced (the glass becomes the tile mixed half with white) and the SVG is
drawn by Chrome in headless mode at 1024 px, then reduced by sips. Keys and colours are those
of Vigía for Windows.

Writes:
  icono/accents/<key>.png   one per theme colour, 512 px (the app's Dock icon for that colour)
  icono/icono-1024.png      the default (sky blue), for the app's icon and the manuals
"""

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TILE, GLASS = "#3FA9E6", "#9FD4F3"
PALETTE = [
    ("gold", "#C8961E"), ("purple", "#5B2A86"), ("sky", "#3FA9E6"), ("ember", "#E8602C"),
    ("red", "#C8102E"), ("yellow", "#F2B705"), ("green", "#1E9E4A"), ("teal", "#00897B"),
    ("blue", "#1F5FD1"), ("pink", "#D81B79"), ("black", "#1E1E20"), ("white", "#F7F7F5"),
]
DEFAULT = "sky"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def mix_white(hex_colour, amount):
    rgb = [int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * amount):02X}" for c in rgb)


def render(svg_text, out_png, work):
    """The SVG drawn by headless Chrome on a transparent page, 1024 x 1024."""
    page = work / "icon.html"
    page.write_text("<!doctype html><html><body style='margin:0;background:transparent'>"
                    + svg_text.replace('width="1024" height="1024"', 'width="1024" height="1024" style="display:block"')
                    + "</body></html>", encoding="utf-8")
    subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                    "--default-background-color=00000000", "--window-size=1024,1024",
                    "--force-device-scale-factor=1", f"--user-data-dir={work / 'profile'}",
                    f"--screenshot={out_png}", page.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    if not out_png.exists():
        sys.exit(f"Chrome did not write {out_png}")


def main():
    if not CHROME.exists():
        sys.exit("Google Chrome not found")
    svg = (ROOT / "assets" / "icon.svg").read_text(encoding="utf-8")
    if TILE not in svg or GLASS not in svg:
        sys.exit("assets/icon.svg does not use the tile and glass colours")
    out = ROOT / "icono" / "accents"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for key, colour in PALETTE:
            big = work / f"{key}.png"
            render(svg.replace(TILE, colour).replace(GLASS, mix_white(colour, 0.5)), big, work)
            subprocess.run(["sips", "-z", "512", "512", str(big), "--out", str(out / f"{key}.png")],
                           check=True, stdout=subprocess.DEVNULL)
            if key == DEFAULT:
                (ROOT / "icono" / "icono-1024.png").write_bytes(big.read_bytes())
            print(key, colour)


if __name__ == "__main__":
    main()
