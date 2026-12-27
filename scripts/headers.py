#!/usr/bin/env python3
"""Optic-menu section titles: a selection pill with the title in BPreplay Bold, as outlines.

Dark mode: white pill, black text. Light mode: the palette turned over.
The font itself is not stored in this repo; run locally where BPreplay is installed:
    python3 scripts/headers.py /path/to/bpreplay_bold.otf
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

ROOT = Path(__file__).resolve().parent.parent
TITLES = {
    "desktops": "Desktops",
    "cpz": "CardputerZero apps",
    "demos": "Live demos",
    "more": "More apps",
    "hardware": "Hardware hacks",
    "toolbox": "Toolbox",
}
H, SIZE, PAD = 44, 24, 22


def outline(font, text, size):
    gs, cmap = font.getGlyphSet(), font.getBestCmap()
    upm = font["head"].unitsPerEm
    sc = size / upm
    pen = SVGPathPen(gs)
    x = 0
    for ch in text:
        name = cmap.get(ord(ch))
        if name is None:
            continue
        gs[name].draw(TransformPen(pen, (sc, 0, 0, -sc, x, 0)))
        x += gs[name].width * sc
    asc = font["OS/2"].sCapHeight * sc if font["OS/2"].sCapHeight else size * 0.7
    return pen.getCommands(), x, asc


def main(otf):
    font = TTFont(otf)
    out = ROOT / "media"
    for key, title in TITLES.items():
        d, w, cap = outline(font, title, SIZE)
        W = round(w + 2 * PAD)
        base = (H + cap) / 2
        for theme, (pill, ink) in {"dark": ("#FFFFFF", "#000000"), "light": ("#000000", "#FFFFFF")}.items():
            (out / f"h-{key}-{theme}.svg").write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
                f'<rect width="{W}" height="{H}" rx="{H / 2}" fill="{pill}"/>'
                f'<path transform="translate({PAD} {base:.2f})" fill="{ink}" d="{d}"/></svg>\n')
    print("wrote", len(TITLES) * 2, "titles")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/usr/local/share/fonts/optic/bpreplay_bold.otf")
