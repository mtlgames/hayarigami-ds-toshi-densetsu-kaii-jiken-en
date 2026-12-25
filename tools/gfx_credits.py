#!/usr/bin/env python3
"""Staff roll: end000..end021 -> gfx/out/credits/.

A line of the roll is one row of sprites (a heading is 24 px tall), sometimes two runs with a hole between them. The
old lettering of a run is cleared and the English centred where the Japanese stood. Latin credits of the original
(the song title, the photo line, "team Poligon", "All", "NIS America,Inc,") and the brackets stay as they are.

    python -X utf8 tools/gfx_credits.py
"""
import struct
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
import gfxkit  # noqa: E402

WHITE, BLACK, RED = (255, 255, 255, 255), (0, 0, 0, 255), (106, 0, 0, 255)

# glyphs fonts/narrow.txt does not have (7 rows of capitals, 2 of descenders)
EXTRA = {
    ":": ["..", "..", "..", ".#", "..", "..", ".#"],
    ",": ["..", "..", "..", "..", "..", ".#", ".#", "#."],
    "&": [".#..", "#.#.", "#.#.", ".#..", "#.##", "#.#.", ".#.#"],
    "0": [".#.", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."],
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"],
    "3": ["##.", "..#", "..#", ".#.", "..#", "..#", "##."],
    "(": [".#", "#.", "#.", "#.", "#.", "#.", ".#"],
    ")": ["#.", ".#", ".#", ".#", ".#", ".#", "#."],
}


class Head(str):
    """A heading: latin where it fits, red shadow."""


class Colon(str):
    """"label: name", the colon of every such line at one place."""


COLON_X = 90

# The bracket sprite, one block shown plain and mirrored all over: emptied in every place, the English writes its own
# brackets against the words.
BRACKETS = {"end001": {1536}, "end010": {1536}}


def writers():
    """The scenario credits, shown by end001 and end010."""
    return {
        0: {0: Head("Script"), 96: "Sohei Niikawa", 120: "(Supervision, Episode 0, Episode 1,",
            136: "Episode 3, Exorcist)", 176: "Masashi Takimoto"},
        1: {0: "Toru Yasumoto", 24: "Shusaku Matsukawa", 48: "Naotaka Hayashi", 72: "Yukimi Hisakawa",
            96: "(Episode 2, Database)", 136: "Masakazu Kobayashi",
            160: "(Kirisaki, Hitomi and Yuuka chapters)"},
    }


PUBLISHER = ("Nippon Ichi", "Software, Inc.")

# image: {cell: {y of the line: text, or (left run, right run); None keeps a run}}
TEXT = {
    "end001": {**writers(), 2: {0: "Ryoji Yanase", 24: "Keiichi Inoue", 48: "(Interludes)"}},
    "end002": {0: {0: Head("Character Design"), 96: "Ken Sugawara"},
               1: {0: Head("Programming"), 96: "Shinji Sadafuji", 120: "Yuichi Tsuji", 144: "Kazuma Mukai"}},
    "end003": {0: {0: Head("Graphic Design"), 96: "Masaya Nishimura", 120: "Shoko Shiho", 144: "Rieko Doi",
                   168: "Masayuki Adachi"}},
    "end004": {0: {0: Head("Sound"), 96: "Chihiro Arisaka", 120: "Motoharu Yoshihira"},
               1: {0: Head("Debugging"), 96: "Taku Matsubayashi", 120: "Hiroyuki Tsujii", 144: "Takeshi Hamazaki"}},
    "end005": {0: {0: Head("Sales & Publicity"), 96: "Shogo Kozakai", 120: "Keiichi Inoue", 144: "Kenzo Saruhashi",
                   168: "Hiroki Muramatsu"},
               1: {0: "Tomomi Ato", 24: "Eri Kimura", 48: "Yuko Minamitani", 72: "Shuntaro Hakozaki",
                   96: "Yumiko Sugiura"}},
    "end006": {0: {0: Head("Web Design"), 96: "Naoyuki Sahashi", 120: "Sho Ogasawara", 144: "Takako Kondo"}},
    "end007": {0: {0: Head("Package Design &"), 29: Head("Software Manual Design"), 120: "Yoshimi Shinoda",
                   144: "Keisuke Maruyama", 168: "Yuki Kameyama"}},
    "end008": {0: {0: Head("Logo Design"), 96: "Yuki Kameyama"},
               1: {0: Head("Special Thanks"), 104: "Tsuyoshi Hasegawa", 128: "Daisuke Fuwa", 152: "Akio Fujita",
                   176: "Atsushi Usui", 200: "Keiji Anazawa"}},
    "end009": {0: {0: Head("Partner Companies"), 96: "Sound Cocktail", 120: ("Digital", "Hearts Co., Ltd.")},
               1: {0: Head("Production Management"), 96: "Masaaki Kayumi", 120: "Kazuya Takasu"},
               2: {0: Head("Director"), 96: "Kentaro Kamezawa"},
               3: {0: Head("Developer"), 56: ("NK System", "Co., Ltd.")}},
    "end010": writers(),
    "end011": {0: {0: Head("Character Design"), 96: "Ken Sugawara"},
               1: {0: Head("Music"), 96: "Ryo Sakai"},
               2: {0: Head("Main Programming"), 96: "Ryoji Yanase", 184: Head("Programming")},
               3: {0: "Masahiro Yamamoto", 24: "Takaaki Shamoto"}},
    "end012": {0: {0: Head("Background Layout"), 96: "Toshihiko Kojima"},
               1: {0: Head("Key Art Layout"), 96: "Toshihiko Kojima", 120: "Akifumi Otsuka", 144: "Michitaka Saga",
                   168: "Kazufumi Sato", 192: "Shogo Moriyoshi"}},
    "end013": {0: {0: Head("Backgrounds"), 96: ("Kusanagi", "Ltd."), 136: "Art Director  Manabu Otsuzuki",
                   176: Head("Background Staff")},
               1: {0: "Hiroko Hirahara", 24: "Yuki Unno", 48: "Kazuyuki Hashimoto", 72: "Yuji Kihara",
                   96: "Eiji Wakamatsu", 120: "Mika Tabata", 144: "Kyo Inoue", 168: "Kazuo Ogura"},
               2: {0: "Ayu Kawamoto", 24: "Yoji Nakaza", 64: Head("Background Scanning"), 104: "Hiroaki Hirata",
                   144: Head("Background Help")},
               3: {0: "Sadahiko Naka", 24: "Yasutaka Kondo", 48: "Ken Arai"}},
    "end014": {0: {0: Head("Graphic Design"), 96: "Tatsuya Izumi", 120: "Hiroshi Onishi", 144: "Toshihiko Kojima"},
               1: {0: Head("Sound Effects"), 96: "Daisuke Jimbo", 120: "Kimiko Yamamoto"}},
    "end015": {0: {0: Head("Direction"), 96: "Takaichi Shinoda", 120: "Tsukasa Takeuchi", 144: "Takahito Hayakawa",
                   168: "Takumi Mori"},
               1: {0: "Takanori Sumikawa", 24: "Yuta Nishiura", 112: Head("Ending Theme"), 160: None},
               2: {0: Colon("Lyrics: Junko Hirata"), 24: Colon("Music & Arrangement: Ryo Sakai"),
                   48: Colon("Vocals: Ayumi Murata")}},
    "end016": {0: {0: Head("Sales & Publicity"), 96: "Toshio Shimojo", 120: "Keiichi Inoue",
                   144: "Natsuko Hagimoto", 168: "Kazuhiro Sato"},
               1: {0: "Takatoshi Ozawa", 24: "Hatsume Uga", 48: "Yumiko Sugiura", 72: "Tetsuhisa Seko",
                   96: "Kimiko Yamamoto", 120: "Fumihito Takahara", 144: "Takehisa Matsuda", 168: "Hiromi Kubo",
                   192: "Kazuki Ichihara"}},
    "end017": {0: {0: Head("Photo Courtesy"), 96: "Portrait of Elizabeth Bathory", 120: None},
               1: {0: Head("Development Support"), 96: "Yoshitsuna Kobayashi", 120: "Shinichi Ikeda",
                   144: "Tsuyoshi Hasegawa"},
               2: {0: "Yoshinori Yamamoto", 24: "Sadanori Kobayashi", 48: "Miyuki Wakabayashi", 72: "Atsushi Murata",
                   96: "Daisuke Morishita", 120: "Masato Misaki", 144: "Daisuke Kobayashi", 168: "Shoya Furuta",
                   192: "Kotaro Inoue"}},
    "end018": {0: {0: Head("Special Thanks"), 96: "Tomoko Shibuya", 120: "Takahiro Yagi", 144: "Fujio Iioka",
                   168: "Takanori Watanabe"},
               1: {0: "Ryosuke Isoda", 24: "Yoshihiro Ishii", 48: "Koki Higashi", 72: "Tomoko Niikawa",
                   96: ("Arts Vision Inc.", "Production Team"), 112: (None, "Masayoshi Kinouchi"),
                   136: "Naoki Shirayama"}},
    "end019": {0: {0: Head("Thanks to"), 96: "Scitron & Art Inc.", 120: (None, "Co., Ltd."),
                   144: ("Pole To Win", "Co., Ltd."), 168: None}},
    "end020": {0: {0: Head("Director"), 96: "Tatsuya Izumi"},
               1: {0: Head("Producer"), 96: "Sohei Niikawa"},
               2: {0: Head("Executive Producer"), 96: "Koichi Kitazumi"},
               3: {0: Head("Planned & Produced by"), 96: PUBLISHER}},
    "end021": {0: {0: Head("Director"), 96: "Ryoji Yanase"},
               1: {0: Head("Producer"), 96: "Sohei Niikawa"},
               2: {0: Head("Executive Producer"), 96: "Koichi Kitazumi"},
               3: {0: Head("Planned & Produced by"), 56: PUBLISHER}},
}
TITLES = {0: "Hayarigami DS Staff", 1: "Original Version Staff"}  # end000, over the splatter


def sprites(s, k):
    """[(x, y, w, h, block start)] of cell k, in the picture's own coordinates."""
    ncer = s.sec[b"RECN"]
    count, attr, off, mapping = struct.unpack_from("<HHII", ncer, 0x18)
    base, stride = 0x18 + off, 16 if attr & 1 else 8
    n, _, first = struct.unpack_from("<HHI", ncer, base + k * stride)
    found = []
    for i in range(n):
        a0, a1, a2 = struct.unpack_from("<HHH", ncer, base + count * stride + first + 6 * i)
        w, h = gfx.ndsgfx.OBJ_SIZES[a0 >> 14][a1 >> 14]
        start = ((a2 & 0x3FF) << (mapping & 7)) * 64
        found.append(((a1 & 0x1FF ^ 0x100) - 0x100, (a0 & 0xFF ^ 0x80) - 0x80, w, h, start))
    left, top = min(f[0] for f in found), min(f[1] for f in found)
    return [(x - left, y - top, w, h, start) for x, y, w, h, start in found]


def narrow(string, space=2):
    parts = []
    for c in string:
        if c == " ":
            shape = np.zeros((9, space), bool)
        else:
            drawn = (np.array([[p == "#" for p in row] for row in EXTRA[c]]) if c in EXTRA
                     else gfxkit._pixel_font("narrow")[c])
            shape = np.zeros((9, drawn.shape[1]), bool)
            shape[:drawn.shape[0]] = drawn
        parts += [shape, np.zeros((9, 1), bool)]
    return np.hstack(parts[:-1])


def lettering(string, room):
    if isinstance(string, Head):
        try:
            m = np.array(gfxkit.mask_of(string)) > 127
            if m.shape[1] <= room - 3:
                return m
        except KeyError:
            pass
    m = narrow(string)
    if m.shape[1] > room - 2:
        m = narrow(string, 1)  # a word gap of 2 px instead of 3
    if m.shape[1] > room - 2:
        raise ValueError(f"{string!r} is {m.shape[1]} px wide, its sprites {room}")
    return m


def runs_of(covered):
    columns = np.flatnonzero(covered.any(0))
    breaks = np.flatnonzero(np.diff(columns) > 1) + 1
    return [(part[0], part[-1] + 1) for part in np.split(columns, breaks)]


def line(picture, original, found, y, spec, keep):
    """Replace the lettering of the line at row y."""
    height = 24 if y + 16 in {f[1] for f in found if f[3] == 8} else 16
    covered = np.zeros(original.shape[:2], bool)
    kept = np.zeros_like(covered)
    for x, sy, w, h, start in found:
        if y <= sy < y + height:
            (kept if start in keep else covered)[sy:sy + h, x:x + w] = True
    covered, kept = covered[y:y + height], kept[y:y + height]
    band = picture[y:y + height]
    runs = runs_of(covered)
    pair = isinstance(spec, tuple)
    strings = list(spec) if pair else [spec]
    if len(runs) != len(strings):
        raise ValueError(f"y{y}: {len(runs)} runs of sprites for {strings}")
    for i, ((x0, x1), string) in enumerate(zip(runs, strings)):
        if string is None:
            continue
        old = np.flatnonzero((original[y:y + height, x0:x1, 3] > 0).any(0)) + x0
        band[:, x0:x1][covered[:, x0:x1]] = 0
        head = isinstance(string, Head)
        ink = lettering(string, x1 - x0)
        high, wide = ink.shape
        if isinstance(string, Colon):
            label = string.split(":")[0] + ":"
            x = COLON_X - narrow(label).shape[1]
        elif pair and (spec[0] is not None or string == "Co., Ltd."):  # end against start, across the hole
            x = x1 - wide - 1 if i == 0 else x0 + 1
        else:
            x = (old[0] + old[-1] + 1 - wide) // 2
        x = max(x0 + 1, min(x, x1 - 1 - wide))
        top = (height - 8) // 2 if head else 4
        high = min(high, height - top)
        whole = np.zeros(covered.shape, np.uint8)
        whole[top:top + high, x:x + wide] = ink[:high]
        if (whole.astype(bool) & ~covered).any():
            raise ValueError(f"y{y}: {string!r} falls outside its sprites")
        edge = cv2.dilate(whole, np.ones((3, 3), np.uint8)).astype(bool)
        if head:
            shadow = np.zeros_like(edge)
            shadow[2:, :-1] = edge[:-2, 1:]  # down and to the left, as the original's red
            band[shadow & covered] = RED
        band[edge & covered] = BLACK
        band[whole.astype(bool) & covered] = WHITE


def roll(name):
    s = gfxkit.sheet(name)
    keep = BRACKETS.get(name, set())
    for k, lines in TEXT[name].items():
        original = np.array(gfxkit.open_cell(name, k)[0])
        picture = original.copy()
        found = sprites(s, k)
        for y, spec in lines.items():
            if spec is not None:
                line(picture, original, found, y, spec, keep)
        for x, y, w, h, start in found:
            if start in keep:
                picture[y:y + h, x:x + w] = 0
        # a heading's last block that another heading shows too must end up the same in both
        if name == "end012":
            picture[:24, 128:136] = 0
        gfxkit.save(Image.fromarray(picture), "credits", name, k)


def titles():
    face = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / "OldStandard-Bold.ttf"), 18)
    for k, string in TITLES.items():
        picture = gfxkit.open_cell("end000", k)[0]
        original = np.array(picture)
        bright = (original[..., :3].astype(int).sum(2) > 330).astype(np.uint8)
        hole = cv2.dilate(bright, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        rgb = cv2.inpaint(original[..., :3].copy(), hole, 4, cv2.INPAINT_TELEA)
        out = original.copy()
        # the splatter is flat red on black: what was under a letter is one or the other, not a blend
        flat = np.where(rgb[..., :1] > 70, np.uint8((172, 0, 0)), np.uint8((0, 0, 0)))
        out[..., :3] = np.where(hole[..., None] > 0, flat, original[..., :3])
        picture = Image.fromarray(out)
        ys = np.nonzero(bright.any(1))[0]
        left, _, right, _ = face.getbbox(string, anchor="ls")
        mask = Image.new("L", picture.size, 0)
        x = (picture.width - (right - left)) // 2 - left
        ImageDraw.Draw(mask).text((x, (ys[0] + ys[-1]) // 2 + 7), string, 255, face, "ls")
        m = np.array(mask)
        a = np.array(picture)
        edge = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        a[edge >= 100] = BLACK
        a[m >= 120] = WHITE
        a[(m >= 60) & (m < 120)] = (123, 123, 123, 255)
        gfxkit.save(Image.fromarray(a), "credits", "end000", k)


def main():
    titles()
    for name in TEXT:
        roll(name)
        print(name, len(TEXT[name]), end="; ")


if __name__ == "__main__":
    main()
