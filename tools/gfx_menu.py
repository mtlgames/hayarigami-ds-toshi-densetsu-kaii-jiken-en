#!/usr/bin/env python3
"""Draw the menu cells the sequel does not provide (sina000, save000, select001, ofdb001, otomono002) and the main
menu's entries (sina001) into gfx/out/menu/. The rest of the group is finished in gfx/out/sequel/.

    python -X utf8 tools/gfx_menu.py

Adapted from the sequel's tools/gfx_menu.py (and gfx_screens.py for the scenario strips). Buttons are a lettering
sprite over an unlettered plate sprite: the Japanese comes off by painting the plate's own colours back into the
lettering sprite, and no ink leaves that sprite. Where cells share tiles only one of them is drawn; the assembled
screens are then rendered from the result and saved, so that every picture agrees."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
import gfxkit  # noqa: E402

GROUP = "menu"
WHITE = (246, 246, 246)
BUTTON_SHADOW = (90, 24, 16)
TITLE = "OldStandard-Bold.ttf"

# Buttons: image, cell, the lettering sprite's rect, words, font
BUTTONS = [
    ("save000", 25, (36, 5, 60, 21), "Back", "latin"),
    ("save000", 27, (28, 6, 100, 22), "Delete System", "latin"),  # the game then asks "Delete the system data?"
    ("ofdb001", 3, (26, 4, 50, 20), "Back", "latin"),
    ("ofdb001", 7, (24, 4, 56, 20), "Details", "latin"),
    ("otomono002", 11, (37, 5, 61, 21), "Back", "latin"),
    ("otomono002", 12, (32, 5, 64, 21), "Stop", "latin"),
    ("otomono002", 17, (46, 9, 86, 17), "Check All", "narrow"),
]

# Narrow-font glyphs the sheet lacks, and shorter descenders for the two-line label
EXTRA = {"1": [".#", "##", ".#", ".#", ".#", ".#", ".#", "..", ".."]}
SHORT = {"p": ["...", "...", "##.", "#.#", "#.#", "##.", "#..", "#..", "..."]}

# Main menu entries: sina001 cells 42-51, and again dim in 52-61. (words, first column): the cells of the right half
# start up to 2 px apart on screen.
LABELS = (("Save", 1), ("Load", 1), ("Delete Data", 1), ("Story Tree", 2), ("Deduction Logic", 1), ("Database", 3),
          ("Options", 1), ("Change Name", 3), ("Scenario Select", 1), ("Title Screen", 1))

# Save-slot chapter names
CHAPTERS = {10: "Intro", 11: "Episode 0", 12: "Episode 1", 13: "Episode 2", 14: "Final\nEpisode", 15: "Kagome",
            16: "Kogure", 17: "Yuuka", 18: "Epilogue", 19: "Hitomi", 20: "Scenario Select"}

# Scenario strips of select001, cell by cell: the lines of each
STRIPS = (("Episode 0", "Chain Mail"), ("Episode 1", "Kokkuri-san"), ("Episode 2", "Oni"),
          ("Final Episode", "The Nameless Station"), ("Kirisaki", "Satoru-kun"), ("Hitomi", "Kashima Reiko"),
          ("Yuuka", "Spirited Away"), ("Exorcist", "Ranko Indou"), ("Interludes",))

# Honeycomb numerals of sina000: cell -> (digit, top row). Cells 19-22 are 8 rows high, so all digits are 6 rows of
# ink in a 1 px rim.
NUMERALS = {18: ("0", 4), 19: ("1", 0), 20: ("2", 0), 21: ("3", 0), 22: ("4", 0), 23: ("5", 4), 24: ("6", 4),
            25: ("7", 4)}
DIGITS = {"0": [".###.", "##.##", "##.##", "##.##", "##.##", ".###."],
          "1": ["..##.", ".###.", "..##.", "..##.", "..##.", ".####"],
          "2": [".###.", "##.##", "...##", "..##.", ".##..", "#####"],
          "3": ["####.", "...##", ".###.", "...##", "...##", "####."],
          "4": ["...##", "..###", ".#.##", "#..##", "#####", "...##"],
          "5": ["#####", "##...", "####.", "...##", "...##", "####."],
          "6": [".###.", "##...", "####.", "##.##", "##.##", ".###."],
          "7": ["#####", "...##", "...##", "..##.", ".##..", ".##.."]}


def ink(picture, mask, at, colour, clip=None):
    """Paint the set pixels of mask with its top left at `at`, inside clip only."""
    cx0, cy0, cx1, cy1 = clip or (0, 0, *picture.size)
    for y, x in zip(*np.nonzero(np.array(mask) >= 128)):
        px, py = at[0] + int(x), at[1] + int(y)
        if cx0 <= px < min(cx1, picture.width) and cy0 <= py < min(cy1, picture.height):
            picture.putpixel((px, py), (*colour, 255))


def shadowed(picture, mask, at, fill, shadow, clip=None):
    ink(picture, mask, (at[0] + 1, at[1] + 1), shadow, clip)
    ink(picture, mask, at, fill, clip)


def fits(mask, width, what):
    if mask.width > width:
        raise ValueError(f"{what!r} is {mask.width} px wide, the space {width}")
    return mask


def unletter(picture, name, cell, rect):
    """Show the plate again wherever the lettering sprite covers it inside rect."""
    s = gfxkit.sheet(name)
    x0, y0, x1, y1 = rect
    for (x, y), spots in s.cells[cell][1].items():
        if x0 <= x < x1 and y0 <= y < y1 and len(spots) > 1 and s.shown(spots[:1])[3]:
            under = s.shown(spots[1:])
            if under[3]:
                picture.putpixel((x, y), under)


def buttons():
    for name, cell, rect, words, font in BUTTONS:
        picture, _ = gfxkit.open_cell(name, cell)
        unletter(picture, name, cell, rect)
        x0, y0, x1, y1 = rect
        mask = fits(gfxkit.mask_of(words, font), x1 - x0, words)
        top = y0 + (y1 - y0 - (8 if font == "latin" else 7)) // 2
        shadowed(picture, mask, (x0 + (x1 - x0 - mask.width) // 2, top), WHITE, BUTTON_SHADOW, rect)
        yield name, cell, picture


def narrow(word, short=False, space=4):
    """L mask of a word in fonts/narrow.txt, with the digit it lacks. short: descenders end on row 7. space: blank
    columns between words."""
    font = dict(gfxkit._pixel_font("narrow"))
    for extra in (EXTRA, SHORT if short else {}):
        font.update({c: np.array([[p == "#" for p in row] for row in rows]) for c, rows in extra.items()})
    out = np.zeros((9, 256), bool)
    x = 0
    for char in word:
        if char == " ":
            x += space - 1
            continue
        g = font[char]
        out[:, x:x + g.shape[1]] |= g
        x += g.shape[1] + 1
    return Image.fromarray(out[:, :x - 1].astype(np.uint8) * 255)


def labels():
    """The main menu's entries, bright and dim, from the left edge of their cells as in the original, so that the two
    columns line up. gfx.FEWER frees "Database" from the sprite it shared with "Delete Data"."""
    for first, fill, shadow in ((42, (255, 255, 255), (74, 49, 49)), (52, (139, 139, 139), (41, 24, 24))):
        for cell, (words, left) in enumerate(LABELS, first):
            picture, _ = gfxkit.open_cell("sina001", cell)
            picture.paste((0, 0, 0, 0), (0, 0, *picture.size))
            shadowed(picture, fits(narrow(words), picture.width - left - 1, words), (left, 4), fill, shadow)
            yield "sina001", cell, picture


def chapters():
    for cell, words in CHAPTERS.items():
        picture, _ = gfxkit.open_cell("save000", cell)
        picture.paste((0, 0, 0, 0), (0, 0, *picture.size))
        lines = words.split("\n")
        for word, top in zip(lines, [0, 8] if len(lines) == 2 else [4]):
            mask = fits(narrow(word, short=len(lines) == 2), picture.width, word)
            shadowed(picture, mask, ((picture.width - mask.width) // 2, top), (255, 255, 255), (98, 74, 74))
        yield "save000", cell, picture


def numerals():
    for cell, (digit, top) in NUMERALS.items():
        picture, _ = gfxkit.open_cell("sina000", cell)
        rim, fill = ((246, 57, 65), (65, 0, 0)) if cell == 18 else ((255, 255, 255), (65, 0, 0))
        picture.paste((0, 0, 0, 0), (0, 0, *picture.size))
        glyph = np.array([[c == "#" for c in row] for row in DIGITS[digit]])
        wide = np.zeros((8, 7), np.uint8)
        wide[1:7, 1:6] = glyph
        ink(picture, Image.fromarray(cv2.dilate(wide, np.ones((3, 3), np.uint8)) * 255), (5, top), rim)
        ink(picture, Image.fromarray(wide * 255), (5, top), fill)
        yield "sina000", cell, picture


def bridge(picture, rect):
    """Redo a rect of the list's header bar from the clean columns at its two sides, row by row."""
    x0, y0, x1, y1 = rect
    a = np.array(picture)
    t = ((np.arange(x0, x1) - x0 + 1) / (x1 - x0 + 1))[None, :, None]
    a[y0:y1, x0:x1] = np.round(a[y0:y1, x0 - 1:x0] * (1 - t) + a[y0:y1, x1:x1 + 1] * t).astype(np.uint8)
    picture.paste(Image.fromarray(a))


def footer(picture):
    rect = (128, 149, 244, 164)
    gfxkit.erase(picture, rect, mask=lambda rgb: rgb.min(2) > 60)
    gfxkit.text(picture, "X Button: Check", rect, fill=(255, 255, 255))


def table():
    picture, _ = gfxkit.open_cell("otomono002", 0)
    # clean rect (the kanji and their dark rim), box of the words
    for old, box, words in (((53, 30, 81, 43), (36, 30, 98, 43), "Name"),
                            ((143, 30, 196, 43), (128, 30, 212, 43), "Unlock Condition")):
        bridge(picture, old)
        gfxkit.text(picture, words, box, fill=(255, 255, 255), edge=(65, 65, 65))
    footer(picture)
    yield "otomono002", 0, picture

    picture, _ = gfxkit.open_cell("otomono002", 5)
    picture.paste((0, 0, 0, 255), (0, 1, 48, 15))
    gfxkit.text(picture, "Pause", (0, 2, 48, 16), fill=(255, 255, 255))  # level with "X Button Check"
    yield "otomono002", 5, picture


def plate_art():
    """The stone strip with its phone, without lettering. All nine cells hold the same art under different words: each
    pixel is the median of the cells that have no lettering (white stroke or its shadow) there."""
    cells = np.stack([np.array(gfxkit.open_cell("select001", k)[0]).astype(int) for k in range(9)])
    plain = np.median(cells, axis=0)
    band = np.zeros(plain.shape[:2], bool)
    band[5:27, 14:184] = True  # row 29 is the dark lower edge of the stone: leave it
    lettered = []
    for a in cells:
        white = (band & (a[..., :3].min(2) > 188) & (np.abs(a - plain)[..., :3].sum(2) > 18)).astype(np.uint8)
        near = cv2.dilate(white, np.ones((3, 3), np.uint8))
        for shift in (1, 2, 3, 4):  # the shadow falls down and to the right
            near[shift:, shift:] |= near[:-shift, :-shift] if shift == 1 else white[:-shift, :-shift]
        lettered.append(near.astype(bool))
    free = ~np.stack(lettered)
    art = plain.copy()
    hole = np.zeros(band.shape, np.uint8)
    for y, x in zip(*np.nonzero(band)):
        clean = cells[free[:, y, x], y, x]
        if len(clean):
            art[y, x] = np.sort(clean, axis=0)[len(clean) // 2]
        else:
            hole[y, x] = 255
    art = art.astype(np.uint8)
    art[..., :3] = cv2.inpaint(art[..., :3].copy(), hole, 3, cv2.INPAINT_TELEA)
    # what is left of the strokes stands out from the grain of the stone (right of the phone): paint those over too
    grey = cv2.cvtColor(art[..., :3], cv2.COLOR_RGB2GRAY)
    off = np.abs(grey.astype(int) - cv2.medianBlur(grey, 11).astype(int)) > 13
    off[:, :36] = False
    off = cv2.dilate((off & band).astype(np.uint8), np.ones((3, 3), np.uint8))
    art[..., :3] = cv2.inpaint(art[..., :3].copy(), off, 3, cv2.INPAINT_TELEA)
    # inpainting is smoother than stone: give the painted pixels back a grain like the clean strip beside them
    painted = (off > 0) | (hole > 0)
    rng = np.random.default_rng(1)
    noise = rng.integers(-5, 6, painted.sum())
    art[painted, :3] = np.clip(art[painted, :3].astype(int) + noise[:, None], 0, 255)
    return art


def heavy(picture, words, size, centre, top, colour):
    """A line of the title face with its hairlines thickened (half-covered pixels count for more), capitals from row
    top, centred on column centre."""
    mask = gfxkit.mask_of(words, TITLE, size).point(lambda v: min(255, v * 9 // 5))
    whole = Image.new("L", picture.size)
    whole.paste(mask, (centre - mask.width // 2, top))
    gfxkit._blend(picture, colour, whole)


def strips():
    art = plate_art()
    for cell, lines in enumerate(STRIPS):
        picture, _ = gfxkit.open_cell("select001", cell)
        a = np.array(picture)
        a[5:27, 14:184] = art[5:27, 14:184]
        picture = Image.fromarray(a)
        # one line like the original where it fits at 14 px right of the phone, else two
        words = "  ".join(lines)
        if gfxkit.mask_of(words, TITLE, 14).width <= 154:
            big = 15 if gfxkit.mask_of(words, TITLE, 15).width <= 154 else 14
            rows = [(words, big, 10)]
        else:
            rows = [(lines[0], 13, 4), (lines[1], 13, 17)]
        for words, size, top in rows:
            for dx, dy in ((2, 2), (1, 1)):  # drop shadow
                heavy(picture, words, size, 112 + dx, top + dy, (65, 57, 57))
            heavy(picture, words, size, 112, top, (255, 255, 255))
        yield "select001", cell, picture


# the scenario select's background: where the Japanese stands, what replaces it, the box it is centred in
SELECT = [((17, 41, 240, 57), "Select a scenario to play.", (0, 43, 256, 56)),
          ((142, 27, 207, 43), "Total Read", (142, 29, 207, 42)),
          ((46, 119, 113, 138), "Best Rating", (46, 122, 113, 136)),
          ((56, 137, 107, 156), "Read", (46, 140, 113, 154))]


def select_screen():
    """Only the grey strokes and their dark edge are painted over, so that the ladder and the shelves stay."""
    picture, _ = gfxkit.open_cell("select002", 0)
    for rect, _, _ in SELECT:
        gfxkit.erase(picture, rect, lambda rgb: (rgb.max(2) > 88) & (rgb.max(2) - rgb.min(2) < 34), grow=2, radius=4)
    for _, words, box in SELECT:
        gfxkit.text(picture, words, box, WHITE, edge=(0, 0, 0))
    yield "select002", 0, picture


# assembled screens: they only show tiles drawn above
REPEATS = {"save000": [29], "otomono002": [24, 25, 26]}


def main():
    out = gfx.ART / GROUP
    for old in out.glob("*.png"):
        old.unlink()
    drawn = {}
    for make in (buttons, labels, chapters, numerals, table, strips, select_screen):
        for name, cell, picture in make():
            gfxkit.save(picture, GROUP, name, cell)
            drawn.setdefault(name, {})[cell] = picture
    for name, cells in REPEATS.items():
        done = gfx.Sheet(bytes(gfxkit.sheet(name).data))
        for cell, picture in drawn[name].items():
            done.put(cell, picture)
        after = gfx.Sheet(done.bytes())
        for cell in cells:
            picture = after.picture(cell)
            if (name, cell) == ("otomono002", 26):
                footer(picture)  # this screen has its own footer tiles
            gfxkit.save(picture, GROUP, name, cell)
    print(len(list(out.glob("*.png"))), "pictures in", out)


if __name__ == "__main__":
    main()
