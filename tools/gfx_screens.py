#!/usr/bin/env python3
"""Cells of the menus and boards where the sequel's picture did not hold up in this game's visual QA, drawn anew into
gfx/out/screens/ (gfx/out/sequel/ must not hold the same cell).

    python -X utf8 tools/gfx_screens.py

Two ways: RELAY keeps the sequel's lettering (its pictures are in gfx/src/) but lays it on this game's own background,
cleaned of the Japanese strokes only; the others are lettered here."""
import copy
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


VOLUME_ROWS, VOLUME_X = ((48, 64), (64, 78)), 55
# the edges of the book on the options screen's desk, as (x, y) to (x, y); the Japanese stood across them
EDGES = [((54, 96), (98, 75)), ((53, 97), (101, 134)), ((104, 134), (175, 97)), ((97, 76), (174, 96))]


def carry_edges(original, hole, clean):
    """Fill the holes beside EDGES along the edge's own direction, so that its lines run on unbroken."""
    height, width = hole.shape
    for y, x in zip(*np.nonzero(hole)):
        best = None
        for (x0, y0), (x1, y1) in EDGES:
            along = np.array((x1 - x0, y1 - y0), float)
            length = np.linalg.norm(along)
            along /= length
            t = np.dot((x - x0, y - y0), along)
            off = abs(along[0] * (y - y0) - along[1] * (x - x0))
            if -6 <= t <= length + 6 and off <= 7 and (best is None or off < best[0]):
                best = off, along
        if best is None:
            continue
        ends = []
        for way in (1, -1):
            for step in range(1, 48):
                u, v = (int(round(float(c))) for c in np.array((x, y)) + way * step * best[1])
                if not (0 <= u < width and 0 <= v < height):
                    break
                if not hole[v, u]:
                    ends.append((step, original[v, u].astype(float)))
                    break
        if len(ends) == 2:
            (s, p), (t, q) = ends
            clean[y, x] = np.round((p * t + q * s) / (s + t))
        elif ends:
            clean[y, x] = ends[0][1]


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
        noise = np.random.default_rng(3).integers(-4, 5, int((full > 0).sum()))[:, None]
        clean[full > 0] = np.clip(clean[full > 0].astype(int) + noise, 0, 255)
        words = np.array(Image.open(KEPT / f"{name}.{cell}.png").convert("RGB"))
        keep = np.zeros(a.shape[:2], np.uint8)
        for x0, y0, x1, y1 in rects:
            keep[y0:y1, x0:x1] = letters(words[y0:y1, x0:x1])
        if name == "bg5560":
            carry_edges(a[..., :3], full, clean)
            for y0, y1 in VOLUME_ROWS:  # the two volume labels start just after the cursor arrow
                band, ink = keep[y0:y1, 60:170].copy(), words[y0:y1, 60:170].copy()
                shift = 60 + int(np.nonzero(band.any(0))[0][0]) - VOLUME_X
                keep[y0:y1, 60:170] = 0
                keep[y0:y1, 60 - shift:170 - shift] |= band
                words[y0:y1, 60 - shift:170 - shift][band > 0] = ink[band > 0]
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
        # the face of "Prior", the same button, is clean right of its word
        clean = Image.open(gfx.ART / "sequel" / "logic003.1.png").convert("RGBA")
        picture, _ = gfxkit.open_cell("logic003", cell)
        for y in range(3, 16):
            for x in range(16, 40):
                picture.putpixel((x, y), clean.getpixel((38 + x % 2, y)))
        gfxkit.text(picture, "Zoom", (17, 4, 34, 11), WHITE, font="narrow")  # level with "Back" and "Mode"
        ImageDraw.Draw(picture).line((35, 7, 39, 7), fill=WHITE)
        if plus:
            ImageDraw.Draw(picture).line((37, 5, 37, 9), fill=WHITE)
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


SPLASH_RED = (123, 0, 0)
ROUND_DROPS = {3: [(47, 10, 7)], 7: [(67, 25, 3)], 9: [(20, 7, 6)]}  # cell: (centre x, centre y, radius)
CUT_EDGES = {7: [(11, 3, 20, 9), (55, 11, 61, 29)]}  # cell: boxes with what is left of a splash beside a kanji


def splashes():
    """The selected title entries: the sequel's lettering on this game's own blood splash, so that the round drops,
    the droplets and the gaps are those of the Japanese picture. Under the Japanese letters the splash is carried on
    only where red surrounds them."""
    for cell in (1, 3, 5, 7, 9):
        a = np.array(gfxkit.open_cell("tit001", cell)[0])
        opaque = a[..., 3] > 0
        red = opaque & (np.abs(a[..., :3].astype(int) - SPLASH_RED).sum(2) < 20)
        hole = cv2.dilate((opaque & ~red).astype(np.uint8), np.ones((3, 3), np.uint8))
        known = (red & (hole == 0)).astype(np.uint8) * 255
        filled = cv2.GaussianBlur(cv2.inpaint(known, hole, 3, cv2.INPAINT_TELEA), (3, 3), 0.8) >= 140
        words = np.array(Image.open(KEPT / f"tit001.{cell}.png").convert("RGBA"))
        letters = (words[..., 3] > 0) & (np.abs(words[..., :3].astype(int) - SPLASH_RED).sum(2) >= 20)
        # nor further than a little past the English word: what the Japanese hid elsewhere would stand out as a slab
        behind = cv2.dilate(letters.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
        blood = (red | ((hole > 0) & filled & behind)).astype(np.uint8)
        # a sliver that stood against a Japanese letter is the edge of what the letter hid, not a droplet
        count, parts, stats, _ = cv2.connectedComponentsWithStats(blood)
        for part in range(1, count):
            if stats[part, cv2.CC_STAT_AREA] < 10 and (hole[parts == part] > 0).any():
                blood[parts == part] = 0
        for x0, y0, x1, y1 in CUT_EDGES.get(cell, []):
            blood[y0:y1, x0:x1] = 0
        splash = Image.fromarray(blood * 255)
        for x, y, r in ROUND_DROPS.get(cell, []):  # a drop the Japanese glow cut into, whole again
            ImageDraw.Draw(splash).ellipse((x - r, y - r, x + r, y + r), fill=255)
        out = np.zeros_like(a)
        out[np.array(splash) > 0] = (*SPLASH_RED, 255)
        out[letters] = words[letters]
        yield "tit001", cell, Image.fromarray(out)


def unread_tag():
    """The sequel's "New" tag with the word 2 px further left, in the middle of the tag."""
    a = np.array(Image.open(KEPT / "select000.18.png").convert("RGBA"))
    ground = (148, 123, 74, 255)
    word = (a[..., 3] > 0) & (a[..., :3].min(2) > 200)
    a[word] = ground
    a[np.roll(word, -2, axis=1)] = (197, 197, 189, 255)  # the sprite's lightest, as in the Japanese
    yield "select000", 18, Image.fromarray(a)
    # cell 27 shows the same tiles (the assembled screen): carry the moved word into the sequel's picture of it
    sheet = gfxkit.sheet("select000")
    own = {spots[0][0]: xy for xy, spots in sheet.cells[18][1].items()}
    whole = Image.open(KEPT / "select000.27.png").convert("RGBA")
    drawn = copy.deepcopy(sheet)
    drawn.put(27, whole)  # what each sprite of the assembled screen holds with the sequel's picture in
    for xy, spots in sheet.cells[27][1].items():
        if not any(i in own for i, _ in spots):
            continue
        here = [tuple(int(v) for v in a[own[i][1], own[i][0]]) if i in own else drawn.now([(i, bank)])
                for i, bank in spots]  # the top sprite first
        whole.putpixel(xy, next((c for c in here if c[3]), here[0]))
    yield "select000", 27, whole


def main():
    out = gfx.ART / GROUP
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    for make in (relay, buttons, panel, modes, logic_label, verdict, scenario_select, splashes,
                 unread_tag):
        for name, cell, picture in make():
            gfxkit.save(picture, GROUP, name, cell)
            print(name, cell, end="; ")
    print()


if __name__ == "__main__":
    main()
