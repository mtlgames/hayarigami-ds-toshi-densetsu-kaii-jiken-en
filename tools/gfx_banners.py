#!/usr/bin/env python3
"""Group banners: the Deduction Logic headlines (tex51xx-58xx), the result screen (tex0008), the chapter ends
(tex0010-0017), the typed case-file title strips (tex5100-5800) and the exorcist's title card (tex5909).

    python -X utf8 tools/gfx_banners.py
"""
import itertools
import struct
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402

FACE = str(gfxkit.ROOT / "fonts" / "OldStandard-Bold.ttf")
BRUSH = str(gfxkit.ROOT / "fonts" / "CaveatBrush.ttf")

HEADLINES = {
    "tex5107": "The Truth of the Accusation", "tex5108": "Examining Nao Hayashi's Story",
    "tex5109": "Miyuki Kawahara's True Aim", "tex5302": "What to Do with the Paper",
    "tex5303": "The Case and the Blood", "tex5304": "The Case and Kokkuri-san",
    "tex5305": "The Investigation from Here", "tex5306": "The Crucial Question", "tex5402": "What to Ask Domyoji",
    "tex5403": "The Existence of Oni", "tex5404": "Which Way to Go?", "tex5405": "Profiling the Culprit",
    "tex5406": "Traces on the Evidence", "tex5407": "What Feels Wrong", "tex5408": "Is the Mother the Culprit?",
    "tex5409": "The Motive for the Kidnapping", "tex5410": "The Secret of the Pomegranate",
    "tex5503": "The Case 40 Years Ago", "tex5504": "Find the Science Room", "tex5505": "The Truth About the Two",
    "tex5506": "Find a Way Out!", "tex5507": "Who Is the Culprit?", "tex5508": "What Is the Motive?",
    "tex5509": "Find a Way Out! II", "tex5510": "About Mr. Kosugi", "tex5511": "Find That Way Out!",
    "tex5602": "The Nature of the Haunting", "tex5703": "Ms. Kyoko's Attitude", "tex5704": "The Rules of Satoru-kun",
    "tex5705": "This Phone Number Is...", "tex5706": "Taino's Motive", "tex5707": "Atsuko's Missing Hour",
    "tex5708": "The Secret of the Handout", "tex5709": "Whose Phone Number?", "tex5710": "Whose Gaze Is It?",
    "tex5803": "The Prank Graffiti", "tex5804": "A Baffling Event", "tex5805": "Clues in the Autopsy Report",
    "tex5806": "The Old Newspaper Article", "tex5807": "Where the Arm Went", "tex5808": "Clues in the Clipping",
    "tex5809": "Clues in Takada's Story", "tex5811": "The Old Article and Hisako", "tex5812": "What Is on the List",
}

CHAPTERS = {
    "tex0010": "Episode 0: Chain Mail", "tex0011": "Episode 1: Kokkuri-san", "tex0012": "Episode 2: Oni",
    "tex0013": "Finale: The Nameless Station", "tex0014": "Kirisaki: Satoru-kun", "tex0015": "Hitomi: Kashima Reiko",
    "tex0016": "Yuuka: Spirited Away", "tex0017": "Exorcist Ranko Indou",
}

CLASSES = ["S", "A", "B", "C", "D", "\u2013"]  # tex0008 cells 1-6
RATING, RED_AT = "Overall Rating", 8  # the red letter: the R of Rating

PHRASE = "Unofficial Metropolitan Police Case File"
# Per strip, the lines as the cells lay them out: each line is a list of (cells, text, align); a block is a run of
# cells that touch. The gap between two blocks of a line is the space between their texts.
STRIPS = {
    "tex5100": [[(range(0, 10), PHRASE, "right"), (range(11, 15), "Ta-4", "left")],
                [(range(15, 24), '"Chain Mail"', "center")]],
    "tex5300": [[(range(0, 10), PHRASE, "right"), (range(10, 15), "Ka-23", "left")],
                [(range(15, 23), '"Kokkuri-san"', "center")]],
    "tex5400": [[(range(0, 10), PHRASE, "right"), (range(10, 15), "A-11", "left")],
                [(range(15, 18), '"Oni"', "center")]],
    "tex5500": [[(range(0, 10), PHRASE, "right"), (range(10, 13), "Unregistered", "left")],
                [(range(13, 18), '"Spirited Away"', "center")],
                [(range(18, 21), "Subject", "right"), (range(21, 26), "Yuuka Mamiya", "left")]],
    "tex5600": [[(range(0, 10), PHRASE, "right"), (range(10, 15), "Na-13", "left")],
                [(range(15, 23), '"The Nameless Station"', "center")]],
    "tex5700": [[(range(0, 10), PHRASE, "right"), (range(10, 13), "Unregistered", "left")],
                [(range(13, 20), '"Satoru-kun"', "center")],
                [(range(20, 23), "Subject", "right"), (range(23, 27), "Suimei Kirisaki", "left")]],
    "tex5800": [[(range(0, 10), PHRASE, "right"), (range(10, 13), "Unregistered", "left")],
                [(range(13, 21), '"Kashima Reiko"', "center")],
                [(range(21, 24), "Subject", "right"), (range(24, 28), "Hitomi Shikibu", "left")]],
}

# glyphs fonts/narrow.txt does not have: 7 rows, as its capitals and digits
EXTRA = {
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"],
    "3": ["##.", "..#", "..#", ".#.", "..#", "..#", "##."],
    "4": ["..#.", ".##.", "#.#.", "#.#.", "####", "..#.", "..#."],
    '"': ["#.#", "#.#", "#.#", "...", "...", "...", "..."],
}


def line_mask(string, size):
    """(L mask of the line, height of its capitals). The mask's baseline is at row 24."""
    face = ImageFont.truetype(FACE, size)
    left, _, right, _ = face.getbbox(string, anchor="ls")
    im = Image.new("L", (right - left, 32), 0)
    ImageDraw.Draw(im).text((-left, 24), string, 255, face, "ls")
    return np.array(im), -face.getbbox("H", anchor="ls")[1]


def place(shape, mask, x, baseline):
    """The line mask on a canvas of the picture's shape, its left at x, its baseline at row `baseline`."""
    im = Image.new("L", (shape[1], shape[0]), 0)
    im.paste(Image.fromarray(mask), (x, baseline - 24))
    return np.array(im)


def grow(mask, n, round_=False):
    kind = cv2.MORPH_ELLIPSE if round_ else cv2.MORPH_RECT
    return cv2.dilate(mask, cv2.getStructuringElement(kind, (2 * n + 1, 2 * n + 1)))


def shift(mask, dx, dy):
    return cv2.warpAffine(mask, np.float32([[1, 0, dx], [0, 1, dy]]), (mask.shape[1], mask.shape[0]))


def ink(a, mask, colour, at=128):
    a[mask >= at] = (*colour, 255)


def original(name, cell=0):
    return np.array(gfxkit.open_cell(name, cell)[0])


def done(a, name, cell=0):
    gfxkit.save(Image.fromarray(a), "banners", name, cell)


def headlines():
    widest = 200  # the image's right margin is 4 px, edge and shadow take 3
    size = 14
    for name, string in HEADLINES.items():
        before = gfxkit.open_cell(name)[0]
        right = before.getchannel("A").getbbox()[2]
        mask, cap = line_mask(string, size)
        if mask.shape[1] > widest:
            mask = np.array(Image.fromarray(mask).resize((widest, mask.shape[0]), Image.LANCZOS))
        a = np.zeros((before.height, before.width, 4), np.uint8)
        baseline = 18
        m = place(a.shape[:2], mask, right - mask.shape[1] - 2, baseline)
        edge = grow(m, 1)
        ink(a, shift(edge, 1, 1), (8, 8, 8))
        ink(a, edge, (41, 32, 32), 100)
        for y in range(a.shape[0]):
            fill = (230, 230, 230) if y < baseline - cap * 0.45 else (213, 213, 213) if y < baseline - 2 else (172, 172, 172)
            a[y][m[y] >= 140] = (*fill, 255)
            a[y][(m[y] >= 70) & (m[y] < 140)] = (123, 123, 123, 255)
        done(a, name)


def ramp(name, cell, bright=200):
    """The original's glow: the commonest colour at each distance 1..6 px from the bright letters."""
    a = original(name, cell)
    solid = a[..., 3] > 0
    core = (solid & (a[..., :3].sum(2) >= 3 * bright)).astype(np.uint8)
    d = cv2.distanceTransform(1 - core, cv2.DIST_L2, 3)
    out = []
    for lo, hi in [(0, 1.2), (1.2, 2.2), (2.2, 3.2), (3.2, 4.5), (4.5, 6)]:
        colours, counts = np.unique(a[solid & (d > lo) & (d <= hi)][:, :3], axis=0, return_counts=True)
        out.append((hi, tuple(int(v) for v in colours[counts.argmax()])))
    return out


def glow(a, m, rings, fill):
    """Letters in `fill` with the original's glow. The ring next to a letter takes the second ring's darker colour, so
    the counters of small Latin letters stay open; half-covered pixels get the first ring's light one."""
    d = cv2.distanceTransform((m < 150).astype(np.uint8), cv2.DIST_L2, 3)
    low = 0
    for i, (hi, colour) in enumerate(rings):
        a[(d > low) & (d <= hi)] = (*(rings[1][1] if i == 0 else colour), 255)
        low = hi
    a[(m >= 110) & (m < 150)] = (*rings[0][1], 255)
    ink(a, m, fill, 150)


def spaced(string, size):
    """line_mask with the letters 1 px further apart: the glow needs the room."""
    face = ImageFont.truetype(FACE, size)
    width = sum(round(face.getlength(c)) + 1 for c in string) + 2
    im = Image.new("L", (width, 32), 0)
    d, x = ImageDraw.Draw(im), 1
    for c in string:
        d.text((x, 24), c, 255, face, "ls")
        x += round(face.getlength(c)) + 1
    used = im.getbbox()
    return np.array(im.crop((used[0], 0, used[2], 32)))


def chapters():
    for name, string in CHAPTERS.items():
        size = 16 if name == "tex0017" else 15  # at 15 px the c of "Exorcist" closes up into an e
        before = gfxkit.open_cell(name)[0]
        end = spaced("End", size)
        mask = spaced(string, size)
        if mask.shape[1] + end.shape[1] + 12 > 244:
            mask = line_mask(string, size)[0]  # the longest title keeps the font's own spacing
        gap = 12
        right = before.getchannel("A").getbbox()[2] - 4
        x = right - end.shape[1] - gap - mask.shape[1]
        if x < 4:
            raise ValueError(f"{string!r} is too wide")
        a = np.zeros((before.height, before.width, 4), np.uint8)
        m = np.maximum(place(a.shape[:2], mask, x, 17), place(a.shape[:2], end, right - end.shape[1], 17))
        glow(a, m, ramp(name, 0), (255, 255, 255))
        a[13:][m[13:] >= 128] = (238, 238, 238, 255)
        done(a, name)


def rating():
    a = original("tex0008", 0)
    a[:21] = 0  # the old lettering; the line under it stays
    mask, _ = line_mask(RATING, 16)
    x, baseline = max(62 - mask.shape[1] // 2, 3), 16
    m = place(a.shape[:2], mask, x, baseline)
    face = ImageFont.truetype(FACE, 16)
    lo, hi = x + round(face.getlength(RATING[:RED_AT])), x + round(face.getlength(RATING[:RED_AT + 1]))
    red = np.zeros_like(m)
    red[:, lo:hi] = m[:, lo:hi]
    edge = grow(m, 1)
    edge[21:] = 0
    ink(a, edge, (16, 16, 16), 100)
    ink(a, m, (246, 246, 246), 130)
    ink(a, (((m >= 60) & (m < 130)) * 255).astype(np.uint8), (131, 131, 131))
    ink(a, grow(red, 1) * (m < 60), (98, 0, 0), 100)
    ink(a, red, (238, 0, 0), 100)
    done(a, "tex0008", 0)


def classes():
    for cell, letter in enumerate(CLASSES, 1):
        big, _ = line_mask(letter, 28)
        word = spaced("Class", 16)
        total = big.shape[1] + 2 + word.shape[1]
        x = (80 - total) // 2
        a = np.zeros((32, 80, 4), np.uint8)
        dash = cell == 6
        m = np.maximum(place((32, 80), big, x, 25), place((32, 80), word, x + big.shape[1] + 2, 23))
        glow(a, m, ramp("tex0008", cell, 180 if cell == 5 else 200), (255, 255, 255))
        if not dash:
            tint = (246, 222, 222) if cell == 5 else (255, 246, 230)
            part = m.copy()
            part[:, :x + big.shape[1] + 1] = 0
            ink(a, part, tint)
        a[29:] = 0  # the grey line of the screen starts here: the glow cut notches into it
        done(a, "tex0008", cell)


def glyph(char):
    if char in EXTRA:
        return np.array([[c == "#" for c in row] for row in EXTRA[char]])
    return np.array(gfxkit.mask_of(char, "narrow")) > 0


def word_mask(string):
    """One line of the narrow font, 9 rows (capitals 0-6, descenders 7-8), letters 1 px apart."""
    parts = []
    for char in string:
        g = np.zeros((9, 3), bool)
        if char != " ":
            shape = glyph(char)
            g = np.zeros((9, shape.shape[1]), bool)
            g[:shape.shape[0]] = shape
        parts += [g, np.zeros((9, 1), bool)]
    return np.hstack(parts[:-1])


def origins(name):
    """Where each cell of a strip stands on the screen (from the centre), None for an empty cell."""
    s = gfxkit.sheet(name)
    ncer = s.sec[b"RECN"]
    count, attr, off, _ = struct.unpack_from("<HHII", ncer, 0x18)
    base, stride = 0x18 + off, 16 if attr & 1 else 8
    out = []
    for i in range(count):
        n, _, first = struct.unpack_from("<HHI", ncer, base + i * stride)
        spots = []
        for k in range(n):
            a0, a1, _ = struct.unpack_from("<HHH", ncer, base + count * stride + first + 6 * k)
            if a0 >> 14 != 3:
                spots.append(((a1 & 0x1FF ^ 0x100) - 0x100, (a0 & 0xFF ^ 0x80) - 0x80))
        out.append((min(x for x, _ in spots), min(y for _, y in spots)) if spots else None)
    return out


def strips():
    for name, lines in STRIPS.items():
        where = origins(name)
        wides = [original(name, k).shape[1] for k in range(len(where))]  # 16, a few brackets 8 or 12
        cells = {}
        for line in lines:
            for block, string, align in line:
                shown_by = [k for k in block if where[k]]
                y = where[block[0]][1]
                left = min(where[k][0] for k in shown_by)
                right = max(where[k][0] + wides[k] for k in shown_by)
                word = word_mask(string)
                wide = word.shape[1] + 1  # the shadow
                if wide > right - left:
                    raise ValueError(f"{name}: {string!r} is {wide} px, its cells {right - left}")
                x = {"left": left, "right": right - wide, "center": left + (right - left - wide) // 2}[align]
                m = np.zeros((16, right - left), np.uint8)
                m[4:13, x - left:x - left + word.shape[1]] = word * 255
                canvas = np.zeros((16, right - left, 4), np.uint8)
                ink(canvas, np.maximum.reduce([shift(m, 1, 0), shift(m, 0, 1), shift(m, 1, 1)]), (57, 57, 57))
                ink(canvas, m, (222, 222, 222))
                canvas[9:][m[9:] > 0] = (197, 197, 197, 255)
                taken = 0  # columns an earlier cell of the block already shows
                for k in block:
                    if not where[k]:
                        continue
                    assert where[k][1] == y
                    at = where[k][0] - left
                    part = np.zeros((16, wides[k], 4), np.uint8)
                    start = max(taken - at, 0)
                    part[:, start:] = canvas[:, at + start:at + wides[k]]
                    taken = at + wides[k]
                    cells[k] = part
                # nothing may fall between two cells
                shown = np.zeros(right - left, bool)
                for k in shown_by:
                    shown[where[k][0] - left:where[k][0] - left + wides[k]] = True
                if canvas[:, ~shown, 3].any():
                    raise ValueError(f"{name}: {string!r} has ink between its cells")
        for k, part in sorted(cells.items()):
            done(part, name, k)


def brush(string, size, track=0):
    face = ImageFont.truetype(BRUSH, size)
    steps = [round(face.getlength(c)) + track for c in string]
    im = Image.new("L", (sum(steps) + size, 2 * size), 0)
    d, x = ImageDraw.Draw(im), size // 4
    for c, step in zip(string, steps):
        d.text((x, size + size // 4), c, 255, face, "ls")
        x += step
    used = im.getbbox()
    return im.crop((used[0], 0, used[2], 2 * size))


def title_setup():
    """Per cell of tex5909: (where its sprites reach on the screen, its corner there, the same in the cell)."""
    where = origins("tex5909")
    cells = []
    for k in range(7):
        h, w = original("tex5909", k).shape[:2]
        covered = np.zeros((h, w), bool)
        for x, y in gfxkit.sheet("tex5909").cells[k][1]:
            covered[y, x] = True
        screen = np.zeros((192, 256), bool)
        ox, oy = where[k][0] + 128, where[k][1] + 96
        screen[oy:oy + h, ox:ox + w] = covered
        cells.append((screen, ox, oy, covered))
    return cells


def arrange(cells, first, words, track):
    """The brush size, baseline, split and x positions that keep every chunk on its own cell's sprites, weighing a
    larger size against uneven letter spacing. words: per word, the ways to cut it into chunks. track: the extra
    space between letters, wide enough to hide the holes between the cells' sprites."""
    best = None
    for size in range(48, 27, -2):
        for split in itertools.product(*words):
            chunks = [(string, w) for w, word in enumerate(split) for string in word]
            masks = [np.array(brush(string, size, track)) for string, _ in chunks]
            for baseline in range(40, 180, 2):
                top = baseline - size - size // 4
                states = {None: (0, [])}  # right edge of the last chunk -> (cost, placed)
                for i, ((string, word), mask) in enumerate(zip(chunks, masks)):
                    ys, xs = np.nonzero(mask >= 128)
                    ys = ys + top
                    reached = {}
                    if ys.min() >= 0 and ys.max() < 192:
                        for x in range(-xs.min(), 256 - xs.max()):
                            if not cells[first + i][0][ys, xs + x].all():
                                continue
                            for end, (cost, placed) in states.items():
                                if end is not None:
                                    gap = x + xs.min() - end
                                    ideal = track + 2 if chunks[i - 1][1] == word else track + 16
                                    if not 1 <= gap <= ideal + 6:
                                        continue
                                    cost += (gap - ideal) ** 2
                                right = x + xs.max() + 1
                                if right not in reached or cost < reached[right][0]:
                                    reached[right] = (cost, placed + [(string, x, mask)])
                    states = reached
                    if not states:
                        break
                for cost, placed in states.values():
                    score = cost - 5 * size
                    if len(placed) == len(chunks) and (best is None or score < best[0]):
                        best = (score, size, top, placed)
    if best is None:
        raise ValueError(f"tex5909: no room for {words}")
    return best[1:]


def title_card():
    """Black brush words on white patches, a few letters a cell; the cells stand where the Japanese did."""
    cells = title_setup()
    rows = [  # (first cell, per word the ways to cut it, extra letter spacing)
        (0, [[("Exo", "rc", "ist"), ("Ex", "orc", "ist"), ("Ex", "or", "cist"), ("Exo", "rci", "st")]], 2),
        # the name's cells stand further apart: tracked wider, so the holes read as letter spacing
        (3, [[("Ran", "ko"), ("Ra", "nko"), ("R", "anko")], [("In", "dou"), ("Ind", "ou"), ("I", "ndou")]], 4),
    ]
    for first, words, track in rows:
        size, top, placed = arrange(cells, first, words, track)
        for cell, (_, x, mask) in enumerate(placed, first):
            screen = Image.new("L", (256, 192), 0)
            screen.paste(Image.fromarray(mask), (int(x), top))
            title_cell(cells[cell], cell, np.array(screen))
        print(f"tex5909: {[string for string, _, _ in placed]} at {size} px")


def title_cell(where, cell, screen):
    """Black ink on white patches, as the original: the part of the screen mask this cell shows."""
    _, ox, oy, covered = where
    h, w = covered.shape
    m = np.array(Image.fromarray(screen).crop((ox, oy, ox + w, oy + h)))
    near = grow(m, 2, True) >= 100
    a = np.zeros((h, w, 4), np.uint8)
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            if near[ty:ty + 8, tx:tx + 8].any():
                a[ty:ty + 8, tx:tx + 8][covered[ty:ty + 8, tx:tx + 8]] = (238, 238, 238, 255)
    grey = (238 * (255 - m.astype(int)) // 255).astype(np.uint8)
    inked = covered & (m > 20)
    a[inked] = np.dstack([grey, grey, grey, np.full_like(grey, 255)])[inked]
    done(a, "tex5909", cell)


def main():
    headlines()
    rating()
    classes()
    chapters()
    strips()
    title_card()
    print("banners drawn")


if __name__ == "__main__":
    main()
