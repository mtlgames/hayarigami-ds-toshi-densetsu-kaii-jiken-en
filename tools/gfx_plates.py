#!/usr/bin/env python3
"""Draw the name plates under the Deduction Logic cards and the word chips (g2d/tex6*.tx2).

    python -X utf8 tools/gfx_plates.py          -> gfx/out/plates/IMAGE.CELL.png

The plate is the last 24 rows of the picture. The Japanese comes off by inpainting the paper; the name goes on in
fonts/narrow.txt, centred, on two lines (given name first) when one does not fit. A name that does not fit is an
error: no abbreviations."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402

# IMAGE -> one text per cell, in cell order
PLATES = {
    "tex6100": ["Miyuki Kawahara"], "tex6101": ["Miyuki Kawahara"], "tex6102": ["Nao Hayashi"],
    "tex6103": ["Nao Hayashi"], "tex6104": ["Soichiro Kogure"], "tex6105": ["Ranko Indou"],
    "tex6106": ["Erisa Hattori", "Miyuki Kawahara", "Erisa Hattori"], "tex6117": ["Chain Mail"],
    "tex6300": ["Yuka Kamiyama"], "tex6302": ["Keiko Yamano"], "tex6303": ["Keiko Yamano"],
    "tex6304": ["Mari Horikawa"], "tex6306": ["Shota Nozawa"], "tex6307": ["Shintaro Nagamine"],
    "tex6308": ["Suimei Kirisaki"], "tex6309": ["Hitomi Shikibu"], "tex6310": ["Noriyuki Sasaki"],
    "tex6311": ["Soichiro Kogure"], "tex6312": ["Kaori Ito", "Narumi Hasebe", "Misa Sakita", "Culprit"],
    "tex6330": ["Kokkuri-san", "Blood Ritual", "Motive", "Fox Mound"], "tex6331": ["Blood Ritual"],
    "tex6332": ["Motive"], "tex6334": ["Fox Mound"],
    "tex6400": ["Yuuka Mamiya"], "tex6401": ["Suimei Kirisaki"], "tex6402": ["Akihiko Domyoji"],
    "tex6403": ["Yukari Saito"], "tex6405": ["Satoko Anzai"], "tex6407": ["Kyoko Yukimura"],
    "tex6409": ["Ryo Kobayashi"], "tex6410": ["Sachiko Sagami"], "tex6411": ["Head Priest"],
    "tex6412": ["Masayoshi Innami"], "tex6413": ["Professor Matsuura"], "tex6414": ["Soichiro Kogure"],
    "tex6415": ["Ranko Indou"], "tex6416": ["Hitomi Shikibu"], "tex6420": ["Pomegranate", "Eyewitness"],
    "tex6421": ["Eyewitness"],
    "tex6429": ["Ryo Kobayashi", "Yusuke Saito", "Kyoko Yukimura", "Sachiko Sagami", "Etsuko Konoike"],
    "tex6500": ["Yuuka Mamiya"], "tex6501": ["Kaoru Haguro"], "tex6502": ["Miki Shimohashi"],
    "tex6503": ["Tomoko Sakura"], "tex6504": ["Old Woman"], "tex6505": ["Mr. Kosugi"], "tex6506": ["Kaoru Haguro"],
    "tex6509": ["Lord Tengu", "Caretaker", "Isami Tatara", "Ryoji Haguro", "Science Teacher"],
    "tex6521": ["Girl in Formalin Rumor"],
    "tex6600": ["Man on the Phone"], "tex6601": ["Ranko Indou"], "tex6602": ["Suimei Kirisaki"],
    "tex6603": ["Hitomi Shikibu"], "tex6604": ["Soichiro Kogure"], "tex6605": ["Yuuka Mamiya"],
    "tex6606": ["Tunnel Corpse"], "tex6617": ["Nameless Station", "Poltergeist", "F.O.A.F."],
    "tex6618": ["Poltergeist"], "tex6619": ["F.O.A.F."],
    "tex6700": ["Kenjiro Taino"], "tex6701": ["Atsuko Shiina"], "tex6702": ["Miku Harada"],
    "tex6703": ["Kyoko Nagasaki"], "tex6704": ["Fujio Sakurai"], "tex6705": ["Domei Kirisaki"],
    "tex6706": ["Akemi Harada"], "tex6707": ["Miku Harada"], "tex6708": ["Satoru-kun"], "tex6720": ["True Name"],
    "tex6801": ["Kozo Takada"], "tex6802": ["Kohei Tsutsumi"], "tex6803": ["Keizo Ochiai"],
    "tex6804": ["Hisako Mareki"], "tex6805": ["Atsufumi Fukuoka"],
    "tex6808": ["Kashima Reiko", "Terumitsu Kaburagi", "Terumitsu Kaburagi"],
}
SPACE = 2


def pixel_font(path):
    """{character: rows of booleans} of a latin.txt-style sheet with any number of rows."""
    out = {}
    for block in path.read_text(encoding="utf-8").split("\n\n"):
        lines = [line for line in block.splitlines() if line and not line.startswith(";")]
        if not lines:
            continue
        for i, name in enumerate(lines[0][2:].split(" ")):
            out[name] = np.array([[c == "#" for c in row.split(" ")[i]] for row in lines[1:]])
    return out


def line(font, text, space=SPACE, short=False):
    """Bitmap of a line of text (9 rows: 0-6 capitals, 7-8 descenders). short: capitals and ascenders 6 rows high,
    for two lines on a plate with 13 free rows."""
    out = np.zeros((len(next(iter(font.values()))), 300), bool)
    x = end = 0
    for char, after in zip(text, text[1:] + " "):
        if char == " ":
            x += space + 1
            continue
        glyph = font[char]
        if short and glyph[:2].any():  # capital or ascender: drop one row of its upright
            glyph = np.vstack([np.zeros_like(glyph[:1]), np.delete(glyph, 2, axis=0)])
        end = x + glyph.shape[1]
        out[:, x:end] |= glyph
        x = end + 1 - (char in "TY" and after in "aeo")
    return out[:, :end]


def paper(a):
    """(x0, x1, y0, y1) of the paper inside the plate of an RGBA array, found from its blank top rows."""
    top = a.shape[0] - 24
    light = (a[..., 3] > 0) & (a[..., :3].astype(int).sum(2) > 420)
    xs = np.flatnonzero(light[top + 5])
    x0, x1 = xs[0] + 1, xs[-1]  # one column in from the bevel
    ys = [y for y in range(top, a.shape[0]) if light[y, x0 + 1]]
    return x0, x1, ys[0] + 1, ys[-1] + 1  # not the light bevel row along the top


def layouts(text, font, top):
    """Candidate settings, best first: [(line bitmap, first row)]."""
    for space in (2, 1):
        yield [(line(font, text, space), top + 7)]
    parts = text.split(" ")
    splits = sorted(((" ".join(parts[:i]), " ".join(parts[i:])) for i in range(1, len(parts))),
                    key=lambda pair: max(len(p) for p in pair))
    for first, second in splits:
        below = line(font, second)
        yield [(line(font, first), top + 3), (below, top + (10 if below[7:].any() else 11))]
    for first, second in splits:  # the bottom row of tiles is shared: everything above plate row 16
        yield [(line(font, first, short=True), top + 2), (line(font, second, short=True), top + 9)]


def forbidden(sheet, texts, k):
    """Pixels of cell k that another cell with a different text shows too: no lettering there."""
    other = {spots[0][0] for j, (_, where) in enumerate(sheet.cells) if texts[j] != texts[k] for spots in where.values()}
    return {spot for spot, spots in sheet.cells[k][1].items() if spots[0][0] in other}


def draw(picture, text, font, taken):
    a = np.array(picture)
    x0, x1, y0, y1 = paper(a)
    part = a[y0:y1, x0:x1, :3].copy()
    light = part.astype(int).sum(2)
    dark = (light < np.median(light) - 45).astype(np.uint8)
    ink = min(map(tuple, part.reshape(-1, 3).astype(int)), key=sum)
    clean = cv2.inpaint(part, cv2.dilate(dark, np.ones((3, 3), np.uint8)), 2, cv2.INPAINT_TELEA)
    a[y0:y1, x0:x1, :3] = clean

    for lines in layouts(text, font, a.shape[0] - 24):
        placed = []
        for word, y in lines:
            w = word.shape[1]
            centre = (x0 + x1 - w + 1) // 2
            for x in sorted(range(x0, x1 - w + 1), key=lambda v: abs(v - centre)):
                spots = [(x + dx, y + dy) for dy, dx in zip(*np.nonzero(word))]
                if not taken.intersection(spots):
                    placed.append(spots)
                    break
        if len(placed) == len(lines):
            for spots in placed:
                for x, y in spots:
                    a[y, x, :3] = ink
            return Image.fromarray(a)
    raise SystemExit(f"{text!r} does not fit on the tiles that are this plate's own")


def main():
    font = pixel_font(gfxkit.ROOT / "fonts" / "narrow.txt")
    count = 0
    for name, texts in PLATES.items():
        sheet = gfxkit.sheet(name)
        assert len(texts) == len(sheet.cells), (name, len(sheet.cells))
        settled = {}  # cells of one image share plain paper tiles: an earlier cell's colour stays
        for k, text in enumerate(texts):
            picture = draw(sheet.picture(k).convert("RGBA"), text, font, forbidden(sheet, texts, k))
            for spot, spots in sheet.cells[k][1].items():
                picture.putpixel(spot, settled.setdefault(spots[0][0], picture.getpixel(spot)))
            gfxkit.save(picture, "plates", name, k)
            count += 1
    print(f"{count} plates")


if __name__ == "__main__":
    main()
