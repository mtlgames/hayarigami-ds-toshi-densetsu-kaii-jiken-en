#!/usr/bin/env python3
"""Cells of the menus and boards where the sequel's picture did not hold up in this game's visual QA, drawn anew into
gfx/out/screens/ (gfx/out/sequel/ must not hold the same cell).

    python -X utf8 tools/gfx_screens.py

Two ways: RELAY keeps the sequel's lettering (its pictures are in gfx/src/) but lays it on this game's own background,
cleaned of the Japanese strokes only; the others are lettered here."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
import gfxkit  # noqa: E402

GROUP = "screens"
KEPT = gfx.ROOT / "gfx" / "src"  # the sequel's pictures whose lettering is kept
WHITE = (255, 255, 255)


def orange(rgb):
    """Brush lettering: orange with a white rim."""
    r, g, b = (rgb[..., k].astype(int) for k in range(3))
    return (r > 165) & (g > 45)


def grey(rgb):
    """White or grey lettering on a dark picture."""
    return (rgb.max(2) > 88) & (rgb.max(2).astype(int) - rgb.min(2) < 34)


# picture: (what is lettering, how far its dark edge reaches in the original, rects of the Japanese)
RELAY = {
    ("save003", 0): (orange, 1, [(158, 8, 256, 52)]),
    ("save004", 0): (orange, 2,[(158, 0, 256, 66)]),
    ("bg5560", 0): (grey, 2, [(6, 2, 120, 26), (18, 26, 164, 82), (18, 84, 165, 106), (178, 84, 236, 106),
                              (18, 106, 180, 154), (200, 106, 228, 130)]),
}


def relay():
    for (name, cell), (letters, reach, rects) in RELAY.items():
        picture, _ = gfxkit.open_cell(name, cell)
        a = np.array(picture)
        full = np.zeros(a.shape[:2], np.uint8)
        for x0, y0, x1, y1 in rects:
            full[y0:y1, x0:x1] = letters(a[y0:y1, x0:x1, :3])
        full = cv2.dilate(full, np.ones((2 * reach + 1, 2 * reach + 1), np.uint8))
        if name == "save004":  # the Load screen shows the same desk where the second line of the Japanese stood
            desk = np.array(gfxkit.open_cell("save003", 0)[0])[..., :3]
            seen = (full > 0) & (desk.max(2).astype(int) - desk.min(2) < 24)
            seen[:46] = False
            a[seen, :3] = desk[seen]
            full[seen] = 0
        clean =cv2.inpaint(a[..., :3].copy(), full, 4, cv2.INPAINT_TELEA)
        noise = np.random.default_rng(3).integers(-4, 5, int(full.sum()))[:, None]
        clean[full > 0] = np.clip(clean[full > 0].astype(int) + noise, 0, 255)
        words = np.array(Image.open(KEPT / f"{name}.{cell}.png").convert("RGB"))
        keep = np.zeros(a.shape[:2], np.uint8)
        for x0, y0, x1, y1 in rects:
            keep[y0:y1, x0:x1] = letters(words[y0:y1, x0:x1])
        if letters is grey:  # the thin dark edge that sets the letters off belongs to them
            clean[cv2.dilate(keep, np.ones((3, 3), np.uint8)) > 0] = (8, 8, 8)
        clean[keep > 0] = words[keep > 0]
        a[..., :3] = clean
        yield name, cell, Image.fromarray(a)


def plain(picture, rect, ink, grow=1):
    """Give the lettering inside rect the ground of its own row: the commonest colour there, column parity apart
    (the button faces are dithered in two columns)."""
    a = np.array(picture)
    x0, y0, x1, y1 = rect
    marked = cv2.dilate(ink(a[y0:y1, x0:x1, :3]).astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8)) > 0
    for row in range(y1 - y0):
        for parity in (0, 1):
            columns = np.arange(x0 + parity, x1, 2)
            free = [tuple(int(v) for v in a[y0 + row, x]) for x in columns if not marked[row, x - x0]]
            if free:
                ground = max(set(free), key=free.count)
                for x in columns:
                    if marked[row, x - x0]:
                        a[y0 + row, x] = ground
    picture.paste(Image.fromarray(a))


def pale(rgb):
    """Grey and white strokes on a red or brown face."""
    return rgb[..., 2] > 62


def buttons():
    # 縮小 and 拡大: one line, because only the 24 x 16 px of the lettering sprite are these buttons' own
    for cell, plus in ((6, False), (7, True)):
        theirs = Image.open(KEPT / f"logic003.{cell}.png").convert("RGBA")  # its face is clean beside the letters
        picture, _ = gfxkit.open_cell("logic003", cell)
        for y in range(3, 16):
            for x in range(16, 40):
                picture.putpixel((x, y), theirs.getpixel((38 + x % 2, y)))
        gfxkit.text(picture, "Zoom", (17, 6, 34, 13), WHITE, font="narrow")
        ImageDraw.Draw(picture).line((35, 9, 39, 9), fill=WHITE)
        if plus:
            ImageDraw.Draw(picture).line((37, 7, 37, 11), fill=WHITE)
        yield "logic003", cell, picture

    picture, _ = gfxkit.open_cell("sina001", 26)  # "Answer" on the grey chip
    ImageDraw.Draw(picture).rectangle((3, 2, 28, 12), fill=(82, 74, 74, 255))
    gfxkit.text(picture, "Answer", (3, 5, 31, 12), (65, 57, 57), font="narrow")
    gfxkit.text(picture, "Answer", (2, 4, 30, 11), (197, 197, 189), font="narrow")
    yield "sina001", 26, picture

    picture = Image.open(KEPT / "sina001.4.png").convert("RGBA")  # one grey pixel of the Japanese was left
    dots = set()
    where = gfxkit.sheet("sina001").cells
    for y in range(6, 11):
        for x in range(63, 66):
            ground = picture.getpixel((58 + x % 2, y))
            if picture.getpixel((x, y)) != ground and picture.getpixel((x, y))[2] > 40:
                dots.add(where[4][1][x, y][0][0])
                picture.putpixel((x, y), ground)
    yield "sina001", 4, picture
    picture, _ = gfxkit.open_cell("sina001", 71)  # the volume bar has the same R, with the dots on nothing
    for spot, spots in where[71][1].items():
        if spots[0][0] in dots:
            picture.putpixel(spot, (0, 0, 0, 0))
    yield "sina001", 71, picture


# the shortcut panel: words, the row of their capitals
PANEL = [("Backlog", 16), ("Auto Play", 34), ("Next Choice", 52), ("Auto Skip", 70), ("Cancel", 88)]


def panel():
    """"Auto" is one sprite in both its lines, so the second word starts in the next sprite, at column 64."""
    picture, _ = gfxkit.open_cell("sina001", 8)
    for words, y in PANEL:
        plain(picture, (30, y - 5, 146, y + 13), pale)
        first, second = words.split(" ") if words.startswith("Auto") else (words, "")
        gfxkit.text(picture, first, (37, y, 146, y + 8), WHITE, align="left")
        if second:
            gfxkit.text(picture, second, (64, y, 146, y + 8), WHITE, align="left")
    yield "sina001", 8, picture


def modes():
    """The board's mode names, from the left edge; gfx.PLACED has put each word's sprites under it."""
    for cell, words in ((10, "Free Cursor Mode"), (11, "Keyword Slot Select Mode"), (12, "Keyword Select Mode"),
                        (13, "Guide Mode"), (14, "Keyword List")):
        picture, _ = gfxkit.open_cell("logic003", cell)
        picture.paste((0, 0, 0, 0), (0, 0, *picture.size))
        gfxkit.text(picture, words, (1, 4, picture.width, 11), WHITE, edge=(57, 0, 0), font="narrow", align="left")
        yield "logic003", cell, picture


def logic_label():
    """"Deduction Logic" in 48 px: the word space is real, "ti" and "Lo" stand closer instead."""
    picture, _ = gfxkit.open_cell("option000", 5)
    picture.paste((0, 0, 0, 0), (0, 0, *picture.size))
    whole = Image.new("L", picture.size)
    x, words = 0, "Deduction Logic"
    for i, char in enumerate(words):
        if char == " ":
            x += 2
            continue
        mask = gfxkit.mask_of(char, "narrow")
        whole.paste(255, (x, 0), mask)
        x += mask.width + (0 if words[i:i + 2] in ("ti", "Lo") else 1)
    if x - 1 > picture.width:
        raise ValueError(f"{x - 1} px in {picture.width}")
    gfxkit._blend(picture, WHITE, whole)
    yield "option000", 5, picture


def verdict():
    """否 beside the PASS stamp: the ring stays, the letters get the rim and the shade of the original."""
    picture, _ = gfxkit.open_cell("tex0034", 0)
    a = np.array(picture)
    y, x = np.mgrid[:64, :64]
    a[(x - 31.5) ** 2 + (y - 31.5) ** 2 < 25.5 ** 2] = a[32, 0]
    face = ImageFont.truetype(str(gfx.ROOT / "fonts" / "OldStandard-Bold.ttf"), 18)
    mask = Image.new("L", picture.size)
    ImageDraw.Draw(mask).text((32, 32), "FAIL", 255, face, "mm")
    mask = np.array(mask) >= 110
    rim = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))) > 0
    a[rim] = (255, 189, 238, 255)
    rows = np.nonzero(mask)[0]
    for row in range(int(rows.min()), int(rows.max()) + 1):
        t = (row - rows.min()) / (rows.max() - rows.min())
        a[row][mask[row]] = (*(round(p + (q - p) * t) for p, q in zip((106, 65, 98), (32, 8, 32))), 255)
    yield "tex0034", 0, Image.fromarray(a)


def scenario_select():
    """The title screen's entry: the sequel's picture two pixels further right, so that the S keeps its rim."""
    a = np.array(Image.open(KEPT / "tit001.11.png").convert("RGBA"))
    a = np.roll(a, 2, axis=1)  # its last five columns are empty
    bright = (a[:, 2, 3] > 0) & (a[:, 2, 0] > 90)
    a[bright, 1] = (75, 57, 51, 255)
    a[bright, 0] = (24, 8, 8, 255)
    a[(a[:, 2, 3] > 0) & ~bright, 1] = (24, 8, 8, 255)
    yield "tit001", 11, Image.fromarray(a)


def main():
    out = gfx.ART / GROUP
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    for make in (relay, buttons, panel, modes, logic_label, verdict, scenario_select):
        for name, cell, picture in make():
            gfxkit.save(picture, GROUP, name, cell)
            print(name, cell, end="; ")
    print()


if __name__ == "__main__":
    main()
