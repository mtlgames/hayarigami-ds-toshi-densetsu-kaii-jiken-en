#!/usr/bin/env python3
"""Labelled contact sheets of work/gfx_survey/*.png (run ndsgfx.py first) for the graphics-text survey.

Each image is cropped to its content and fitted in a 256x128 cell, 4 cells a row, 40 a sheet.
Writes work/gfx_sheets/<group>_NN.png, group = the name's leading letters.
"""
import collections
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "work" / "gfx_survey"
OUT = ROOT / "work" / "gfx_sheets"
W, H, COLS, ROWS = 256, 128, 4, 10


def cell(path):
    img = Image.open(path).convert("RGBA")
    flat = Image.new("RGB", img.size, (255, 0, 255))
    flat.paste(img, mask=img.getchannel("A"))
    corner = Image.new("RGB", img.size, flat.getpixel((img.width - 1, img.height - 1)))
    box = ImageChops.difference(flat, corner).getbbox()
    if box:
        flat = flat.crop(box)
    flat.thumbnail((W, H - 12))
    out = Image.new("RGB", (W, H), (40, 40, 40))
    out.paste(flat, (0, 12))
    ImageDraw.Draw(out).text((2, 0), path.stem, fill=(255, 255, 0))
    return out


def main():
    groups = collections.defaultdict(list)
    for path in sorted(SRC.glob("*.png")):
        groups[re.match(r"[a-z]*", path.stem).group()].append(path)
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for group, paths in groups.items():
        for n in range(0, len(paths), COLS * ROWS):
            part = paths[n:n + COLS * ROWS]
            sheet = Image.new("RGB", (W * COLS, H * ((len(part) + COLS - 1) // COLS)), (0, 0, 0))
            for i, path in enumerate(part):
                sheet.paste(cell(path), (i % COLS * W, i // COLS * H))
            sheet.save(OUT / f"{group}_{n // (COLS * ROWS):02}.png")
            total += 1
    print(f"{total} sheets -> {OUT}")


if __name__ == "__main__":
    main()
