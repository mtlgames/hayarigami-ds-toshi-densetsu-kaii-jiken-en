#!/usr/bin/env python3
"""Draw the 200 database headers (g2d/oftx0001-0200): the English title of script/occult.tsv on the header's own paper.

    python -X utf8 tools/gfx_terms.py [N ..] [--out gfx/out/terms]

All headers share one sheet of paper with a rule: it is rebuilt from the places the lettering of each leaves free.
English needs no kana reading, so the strip under the rule stays empty. One letter is red, at the place of the red
character in the original."""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import build  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402

FONT = gfx.ROOT / "fonts" / "OldStandard-Bold.ttf"
TITLE = slice(11, 31)  # rows of the title, above the rule
READING = slice(35, 51)  # rows of the kana reading
BRACKET = (READING, slice(8, 24))
LEFT, WIDEST, BASE = 11, 234, 27


def titles():
    return {int(r["id"].split(":")[1]): r["en"] for r in extract.read("occult") if r["box"] == "occult_title"}


def paper(pictures):
    """The header without lettering: at each place the median of the headers that have none there."""
    stack = np.stack([p[..., :3] for p in pictures.values()]).astype(float)
    # paper is a flat grey brown: its colour is that of the right end, which few titles reach
    tone = np.median(stack[:, TITLE, 200:246].reshape(-1, 3), 0)
    for rows, first, last in ((TITLE, 8, 236), (READING, 11, 232)):
        part = stack[:, rows]
        far = (np.abs(part - tone).max(3) > 34).astype(np.uint8)
        far = np.stack([cv2.dilate(m, np.ones((5, 5), np.uint8)) for m in far]).astype(bool)
        far[:, :, :first] = far[:, :, last:] = False  # the worn edges are darker, and hardly a header has ink there
        part[far] = np.nan
    seen = (~np.isnan(stack[..., 0])).sum(0)
    stack[:, seen == 0] = 0
    out = np.nanmedian(stack, 0).astype(np.uint8)
    hole = (seen < 4).astype(np.uint8)
    # where every header has ink (the bracket before the reading) take paper from further right
    shade = cv2.blur(out[TITLE].astype(np.float32).mean(0)[None], (9, 1))[0]  # each column's tone, darker at the edges
    source = np.roll(out.astype(float), -150, 1) + shade - np.roll(shade, -150, 0)
    out[hole.astype(bool)] = source.clip(0, 255).astype(np.uint8)[hole.astype(bool)]
    # Every header's opening bracket stands at the same place and its dark edge is near the paper's tone, so neither
    # the median there nor the columns' tone above is paper: take paper from further right, at the tone between the
    # two sides of the bracket.
    rows, columns = BRACKET
    level = out[rows].astype(float).mean(0)  # per column and channel
    x = np.arange(columns.start, columns.stop)
    sides = [level[columns.start - 5:columns.start].mean(0), level[columns.stop:columns.stop + 5].mean(0)]
    wanted = np.stack([np.interp(x, (x[0] - 3, x[-1] + 3), (sides[0][c], sides[1][c])) for c in range(3)], 1)
    taken = out[rows, columns.start + 150:columns.stop + 150].astype(float)
    out[rows, columns] = (taken - taken.mean(0) + wanted).clip(0, 255).astype(np.uint8)
    hole[BRACKET] = 1
    return out, hole


def red_place(rgb):
    """Where along the title (0..1) the red character stands, None without one."""
    a = rgb[TITLE].astype(int)
    red = (a[..., 0] - a[..., 1] > 60) & (a[..., 1] < 80)
    bright = np.nonzero((a.min(2) > 165).any(0) | red.any(0))[0]
    columns = np.nonzero(red)[1]
    if len(columns) < 12:
        return None
    return float(np.median(columns) - bright.min()) / max(1, bright.max() - bright.min())


def letter(picture, text, place):
    """The title from the left margin: cream with a dark edge and a soft shadow, the letter at `place` red."""
    size = 19
    while True:
        face = ImageFont.truetype(str(FONT), size)
        width = face.getlength(text)
        if width <= WIDEST or size == 11:
            break
        size -= 1
    x, y = LEFT, BASE
    shadow = Image.new("L", picture.size, 0)
    ImageDraw.Draw(shadow).text((x + 1, y + 1), text, 255, face, "ls", stroke_width=1)
    shadow = shadow.filter(ImageFilter.GaussianBlur(1)).point(lambda v: min(v, 215))
    picture.paste((10, 8, 8), mask=shadow)
    draw = ImageDraw.Draw(picture)
    draw.text((x, y), text, (228, 222, 210), face, "ls", stroke_width=1, stroke_fill=(24, 20, 18))
    if place is not None:
        starts = [i for i, c in enumerate(text) if c.isalnum() and (i == 0 or not text[i - 1].isalnum() and
                                                                     text[i - 1] != "'")]
        words = [i for i in starts if text[i:].split(" ")[0].lower() not in ("the", "of", "a", "and", "by", "to", "on",
                                                                             "in", "from", "your", "me", "s")]
        at = min(words or starts, key=lambda i: abs(face.getlength(text[:i]) - place * width))
        draw.text((x + face.getlength(text[:at]), y), text[at], (200, 24, 22), face, "ls", stroke_width=1,
                  stroke_fill=(24, 20, 18))
        for i in (at - 1, at + 1):  # the red letter's edge must not eat its neighbours
            if 0 <= i < len(text):
                draw.text((x + face.getlength(text[:i]), y), text[i], (228, 222, 210), face, "ls")
    return picture


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("numbers", nargs="*", type=int)
    ap.add_argument("--out", type=Path, default=gfx.ART / "terms")
    a = ap.parse_args()
    image, text = build.Image(build.ROM.read_bytes()), titles()
    pictures = {n: np.array(gfx.load(image.files, f"oftx{n:04d}").picture(0)) for n in text}
    clean, hole = paper(pictures)
    # a header with artwork of its own would lose it here
    odd = [n for n, p in pictures.items()
           if np.abs(p[TITLE, 236:248, :3].astype(int) - clean[TITLE, 236:248]).mean() > 25]
    a.out.mkdir(parents=True, exist_ok=True)
    for n in a.numbers or sorted(text):
        out = pictures[n].copy()
        rows = slice(TITLE.start, READING.stop)
        out[rows, :, :3] = clean[rows]
        alpha = out[..., 3].copy()
        done = np.array(letter(Image.fromarray(out[..., :3]), text[n], red_place(pictures[n][..., :3])))
        done[31:35] = np.where((np.abs(done[31:35].astype(int) - out[31:35, :, :3]).max(2) > 90)[..., None],
                               done[31:35], out[31:35, :, :3])  # descenders cross the rule, their shadow does not
        out[..., :3] = done
        out[..., 3] = alpha
        Image.fromarray(out).save(a.out / f"oftx{n:04d}.0.png")
    print(f"{len(a.numbers or text)} headers -> {a.out}; {int(hole.sum())} pixels of paper borrowed; "
          f"different at the right end: {odd}")


if __name__ == "__main__":
    main()
