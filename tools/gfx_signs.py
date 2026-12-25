#!/usr/bin/env python3
"""Draw the signs inside scene art that the survey missed: the university gate, the library shelf tag, the ward sign.

    python -X utf8 tools/gfx_signs.py [NAME ..]     -> gfx/out/signs/NAME.0.png

Uses the helpers of tools/gfx_places.py. The second, unreadable library tag stays as it is."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402
from gfx_places import PRINT, TINY, box, lift, orig, smooth, stamp, write  # noqa: E402

ENGLISH = {"gate": "Sumino University", "tag": "History", "ward": "Ward 2", "board": ("Children's", "Woods")}


def save(a, name):
    gfxkit.save(Image.fromarray(a), "signs", name)


def bits(rows):
    return np.array([[c == "#" for c in row] for row in rows])


# ---------------------------------------------------------------- the university gate
# tall narrow letters for a line read downwards: capitals 9 px, small letters 7 px, descenders 2 px
TALL = {"S": [".##", "#..", "#..", "#..", ".#.", "..#", "..#", "..#", "##."],
        "U": ["#.#"] * 8 + [".#."],
        "u": ["...", "..."] + ["#.#"] * 6 + [".##"],
        "m": [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#", "#.#.#", "#.#.#"],
        "i": ["#", ".", "#", "#", "#", "#", "#", "#", "#"],
        "n": ["...", "...", "##.", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#"],
        "o": ["...", "...", ".#.", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."],
        "v": ["...", "...", "#.#", "#.#", "#.#", "#.#", "#.#", ".#.", ".#."],
        "e": ["...", "...", ".#.", "#.#", "#.#", "###", "#..", "#..", ".##"],
        "r": ["..", "..", "##", "#.", "#.", "#.", "#.", "#.", "#."],
        "s": ["...", "...", ".##", "#..", "#..", ".#.", "..#", "..#", "##."],
        "t": ["..", "#.", "##", "#.", "#.", "#.", "#.", "#.", ".#"],
        "y": ["...", "...", "#.#", "#.#", "#.#", "#.#", "#.#", ".##", "..#", "..#", "##."]}


def tall_line(string):
    """One mask, 11 px high. The r leaves its lower right empty, so the s after it needs no gap."""
    columns, previous = [], None
    for char in string:
        if char == " ":
            columns.append(np.zeros((11, 1), bool))  # 2 px with the gap after it
        else:
            glyph = bits(TALL[char])
            if previous and previous + char != "rs":
                columns.append(np.zeros((11, 1), bool))
            columns.append(np.vstack([glyph, np.zeros((11 - len(glyph), glyph.shape[1]), bool)]))
        previous = char
    return np.hstack(columns)


def gate(name):
    a = orig(name)
    field = a[59:116, 86:96, :3].reshape(-1, 3).astype(float)
    light = field[field.sum(1) >= np.percentile(field.sum(1), 97)].mean(0)  # the carved letters' white
    plate = np.zeros(a.shape[:2], bool)
    plate[58:117, 85:97] = True
    smooth(a, plate, (2, 62), sigma=2.5)
    mask = np.rot90(tall_line(ENGLISH["gate"]), -1)  # a quarter clockwise: it reads downwards
    h, w = mask.shape
    y = 58 + (59 - h) // 2
    shadow = np.zeros(a.shape[:2], bool)
    shadow[y + 1:y + 1 + h, 85:85 + w] = mask  # the cut's dark side
    a[..., :3][shadow] = (a[..., :3][shadow] * 0.4).astype(np.uint8)
    stamp(a, mask, 86, y, light * 1.7)
    save(a, name)


# ---------------------------------------------------------------- the library shelf tag
TAG_X = {"bg1304": 91, "bg1305": 83}  # its left edge; the original is 20 px wide, the English needs 26
NARROW_T = ["#.", "##", "#.", "#.", ".#"]


def tag(name):
    a = orig(name)
    x0, width = TAG_X[name], 26
    drop = lambda x: int(round((x - x0) / 20))  # the shelf runs down a pixel in twenty
    # the tag's colours row by row, from its own light pixels
    face = []
    for row in range(8):
        found = np.array([a[17 + row + drop(x), x, :3] for x in range(x0 + 1, x0 + 19)], float)
        lum = found.sum(1)
        face.append(np.median(found[lum >= np.percentile(lum, 65)], axis=0))
    letters = np.array([a[y + drop(x), x, :3] for x in range(x0 + 1, x0 + 19) for y in range(18, 23)], float)
    dark = letters[letters.sum(1) <= np.percentile(letters.sum(1), 8)].mean(0)
    rng = np.random.default_rng(5)
    for x in range(x0, x0 + width):
        for row in range(8):
            colour = face[row] * (0.85 if x in (x0, x0 + width - 1) else 1)
            a[17 + row + drop(x), x, :3] = np.clip(colour + rng.normal(0, 2), 0, 255).astype(np.uint8)
    x = x0 + 2
    for char in ENGLISH["tag"]:
        glyph = bits(NARROW_T if char == "t" else TINY[char])
        stamp(a, glyph, x, 18 + drop(x + glyph.shape[1] // 2), dark * 0.6)
        x += glyph.shape[1] + 1
    save(a, name)


# ---------------------------------------------------------------- the ward sign in the dark corridor
def ward(name):
    a = orig(name)  # as bg1311 in gfx_places.py: erase, lift the plate a little so that it can be read, write
    lift(a, box(233, 59, 256, 71), thresh=5, k=11)
    a[..., :3][60:69, 233:256] = np.clip(a[..., :3][60:69, 233:256].astype(int) + 14, 0, 255)
    write(a, box(232, 59, 256, 70), (24, 11), [(ENGLISH["ward"], 12, 5.5, 9, PRINT, "mm", 23)], (0, 0, 0), gain=1.6)
    save(a, name)


# ---------------------------------------------------------------- the board at the park's edge
BOARD = {"C": [".##", "#..", "#..", "#..", ".##"], "h": ["#..", "#..", "##.", "#.#", "#.#"],
         "d": ["..#", "..#", ".##", "#.#", ".##"], "'": ["#", "#", ".", ".", "."],
         "W": ["#...#", "#...#", "#.#.#", "#.#.#", ".#.#."]}


def board(name):
    a = orig(name)
    x0, x1, top, rows = 361, 398, 94, 15  # the original is 367-398 by 9 rows: too small for two words
    drop = lambda x: int(x >= 380)  # it hangs a pixel lower at the post
    old = a[97:103, 368:397, :3].reshape(-1, 3).astype(float)
    lum = old.sum(1)
    wood = np.median(old[lum <= np.percentile(lum, 35)], axis=0)
    paint = old[lum >= np.percentile(lum, 92)].mean(0)
    rng = np.random.default_rng(7)
    for x in range(x0, x1):
        for row in range(rows):
            edge = row in (0, rows - 1) or x == x0
            colour = wood * (1.25 if row == 0 else 0.65 if edge else 1) + rng.normal(0, 4)
            a[top + row + drop(x), x, :3] = np.clip(colour, 0, 255).astype(np.uint8)
    for line, text in enumerate(ENGLISH["board"]):
        glyphs = [bits(BOARD.get(char) or TINY[char]) for char in text]
        x = x0 + 1 + (x1 - x0 - 1 - sum(g.shape[1] + 1 for g in glyphs) + 1) // 2
        for glyph in glyphs:
            stamp(a, glyph, x, top + 2 + 6 * line + drop(x + glyph.shape[1] // 2), paint * 1.1)
            x += glyph.shape[1] + 1
    save(a, name)


DRAW = {"bg1332": gate, "bg1333": gate, "bg1304": tag, "bg1305": tag, "bg1806": ward, "bg1711": board}

if __name__ == "__main__":
    for name in sys.argv[1:] or DRAW:
        DRAW[name](name)
        print(name)
