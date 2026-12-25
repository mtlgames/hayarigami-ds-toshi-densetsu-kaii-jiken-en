#!/usr/bin/env python3
"""Draw the signs inside scene art (hospital, school, bus stop, funeral and door signs, lamp, graffiti, book, haiku).

    python -X utf8 tools/gfx_places.py [NAME[.CELL] ..]     -> gfx/out/places/NAME.K.png

Uses the eraser and the four-corner lettering of tools/gfx_writings.py. Unreadable small print stays as it is."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402
from gfx_writings import HAND, PRINT, S, canvas, cover, ink, lift, orig, polygon, rot_quad, write  # noqa: E402


def save(a, name, cell=0):
    gfxkit.save(Image.fromarray(a), "places", name, cell)


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---------------------------------------------------------------- repainting a plain surface
def grain(n, sigma, seed=3):
    """Grey noise for n pixels, one value a pixel."""
    return np.random.default_rng(seed).normal(0, sigma, (n, 1))


def paint(a, mask, colour, sigma=2.0):
    a[..., :3][mask] = np.clip(np.array(colour, float) + grain(int(mask.sum()), sigma), 0, 255).astype(np.uint8)


def rows_from(a, x0, x1, y0, y1, columns, sigma=2.0):
    """Repaint a level plate row by row from its clean columns, so that its edges run on unbroken."""
    for y in range(y0, y1):
        colour = np.median(a[y, columns, :3].astype(float), axis=0)
        a[y, x0:x1, :3] = np.clip(colour + grain(x1 - x0, sigma, y), 0, 255).astype(np.uint8)


def smooth(a, mask, keep, sigma=1.5):
    """Repaint a plain panel with a quadratic shading fitted to its own ground. keep: (low, high) percentiles of
    brightness that are ground rather than lettering."""
    ys, xs = np.nonzero(mask)
    rgb = a[ys, xs, :3].astype(float)
    lum = rgb.sum(1)
    used = (lum >= np.percentile(lum, keep[0])) & (lum <= np.percentile(lum, keep[1]))
    u, v = (xs - xs.mean()) / 32, (ys - ys.mean()) / 32
    terms = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], 1)
    for _ in range(3):  # drop what the fit misses: edges of strokes
        weights = np.linalg.lstsq(terms[used], rgb[used], rcond=None)[0]
        miss = np.abs(terms @ weights - rgb).sum(1)
        used = miss <= max(np.percentile(miss[used], 85), 12)
    paint(a, mask, terms @ weights, sigma)


# 5 px capitals, for the places where no font is small enough
TINY = {"M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"], "K": ["#.#", "#.#", "##.", "#.#", "#.#"],
        "o": ["...", "###", "#.#", "#.#", "###"], "u": ["...", "#.#", "#.#", "#.#", "###"],
        "n": ["...", "##.", "#.#", "#.#", "#.#"], "t": [".#.", "###", ".#.", ".#.", ".##"],
        "i": ["#", ".", "#", "#", "#"], "a": ["...", "##.", ".##", "#.#", "###"],
        "m": [".....", "##.#.", "#.#.#", "#.#.#", "#.#.#"], "e": ["...", ".#.", "#.#", "##.", ".##"],
        "U": ["#.#", "#.#", "#.#", "#.#", "###"], "v": ["...", "#.#", "#.#", "#.#", ".#."],
        ".": [".", ".", ".", ".", "#"], " ": [".."] * 5, "H": ["#.#", "#.#", "###", "#.#", "#.#"],
        "s": ["...", ".##", "##.", "..#", "##."], "p": ["...", "##.", "#.#", "##.", "#.."],
        "l": ["#", "#", "#", "#", "#"], "r": ["..", "##", "#.", "#.", "#."], "y": ["...", "#.#", "#.#", ".#.", "#.."]}


def tiny(word):
    parts = []
    for char in word:
        parts += [np.array([[c == "#" for c in row] for row in TINY[char]]), np.zeros((5, 1), bool)]
    return np.hstack(parts[:-1])


def stamp(a, mask, x, y, colour):
    """Set the pixels of a boolean mask placed at (x, y)."""
    h, w = mask.shape
    a[y:y + h, x:x + w, :3][mask] = np.clip(colour, 0, 255).astype(np.uint8)


def set_lines(size, lines, points):
    """A canvas like gfx_writings.canvas for lines too long for their sign: every letter is condensed but the m, which
    would otherwise read as an n. lines: (text, centre x, centre y, width) in picture pixels."""
    face = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / PRINT), int(round(points * S)))
    im = Image.new("L", (int(size[0] * S), int(size[1] * S)), 0)
    top, bottom = face.getbbox("Hl", anchor="lm")[1], face.getbbox("gpy", anchor="lm")[3]
    for text, x, y, width in lines:
        advance = [face.getlength(char) for char in text]
        natural = sum(advance)
        kept = sum(w for c, w in zip(text, advance) if c == "m")
        narrow = min(1.0, (width * S - kept * 0.95) / (natural - kept))
        scales = [0.95 if c == "m" and narrow < 0.95 else narrow for c in text]
        at = x * S - sum(w * k for w, k in zip(advance, scales)) / 2
        for char, w, k in zip(text, advance, scales):
            glyph = Image.new("L", (int(w) + 2 * S, bottom - top), 0)
            ImageDraw.Draw(glyph).text((S, -top), char, 255, face, "lm")
            glyph = glyph.resize((max(1, round(glyph.width * k)), glyph.height), Image.LANCZOS)
            im.paste(255, (round(at - S * k), int(y * S + top)), glyph)
            at += w * k
    return im


# ---------------------------------------------------------------- hospital, school, doors
# the dark fascia: (x, y of its upper edge, y of the underside) at two places, clean columns left and right of the
# lettering, the lettering's columns, and the middle of the English
HOSPITAL = {
    "bg0901": ((25, 85, 95.5), (70, 73, 86), range(22, 25), range(74, 81), (25, 73), 51.5),
    "bg1005": ((5, 82, 96), (70, 63.5, 83), range(2, 6), range(74, 82), (6, 73), 42),
    "bg1320": ((5, 89.5, 103), (70, 71, 92), range(0, 3), range(74, 84), (2, 73), 42),
}


def hospital(name):
    a = orig(name)
    (ax, at, ab), (bx, bt, bb), left, right, (x0, x1), centre = HOSPITAL[name]

    def edges(x):
        f = (x - ax) / (bx - ax)
        return at + (bt - at) * f, ab + (bb - ab) * f

    def sample(columns, v):
        found = []
        for x in columns:
            top, bottom = edges(x)
            found.append(a[int(round(top + v * (bottom - top))), x, :3].astype(float))
        return np.median(found, axis=0)

    source = a.copy()
    rng = np.random.default_rng(4)
    lx, rx = np.mean(left), np.mean(right)
    for x in range(x0, x1):
        top, bottom = edges(x)
        for y in range(int(round(top - 0.3)),int(np.floor(bottom - 0.3)) + 1):
            v = float(np.clip((y - top) / (bottom - top), 0.12, 0.88))
            f = (x - lx) / (rx - lx)
            colour = sample(left, v) * (1 - f) + sample(right, v) * f
            source[y, x, :3] = np.clip(colour + rng.normal(0, 2.2), 0, 255)
    a = source
    # pixel letters stepped along the slope stay sharp; bg0901's short fascia takes the 5 px ones
    if name == "bg0901":
        lines = [(tiny("University"), -6), (tiny("Hospital"), 0.8)]  # the full name is too long, no abbreviations
    else:
        lines = [(np.array(gfxkit.mask_of(word, "narrow")) > 0, up) for word, up in
                 (("Kamone University", -7.5), ("Hospital", 0.5))]
    c = np.zeros(a.shape[:2])
    for mask, up in lines:
        start = int(round(centre - mask.shape[1] / 2))
        used = np.flatnonzero(mask.any(axis=0))
        for glyph in np.split(used, np.flatnonzero(np.diff(used) > 1) + 1):  # each letter level, so none is bent
            x, w = start + glyph[0], len(glyph)
            y = int(round(sum(edges(x + (w - 1) / 2)) / 2 + up))
            part = c[y:y + len(mask), x:x + w]
            c[y:y + len(mask), x:x + w] = np.maximum(part, mask[:, glyph[0]:glyph[0] + w])
    ink(a, np.roll(c, 1, axis=0), (30, 30, 32), strength=0.7)  # the raised letters' shadow
    ink(a, c, (222, 220, 212), gain=1.0)
    save(a, name)


def school(name):
    a = orig(name)
    plate = [(95.5, 68.5), (157, 68.5), (157, 80), (95.5, 80)]
    inside = polygon(a, plate)
    rgb = a[..., :3][inside].astype(int)
    letters = rgb[rgb.sum(1) >= np.percentile(rgb.sum(1), 90)].mean(0)
    face = a[69:80, 96:154, :3].reshape(-1, 3).astype(int)
    ground = np.median(face[face.sum(1) <= np.percentile(face.sum(1), 45)], axis=0)
    paint(a, polygon(a, box(96, 68.6, 154.6, 80)), ground, 2.5)  # the whole face, inside the bronze frame
    c = cover(a, plate, set_lines((62, 12), [("Hanamine High School", 31, 6.3, 57)], 8.5))
    ink(a, c, tuple(np.clip(letters * 1.25, 0, 255)), gain=1.45)
    save(a, name)


def ward(name):
    a = orig(name)
    if name == "bg1311":  # the same sign, thirteen pixels further right and in the dark
        lift(a, box(233, 59, 256, 71), thresh=5, k=11)
        a[..., :3][60:70, 233:256] = np.clip(a[..., :3][60:70, 233:256].astype(int) + 14, 0, 255)  # the plate, to read on
        write(a, box(232, 59.5, 256, 70.5), (24, 11), [("Ward 2", 12, 5.5, 9, PRINT, "mm", 23)], (2, 2, 2),
              gain=1.5)
    else:
        rows_from(a, 220, 244, 62, 70, list(range(244, 255)))
        write(a, box(218, 60.5, 248, 71.5), (30, 11), [("Ward 2", 15, 5.5, 9, PRINT, "mm", 28)], 0.15, gain=1.45)
    save(a, name)


def archive_door():
    a = orig("bg4312", 1)
    rows_from(a, 163, 224, 73, 87, [159, 160, 161, 162, 224, 225, 226, 227])  # 室 ends at column 222
    write(a, box(160, 72, 228, 86), (68, 14),
          [("Police History", 34, 3.8, 7.5, PRINT, "mm", 66), ("Compilation Office", 34, 10.4, 7.5, PRINT, "mm", 66)],
          (6, 6, 8), gain=1.5)
    save(a, "bg4312", 1)
    a = orig("tex4904", 1)  # the same plate, its upper half above the picture
    rows_from(a, 162, 224, 1, 15, [199, 200, 201, 202, 203, 219, 220, 221, 222, 223, 224, 225])
    write(a, box(159, 0, 227, 14), (68, 14), [("Compilation Office", 34, 7, 9, PRINT, "mm", 66)], (2, 2, 3),
          gain=1.5)
    save(a, "tex4904", 1)


# ---------------------------------------------------------------- bus stop, funeral, vacant lot
def bus_stop(name):
    a = orig(name)
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    inside = (xx - 199.7) ** 2 + (yy - 45.5) ** 2 <= 12.8 ** 2  # within the round sign's rim
    band = inside & (yy >= 33) & (yy <= 41)
    plate = inside & (yy >= 42) & (yy <= 49)
    rgb = a[..., :3].astype(int)
    edge = rgb[41, 191:208]  # the band's one row without lettering
    face = rgb[plate]
    white = np.median(face[face.sum(1) >= np.percentile(face.sum(1), 65)], axis=0)
    dark = np.percentile(face, 3, axis=0)
    paint(a, band, np.median(edge, axis=0), 2.5)
    paint(a, plate, white, 3)
    stamp(a, tiny("Mount"), 190, 36, white * 1.2)
    name_mask = np.array(gfxkit.mask_of("Kohiko", "narrow")) > 0
    stamp(a, name_mask, 189, 43, dark * 0.8)
    save(a, name)


def funeral():
    a = orig("bg1702")
    rgb = a[..., :3].astype(int)
    foliage = (rgb[..., 1] - rgb[..., 0] > 12) | (rgb.sum(2) < 110)
    for x0, x1, y0, y1, at in ((5, 11, 23, 44, 6), (26, 31, 25, 42, 26)):  # the cards on the wreaths
        card = rgb[y0:y1, x0:x1].reshape(-1, 3)
        white = np.median(card[card.sum(1) >= np.percentile(card.sum(1), 60)], axis=0)
        mask = np.zeros(a.shape[:2], bool)
        for x in range(x0, x1):
            for y in range(y0, y1):
                if y >= 37 and foliage[y, x] and (rgb[y, x, 1] - rgb[y, x, 0] > 12 or y >= 42):
                    break  # the flowers stand in front of the card
                mask[y, x] = True
        paint(a, mask, white, 2)
        stamp(a, np.rot90(tiny("Kin"), -1), at, 28, np.array((34, 34, 40)))
    # the lanterns: columns, rows of the lettering, clean rows between the two characters, clean columns beside it
    for x0, x1, y0, y1, clean, beside in ((74, 85, 43, 69, (54, 57), (72, 74)),
                                          (186, 196, 43, 67, (53, 56), (183, 186))):
        side = a[:, beside[0]:beside[1], :3].astype(float).sum(2).mean(1)
        side = np.convolve(side, np.ones(5) / 5, "same")
        level = np.median(a[clean[0]:clean[1], x0:x1, :3].astype(float), axis=0)
        for y in range(y0, y1):
            colour = level * (side[y] / side[clean[0]:clean[1]].mean())
            a[y, x0:x1, :3] = np.clip(colour + grain(x1 - x0, 2, y), 0, 255).astype(np.uint8)
    for x, y in ((74, 43), (186, 43)):
        write(a, [(x + 9, y), (x + 9, y + 22), (x - 2, y + 22), (x - 2, y)], (21, 11),
              [("Wake", 10.5, 5.5, 10.5, HAND, "mm", 20)], 0.15, gain=1.45)
    save(a, "bg1702")


def vacant_lot():
    a = orig("bg1712")
    rgb = a[..., :3].astype(int)
    paint = (rgb[..., 0] - rgb[..., 2] > 35) & polygon(a, box(195, 105, 225, 128))
    board = np.median(rgb[polygon(a, box(197, 125, 222, 130))], axis=0)
    mask = cv2.dilate(paint.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    a[..., :3][mask] = np.clip(board + np.random.default_rng(2).normal(0, 4, (int(mask.sum()), 1)), 0, 255)
    write(a, box(196, 106, 225, 130), (29, 24),
          [("KEEP", 14.5, 7, 12, PRINT, "mm", 27), ("OUT", 14.5, 18, 12, PRINT, "mm", 27)], (200, 90, 40), gain=1.4)
    save(a, "bg1712")


# ---------------------------------------------------------------- lamp, graffiti, book
def lamp(name):
    a = orig(name)
    plate = [(96, 32), (158, 4), (162, 23), (97, 50)]
    rgb = a[..., :3][polygon(a, plate)].astype(int)
    letters = rgb[rgb.sum(1) >= np.percentile(rgb.sum(1), 93)].mean(0)
    face = polygon(a, [(95.8, 32.4), (151, 3.8), (158.8, 0.5), (160.2, 23.2), (95.8, 50.4)])
    smooth(a, face, (0, 65))  # inside the white border, which stays as it is
    write(a, [(96, 33), (158, 5), (161, 22), (98, 49)], (66, 17),
          [("IN SURGERY", 33, 8.5, 12, PRINT, "mm", 61)], tuple(letters), gain=1.4)
    save(a, name)


def graffiti():
    a = orig("tex4808")
    rgb = a[..., :3].astype(int)
    chalk = (rgb[..., 0] - rgb[..., 1] > 18) & polygon(a, box(2, 40, 74, 175))
    colour = np.median(rgb[chalk & (rgb[..., 0] - rgb[..., 1] > 50)], axis=0)
    mask = cv2.dilate(chalk.astype(np.uint8), np.ones((3, 3), np.uint8)) * 255
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), mask, 3, cv2.INPAINT_TELEA)
    lines = [("Do you", 38, 14, 21), ("need your", 35, 39, 21), ("right", 37, 66, 24), ("leg?", 34, 94, 27)]
    write(a, rot_quad(39, 105, 70, 114, -4), (70, 114),
          [(t, x, y, s, HAND, "mm", 68) for t, x, y, s in lines], tuple(np.clip(colour * 1.2, 0, 255)), gain=1.45)
    save(a, "tex4808")


def book():
    a = orig("tex4809")
    label = [(38, 130), (62.5, 90), (88, 98), (66, 138)]
    smooth(a, polygon(a, [(64, 92.6), (86.4, 98.6), (65.4, 136), (40.4, 129.2)]), (50, 100))  # between the rules
    write(a, label, (46, 26), [("Forensic", 23, 7.5, 12, PRINT, "mm", 42), ("Medicine", 23, 19, 12, PRINT, "mm", 42)],
          (15, 18, 22), gain=1.3)
    save(a, "tex4809")


# ---------------------------------------------------------------- the haiku, one column a picture
HAIKU = {  # picture: (line, centre of the column x, y, point size, longest length)
    "tex5918": ("The stone\u2019s reek\u2014", 14, 64, 19, 124),
    "tex5919": ("the summer grass red,", 14, 105, 19, 170),
    "tex5920": ("the dew hot", 14, 125, 19, 140),
    "tex5921": ("\u2014Matsuo Basho", 13, 122, 19, 130),
}


def haiku(name):
    a = orig(name)
    line, x, y, points, longest = HAIKU[name]
    key = a[0, 0].copy()
    drawn = a[..., :3].astype(int)
    drawn = drawn[np.abs(drawn - key[:3].astype(int)).sum(2) > 60]
    fill = drawn[drawn.sum(1) <= np.percentile(drawn.sum(1), 30)].mean(0)
    rim = drawn[(drawn.sum(1) > np.percentile(drawn.sum(1), 60)) & (drawn[:, 2] < 150)]
    edge = rim.mean(0) if len(rim) else fill
    face = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / HAND), points * S)
    space = S  # one picture pixel more between letters
    top, bottom = face.getbbox(line)[1], face.getbbox(line)[3]
    big = Image.new("L", (int(face.getlength(line) * 1.2) + space * len(line) + 4 * S,bottom - top + 2 * S), 0)
    at = 2 * S
    for char in line:
        wider = {"h": 1.3, "m": 1.25}.get(char, 1.0)  # at this size a narrow h reads as a k, an m as a w
        advance = face.getlength(char)
        if wider == 1.0:
            ImageDraw.Draw(big).text((at, S - top), char, 255, face)
        else:
            glyph = Image.new("L", (int(advance) + 2 * S, big.height), 0)
            ImageDraw.Draw(glyph).text((S, S - top), char, 255, face)
            glyph = glyph.resize((round(glyph.width * wider), glyph.height), Image.LANCZOS)
            big.paste(255, (round(at - S * wider), 0), glyph)
        at += advance * wider + space
    big = big.crop(big.getbbox())
    big = Image.fromarray(cv2.erode(np.array(big.crop((-S, -S, big.width + S, big.height + S))),
                                    np.ones((2, 2), np.uint8)))  # a lighter brush
    wide = min(longest, round(big.width / S))
    word = big.resize((wide, round(big.height / S)), Image.BOX).rotate(-90, expand=True)  # reads downwards
    mask = Image.new("L", (a.shape[1], a.shape[0]), 0)
    mask.paste(word, (x + 2 - word.width // 2, y - word.height // 2))
    cov = np.array(mask)
    core = cov > 105
    around = cv2.dilate(core.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8))
    outer = np.zeros_like(around)  # the rim goes round the letters only: a grey counter closes an o or a u
    contours = cv2.findContours(around, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    cv2.drawContours(outer, contours, -1, 1, cv2.FILLED)
    rimmed = around.astype(bool) & ~core
    holes = cv2.morphologyEx(outer, cv2.MORPH_ERODE, np.ones((3, 3), np.uint8)).astype(bool)
    a[:] = key
    a[rimmed & ~holes] = (*np.round(edge).astype(int), 255)
    a[core] = (*np.round(fill).astype(int), 255)
    save(a, name)


JOBS = {
    **{n: (lambda n=n: hospital(n)) for n in HOSPITAL},
    **{n: (lambda n=n: school(n)) for n in ("bg1312", "bg1313", "bg1343")},
    **{n: (lambda n=n: ward(n)) for n in ("bg1310", "bg1311")},
    **{n: (lambda n=n: bus_stop(n)) for n in ("bg1500", "bg1501")},
    **{n: (lambda n=n: lamp(n)) for n in ("tex4801", "tex4802")},
    **{n: (lambda n=n: haiku(n)) for n in HAIKU},
    "bg4312": archive_door, "bg1702": funeral, "bg1712": vacant_lot, "tex4808": graffiti, "tex4809": book,
}

if __name__ == "__main__":
    for job in sys.argv[1:] or JOBS:
        JOBS[job]()
    print(f"{len(sys.argv[1:] or JOBS)} jobs")
