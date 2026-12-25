#!/usr/bin/env python3
"""English glyphs, widths and character codes: fonts/latin.txt into the game's two text fonts.

    python -X utf8 tools/latin.py "Some text" [--out work/qa/font.png]   render a line in the English font

ASCII is stored as single bytes. Characters outside ASCII take a double-byte code (CODES)."""
import functools
import sys
from pathlib import Path

import ndsgfx
import nftr

ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "fonts" / "latin.txt"
FONTS = {"g2d/font_00.NFTR": 7, "g2d/font_01.NFTR": 1}  # file -> pixel value of solid ink
TOP = 2  # cell row of the sheet's first row, in both fonts
SPACE = 4
KEYWORD, BRACKET = "〔〕", 5  # the game puts a keyword between these; their advance without the blank half (was 12)
# character -> the Shift-JIS character whose code it takes. In a menu string the byte '>' is a code (skip pixels)
CODES = {"“": "“", "”": "”", "‘": "‘", "’": "’", "—": "―", "é": "§", "♪": "♪", ">": "＞"}


@functools.cache
def glyphs():
    """character -> rows of 0/1"""
    out, names, rows = {}, [], []
    for line in SHEET.read_text(encoding="utf-8").splitlines() + [""]:
        if line.startswith("= "):
            names, rows = line[2:].split(" "), []
        elif names and line and line[0] in ".#":
            rows.append(line.split(" "))
            if len(rows) == 10:
                for i, name in enumerate(names):
                    glyph = [[int(c == "#") for c in row[i]] for row in rows]
                    if len({len(r) for r in glyph}) != 1 or any(len(r) != len(names) for r in rows):
                        raise ValueError(f"latin.txt: uneven rows at {name!r}")
                    out[name] = glyph
                names = []
    missing = [chr(c) for c in range(0x21, 0x7F) if chr(c) not in out] + [c for c in CODES if c not in out]
    if missing:
        raise ValueError(f"latin.txt lacks {missing}")
    return out


def width(char):
    """Advance in pixels; a character the English font has no glyph for is a 12 px Japanese one."""
    if char == " ":
        return SPACE
    if char in KEYWORD:
        return BRACKET
    glyph = glyphs().get(char)
    return len(glyph[0]) + 1 if glyph else 12


def text_width(text):
    return sum(map(width, text.replace("…", "...")))


def to_sjis(text):
    """The text with each English character replaced by the one whose code it is stored under."""
    return "".join(CODES.get(c, c) for c in text.replace("…", "..."))


def load(data):
    """nftr.Font of the dump's font file; font_00 is Huffman-packed."""
    return nftr.Font.parse(bytes(ndsgfx.decompress(data)))


def patch_font(font, ink):
    """Put the English glyphs into an nftr.Font."""
    blank = [[0] * font.cell_w for _ in range(font.cell_h)]
    font.set(0x20, 0, 0, SPACE, blank)
    for char, rows in glyphs().items():
        raw = CODES.get(char, char).encode("cp932")
        code = raw[0] if len(raw) == 1 else raw[0] << 8 | raw[1]
        cell = [row[:] for row in blank]
        for y, row in enumerate(rows):
            for x, dot in enumerate(row):
                if dot:
                    cell[TOP + y][x] = ink
        font.set(code, 0, len(rows[0]), len(rows[0]) + 1, cell)
    for char in KEYWORD:
        code = int.from_bytes(char.encode("cp932"), "big")
        _, ink_width, _, cell = font.glyphs[font.cmap[code]]
        if ink_width + 1 != BRACKET:
            raise ValueError(f"{char} is {ink_width} px wide")
        font.set(code, 0, ink_width, BRACKET, cell)
    return font


if __name__ == "__main__":
    source = load((ROOT / "work" / "unpack" / "g2d" / "font_00.NFTR").read_bytes())
    lines = [to_sjis(line) for line in sys.argv[1:]] or [
        "The quick brown fox jumps over the lazy dog. 0123", "ABCDEFGHIJKLMNOPQRSTUVWXYZ 456789",
        "abcdefghijklmnopqrstuvwxyz !?.,:;'\"", "#$%&()*+-/<=>@[\\]^_`{|}~", to_sjis("“Kokuanten,” he said — ‘a lie…’ é♪"),
        "Kazami-san, there's a rumor about Room 202."]
    print([sum(width(c) for c in line) for line in lines])
    nftr.render(patch_font(source, 7), lines).save(ROOT / "work" / "qa" / "font.png")
