#!/usr/bin/env python3
"""Draw the papers and lettering inside scene art (Kokkuri-san board, mails, letters, clippings, signs, brush words).

    python -X utf8 tools/gfx_writings.py [NAME ..]     -> gfx/out/writings/NAME.K.png

The Japanese comes off by inpainting the strokes; English is drawn on a flat canvas four times the size and laid
into the picture through a four-corner perspective, so it follows the slant of the sheet. Ink is either a factor of
the paper under it (shading and light carry through) or a fixed colour."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402

ROOT = gfxkit.ROOT
S = 4
HAND, PRINT = "CaveatBrush.ttf", "OldStandard-Bold.ttf"


# ---------------------------------------------------------------- helpers
def orig(name, cell=0):
    return np.array(gfxkit.sheet(name).picture(cell).convert("RGBA"))


def save(a, name, cell=0):
    gfxkit.save(Image.fromarray(a), "writings", name, cell)


def polygon(a, points):
    big = np.zeros((a.shape[0] * S, a.shape[1] * S), np.uint8)
    cv2.fillPoly(big, [np.int32(np.array(points, float) * S)], 255)
    return cv2.resize(big, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA) > 100


def rot_quad(cx, cy, w, h, deg):
    """Corners (TL, TR, BR, BL) of a w x h box turned deg clockwise about its centre."""
    t = np.radians(deg)
    r = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    return [tuple(np.array([cx, cy]) + r @ np.array([dx * w / 2, dy * h / 2]))
            for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def heal(a, mask, radius=3):
    """Inpaint the masked pixels and give them back some of the paper's grain."""
    rgb = a[..., :3].copy()
    clean = cv2.inpaint(rgb, mask.astype(np.uint8) * 255, radius, cv2.INPAINT_TELEA).astype(float)
    detail = rgb.astype(float) - cv2.GaussianBlur(rgb, (0, 0), 1.2)
    spread = np.clip(np.std(detail[~mask]), 0, 5) * 0.6
    clean += np.random.default_rng(1).normal(0, spread, mask.shape)[..., None]
    a[..., :3][mask] = np.clip(clean, 0, 255).astype(np.uint8)[mask]


def lift(a, points, thresh=18, k=15, grow=1, light=False):
    """Take strokes darker (light: lighter) than their surroundings out of the polygon."""
    grey = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2GRAY)
    around = cv2.medianBlur(grey, k).astype(int)
    diff = grey.astype(int) - around if light else around - grey.astype(int)
    mask = ((diff > thresh) & polygon(a, points)).astype(np.uint8)
    if grow:
        mask = cv2.dilate(mask, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    heal(a, mask.astype(bool))


def canvas(size, items):
    """L picture, S times size. items: (text, x, y, points, font, anchor[, widest]); x, y in picture pixels."""
    im = Image.new("L", (int(size[0] * S), int(size[1] * S)), 0)
    for text, x, y, points, font, anchor, *widest in items:
        face = ImageFont.truetype(str(ROOT / "fonts" / font), int(round(points * S)))
        left, top, right, bottom = face.getbbox(text, anchor=anchor)
        limit = (widest[0] if widest else size[0]) * S
        if right - left <= limit:
            ImageDraw.Draw(im).text((x * S, y * S), text, 255, face, anchor)
            continue
        line = Image.new("L", (right - left, bottom - top), 0)  # condense a line that is too wide
        ImageDraw.Draw(line).text((-left, -top), text, 255, face, anchor)
        line = line.resize((int(limit), bottom - top), Image.LANCZOS)
        at = (int(x * S + left * limit / (right - left)), int(y * S + top))
        im.paste(255, at, line)
    return im


def cover(a, quad, im):
    """Coverage 0..1 of the canvas laid into the quad (TL, TR, BR, BL) of the picture."""
    w, h = im.size
    source = np.float32([(0, 0), (w, 0), (w, h), (0, h)])
    matrix = cv2.getPerspectiveTransform(source, np.float32(quad) * S)
    big = cv2.warpPerspective(np.array(im), matrix, (a.shape[1] * S, a.shape[0] * S), flags=cv2.INTER_LINEAR)
    return cv2.resize(big, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA).astype(float) / 255


def ink(a, c, colour, strength=1.0, gain=1.25):
    """colour: a float (share of the paper's own brightness left) or an RGB."""
    c = np.clip(c * gain, 0, 1)[..., None] * strength
    under = a[..., :3].astype(float)
    top = under * colour if isinstance(colour, float) else np.array(colour, float)
    a[..., :3] = np.clip(under * (1 - c) + top * c, 0, 255).astype(np.uint8)


def write(a, quad, size, items, colour, **kw):
    ink(a, cover(a, quad, canvas(size, items)), colour, **kw)


# ---------------------------------------------------------------- Kokkuri-san board
# picture: (kana grid corners A, O, N, YA as TL..; labels (text, centre x, y); angle; label size)
BOARDS = {
    "tex1328": dict(grid=[(49, 87), (217, 101), (214, 156), (43, 141)],
                    labels=[("Man", 57, 39.5), ("Woman", 96, 43), ("No", 180, 52), ("Yes", 219, 54)],
                    digits=4.5, size=15),
    "tex3313": dict(grid=[(50, 99), (195, 91), (198, 138), (52, 146)],
                    labels=[("Man", 53, 59), ("Woman", 87, 57), ("No", 157, 54), ("Yes", 191, 52)],
                    digits=-3, size=13),
    "bg1328": dict(grid=[(49, 87), (217, 101), (214, 156), (43, 141)],
                   labels=[("Man", 57, 39.5), ("Woman", 96, 43), ("No", 180, 52), ("Yes", 219, 54)],
                   digits=4.5, size=15),
    "bg1329": dict(grid=[(27, 108), (227, 71), (241, 134), (41, 174)],
                   labels=[("Man", 24, 53), ("Woman", 69, 43), ("No", 168, 25), ("Yes", 214, 16)],
                   digits=-10, size=18),
}


def board(name):
    a = orig(name)
    d = BOARDS[name]
    red = a[..., 0].astype(int) - a[..., 1]
    blood = cv2.GaussianBlur(((red > 28) & (a[..., 1] < 45)).astype(np.float32), (0, 0), 1.0)
    if name != "tex3313":
        blood[:] = 0
    tl, tr, br, bl = (np.array(p, float) for p in d["grid"])
    wide, high = np.linalg.norm(tr - tl), np.linalg.norm(bl - tl)
    right, down = (tr - tl) / wide, (bl - tl) / high
    around = [tl - 9 * right - 8 * down, tr + 9 * right - 8 * down,
              br + 9 * right + 9 * down, bl - 9 * right + 9 * down]
    lift(a, around, thresh=16, k=15, grow=2 if name == "bg1329" else 1)
    if name == "tex3313":  # the kana that showed through the blood
        spot = cv2.dilate((blood > 0.5).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & polygon(a, around)
        a[..., :3][spot] = cv2.medianBlur(a[..., :3].copy(), 11)[spot]
    for text, x, y in d["labels"]:
        wide_box = {"Man": 17, "Woman": 16, "No": 36, "Yes": 30}[text] * d["size"] / 15
        lift(a, rot_quad(x, y, wide_box, d["size"] * 1.2, d["digits"]), thresh=16,
             grow=2 if name == "bg1329" else 1)
    margin = 10
    size = (wide + 2 * margin, high + 2 * margin)
    jitter = np.random.default_rng(7)
    items = []
    for i, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
        row, col = divmod(i, 9)
        items.append((letter, margin + wide * col / 8 + jitter.uniform(-0.7, 0.7),
                      margin + high * (0.08 + 0.43 * row) + jitter.uniform(-0.7, 0.7),
                      d["size"] * 1.08, HAND, "mm"))
    # the canvas, margins included, mapped so its inner rectangle falls on the grid corners
    w, h = size
    matrix = cv2.getPerspectiveTransform(
        np.float32([(margin, margin), (w - margin, margin), (w - margin, h - margin), (margin, h - margin)]),
        np.float32(d["grid"]))
    outer = cv2.perspectiveTransform(np.float32([[(0, 0), (w, 0), (w, h), (0, h)]]), matrix)[0]
    ink(a, cover(a, outer, canvas(size, items)) * (1 - 0.7 * blood), 0.18)
    for text, x, y in d["labels"]:
        label = cover(a, rot_quad(x, y, 48, 24, d["digits"]),
                      canvas((48, 24), [(text, 24, 12, d["size"], HAND, "mm")]))
        ink(a, label, 0.18)
    save(a, name)


# ---------------------------------------------------------------- mails and letters
MAIL = [
    "I witnessed the culprit", "behind the serial", "murders happening in", "Tokyo.",
    "I can't go into detail", "in a mail.", "But I want to stop the", "culprit somehow.",
    "If you are willing to", "help, please reply with", "your phone number.",
    "If you find it hard", "to help, please send", "this mail to 10", "friends within 3 days.", "If you don't,", "you may become the next", "victim of the serial", "murders...",
    "------END------",
]


def mail():
    cells = [orig("tex3113", 0), orig("tex3113", 1)]
    paper = cells[0][2, 2, :3]
    tall = np.vstack(cells)
    tall[..., :3] = paper
    page = Image.fromarray(tall)
    y = 24
    for line in MAIL:
        mask = gfxkit.mask_of(line, "latin")
        if mask.width > page.width - 16:
            raise SystemExit(f"mail line too wide: {line!r} {mask.width}")
        if y < cells[0].shape[0] < y + 12:  # no line across the two cells
            y = cells[0].shape[0] + 2
        x = (page.width - mask.width) // 2 if line.startswith("--") else 16
        page.paste(Image.new("RGBA", mask.size, (24, 24, 24, 255)), (x, y), mask)
        y += 14
    if y > page.height:
        raise SystemExit(f"mail too long: {y}")
    a = np.array(page)
    split = cells[0].shape[0]
    save(a[:split], "tex3113", 0)
    save(a[split:], "tex3113", 1)


def misfortune():
    a = orig("tex4109")
    lift(a, [(27, 18), (138, 18), (138, 172), (27, 172)], thresh=22, k=15)
    lines = [("This is a letter of", 30), ("misfortune.", 41),
             ("Within 7 days, send a", 58), ("letter with these same", 69), ("words to 5 people.", 80),
             ("If it stops with you,", 97), ("misfortune is certain", 108), ("to visit you.", 119),
             ("This is not a prank.", 137),
             ("* Be sure to copy it", 156), ("out by hand.", 167)]
    write(a, [(0, 0), (168, 0), (168, 192), (0, 192)], (168, 192),
          [(t, 32, y, 12.5, HAND, "lm", 104) for t, y in lines], 0.2)
    save(a, "tex4109")


def note():
    a = orig("tex4438")
    paper = [(43, 33), (94, 40), (108, 52), (106, 70), (84, 156), (14, 137), (30, 85)]
    lift(a, paper, thresh=30, k=13)
    quad = [(42, 41), (108, 59), (87, 146), (21, 128)]
    lines = ["If my little", "brother is ever", "in trouble,", "please do", "something", "for him."]
    items = [(t, 4, 8 + 10.5 * i, 11.5, HAND, "lm", 62) for i, t in enumerate(lines)]
    items += [("Suimei Kirisaki", 66, 80, 12, HAND, "rm", 62)]
    write(a, quad, (68, 90), items, 0.2)
    save(a, "tex4438")


def onee_chan():
    a = orig("bg3422")
    quad = [(48, 40), (205, 50), (199, 156), (42, 146)]
    rgb = a[..., :3].astype(int)
    blue = (rgb[..., 2] - rgb[..., 0] > 45) & polygon(a, quad)  # the ruled lines, upright for Japanese
    heal(a, cv2.dilate(blue.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool))
    lift(a, quad, thresh=14, k=15)
    lift(a, [(196, 40), (219, 42), (214, 114), (193, 112)], thresh=10, k=17, grow=2)  # the upright greeting
    body = ["I'm not mad at you, Onee-chan.",
            "Because I still like you a lot.",
            "You're bad at games, and you didn't",
            "know much about manga, but it was",
            "really fun when you played with me.",
            "I'll tell my mom",
            "you're not a bad person.",
            "So let's play together again.",
            "Next time, can I bring a friend?",
            "My friend is better at games than me."]
    size = (157, 106)
    rules = Image.new("L", (size[0] * S, size[1] * S), 0)
    pen = ImageDraw.Draw(rules)
    for i in range(len(body)):
        y = (20.5 + 8.8 * i) * S
        pen.line([(4 * S, y), (153 * S, y)], 255, 2)
    ink(a, cover(a, quad, rules), (60, 70, 170), strength=0.7)
    items = [("To Onee-chan", 6, 7, 12, HAND, "lm")]
    items += [(t, 7, 16.5 + 8.8 * i, 10, HAND, "lm", 146) for i, t in enumerate(body)]
    write(a, quad, size, items, 0.15, gain=1.45)
    save(a, "bg3422")


# ---------------------------------------------------------------- clippings, stone, sign, plans, labels
def clipping():
    a = orig("tex3511")
    main = [(84, 27), (90, 155), (73, 157), (66, 29)]
    sub = [(65, 57), (73, 168), (63, 169), (55, 59)]
    side = [(46, 82), (47, 133), (29, 134), (28, 83)]
    for quad in (main, sub, side):
        lift(a, quad, thresh=12, k=21)
    write(a, main, (128, 18), [("Girl Spirited Away", 64, 9, 15, PRINT, "mm", 126)], 0.2)
    write(a, sub, (110, 10), [("From Inuyama High in City", 55, 5, 9.5, PRINT, "mm", 108)], 0.22)
    write(a, side, (50, 18), [("Science Teacher", 25, 5, 8, PRINT, "mm", 49),
                              ("Missing", 25, 13.5, 8.5, PRINT, "mm", 49)], 0.22)
    save(a, "tex3511")


def rekindled():
    a = orig("tex4439")
    area = [(163, 9), (191, 14), (180, 63), (151, 56)]
    lift(a, area, thresh=14, k=15)
    quad = [(192, 6), (181, 58), (155, 53), (166, 1)]  # reads downwards
    write(a, quad, (53, 27), [("House Burns", 26, 7, 9, PRINT, "mm", 49),
                              ("Down, 2 Dead", 26, 19, 9, PRINT, "mm", 49)], 0.2)
    save(a, "tex4439")


def stone():
    a = orig("tex4612")
    lift(a, [(52, 14), (76, 14), (80, 162), (54, 162)], thresh=8, k=11)
    # spelled out as in the script: the narrator only later sees that it is 1103
    items = [("One One", 64, 36, 13, PRINT, "mm"), ("Zero Three", 64, 53, 13, PRINT, "mm"),
             ("Died", 64, 82, 12, PRINT, "mm"), ("1948", 64, 98, 13, PRINT, "mm")]
    c = cover(a, [(0, 0), (128, 0), (128, 192), (0, 192)], canvas((128, 192), items))
    ink(a, np.roll(c, 1, axis=1), (105, 110, 112), strength=0.5)  # lit edge of the cut
    ink(a, c, (6, 8, 10))
    save(a, "tex4612")


def clinic():
    a = orig("tex4416")
    top = [(54, 13), (112, 23), (110, 46), (54, 36)]
    name = [(108, 43), (178, 53), (173, 87), (106, 77)]
    clinic_line = [(124, 87), (253, 103), (251, 128), (122, 112)]
    for quad in (top, name, clinic_line):
        lift(a, quad, thresh=20, k=21)
    write(a, [(63, 14), (121, 24), (119, 47), (63, 37)], (58, 22),  # right of the shadow on the left
          [("Obstetrics &", 29, 6, 10, PRINT, "mm", 56), ("Gynecology", 29, 16, 10, PRINT, "mm", 56)], (8, 10, 10),
          gain=1.5)
    write(a, name, (70, 34), [("Granada", 35, 17, 22, PRINT, "mm", 68)], (14, 18, 18))
    write(a, [(110, 85), (238, 101), (236, 121), (108, 105)], (132, 20),
          [("Maternity Clinic", 66, 10, 18, PRINT, "mm", 128)], (14, 18, 18))
    save(a, "tex4416")


def floor_plan():
    a = orig("tex4505")
    rooms = [(("Prep Room",), 74.5, 7, 27, -8), (("Science", "Lab"), 78, 26, 24, -8),
             (("Earth", "Science"), 82, 52, 24, -8), (("Music", "Room"), 163.5, 14, 27, -7),
             (("Art", "Room"), 168, 41, 27, -7)]
    for lines, x, y, wide, angle in rooms:
        high = 9 if len(lines) == 1 else 13
        lift(a, rot_quad(x, y, wide, high, angle), thresh=14, k=13)
        high = 8 if len(lines) == 1 else 17
        items = [(t, 15, high / 2 + (i - (len(lines) - 1) / 2) * 7.6, 7.5 if len(lines) > 1 else 6.5,
                  PRINT, "mm", wide - 3) for i, t in enumerate(lines)]
        write(a, rot_quad(x, y, 30, high, angle), (30, high), items, 0.15, gain=1.4)
    save(a, "tex4505")


def pack(a, dx):
    """The brand on Suimei's cigarettes; the packet sits dx pixels further right in the first picture."""
    lift(a, [(x + dx, y) for x, y in ((23, 36), (42, 40), (37, 64), (17, 64))], thresh=22, k=21, grow=2)
    write(a, [(x + dx, y) for x, y in ((40, 36), (35, 59), (22, 57), (27, 33))], (24, 14),
          [("Shien", 12, 7, 9.5, HAND, "mm", 19)], 0.2)


def case_file(name):
    a = orig(name)
    strip = [(114, 50), (256, 4), (256, 24), (119, 63)]
    if name == "tex4710":
        strip = [(114, 50), (205, 21), (215, 34), (119, 63)]
    lift(a, strip, thresh=18, k=13)
    pack(a, 11 if name == "tex4710" else 0)
    quad = [(114, 48.5), (256, 2.5), (261, 18), (119, 64)]
    size = (149, 16)
    if name == "tex4711":
        items = [("Unofficial Metropolitan Police Case File", 4, 4.3, 8, PRINT, "lm", 138),
                 ("Subject: Domei Kirisaki", 138, 12, 8, PRINT, "rm", 110)]
    else:  # torn: the rest of the title and the name are gone
        items = [("Unofficial Metropolitan Police", 4, 4.3, 8, PRINT, "lm", 104),
                 ("Subject:", 66, 12, 8, PRINT, "rm", 40)]
    write(a, quad, size, items, 0.15, gain=1.4)
    save(a, name)


def sketch():
    a = orig("tex4712")
    lift(a, [(20, 142), (74, 142), (74, 172), (20, 172)], thresh=8, k=21)
    size = (a.shape[1], a.shape[0])
    write(a, [(0, 0), (size[0], 0), size, (0, size[1])], size,
          [("Very hairy.", 24, 157, 13, HAND, "lm", 60)], (112, 92, 80))
    save(a, "tex4712")


def resume():
    a = orig("bg3423")
    quad = [(139, 15), (176, 31), (171, 41), (135, 25)]
    lift(a, quad, thresh=10, k=11)
    write(a, quad, (40, 11), [("Résumé", 20, 5.5, 11.5, PRINT, "mm", 38)], (30, 16, 10))
    save(a, "bg3423")


def portrait():
    a = orig("bg3418")
    lift(a, [(148, 182), (201, 150), (207, 162), (153, 195)], thresh=14, k=13)
    write(a, [(146, 182.5), (201, 148.5), (208, 160), (153, 194)], (66, 13),
          [("Kyoko Yukimura", 33, 6.5, 10.5, PRINT, "mm", 60)], 0.12, gain=1.4)
    save(a, "bg3418")


# ---------------------------------------------------------------- brush words
def brush_cover(a, quad, size, items, rough=3):
    """Coverage of heavy brush lettering with a ragged edge."""
    im = canvas(size, items)
    g = cv2.dilate(np.array(im), np.ones((rough, rough), np.uint8))
    noise = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, g.shape).astype(np.float32), (0, 0), 2.0)
    soft = cv2.GaussianBlur(g.astype(np.float32), (0, 0), 2.0)
    g = np.where(soft + noise * 110 > 128, 255, 0).astype(np.uint8)
    return cover(a, quad, Image.fromarray(g))


def brush_word(name, lines):
    """Replace the big characters, keeping the ink's own shading."""
    a = orig(name)
    rgb = a[..., :3].astype(int)
    if name in ("bg3412", "bg3413"):  # pale ink on black
        old = rgb.sum(2) > 90
        ground = np.zeros_like(a[..., :3])
    else:
        old = polygon(a, [(77, 26), (180, 26), (180, 170), (77, 170)]) & (rgb[..., 0] - rgb[..., 1] > 14)
        ground = None
        if name == "bg3415":
            old = polygon(a, [(84, 48), (168, 68), (160, 136), (66, 110)]) & (rgb[..., 0] - rgb[..., 1] > 14)
    wide = cv2.dilate(old.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    # the ink's colours, carried on outwards so that new strokes anywhere find one
    solid = cv2.erode(old.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    total = cv2.GaussianBlur(a[..., :3].astype(np.float32) * solid[..., None], (0, 0), 14.0)
    colours = total / np.maximum(cv2.GaussianBlur(solid, (0, 0), 14.0), 1e-4)[..., None]
    colours = np.clip(colours + np.random.default_rng(5).normal(0, 4, old.shape)[..., None], 0, 255)
    if ground is None:
        heal(a, wide, radius=6)
    else:
        a[..., :3] = ground
    if name == "bg3415":
        quad, size = [(92, 52), (162, 73), (141, 130), (71, 109)], (73, 60)
        items = [("CURSE", 36, 17, 33, HAND, "mm", 70), ("YOU", 36, 45, 35, HAND, "mm", 66)]
    else:
        narrow = name == "bg3410"
        width = 104 if narrow else 180
        quad = [(128 - width / 2, 20), (128 + width / 2, 20), (128 + width / 2, 176), (128 - width / 2, 176)]
        size = (width, 156)
        items = [(t, width / 2, 42 + 73 * i, 82, HAND, "mm", width - 6) for i, t in enumerate(lines)]
    c = brush_cover(a, quad, size, items, rough=3 if name == "bg3415" else 5)[..., None]
    a[..., :3] = np.clip(a[..., :3] * (1 - c) + colours * c, 0, 255).astype(np.uint8)
    save(a, name)


def verse():
    a = orig("bg3421")
    a[..., :3] = 0
    items = [("Demons and women", 128, 40, 30, HAND, "mm", 236), ("are best", 128, 72, 30, HAND, "mm"),
             ("left unseen.", 128, 104, 30, HAND, "mm"),
             ("The Lady Who Loved Insects", 128, 150, 18, HAND, "mm", 220)]
    c = brush_cover(a, [(0, 0), (256, 0), (256, 192), (0, 192)], (256, 192), items, rough=1)
    ink(a, c, (232, 232, 232), gain=1.0)
    save(a, "bg3421")


JOBS = {
    **{n: (lambda n=n: board(n)) for n in BOARDS},
    "tex3113": mail, "tex4109": misfortune, "tex4438": note, "bg3422": onee_chan,
    "tex3511": clipping, "tex4439": rekindled, "tex4612": stone, "tex4416": clinic, "tex4505": floor_plan,
    "tex4710": lambda: case_file("tex4710"), "tex4711": lambda: case_file("tex4711"), "tex4712": sketch,
    "bg3423": resume, "bg3418": portrait, "bg3421": verse,
    "bg3410": lambda: brush_word("bg3410", ["KILL", "YOU"]),
    "bg3413": lambda: brush_word("bg3413", ["KILL", "YOU"]),
    "bg3412": lambda: brush_word("bg3412", ["CURSE", "YOU"]),
    "bg3415": lambda: brush_word("bg3415", ["CURSE", "YOU"]),
}

if __name__ == "__main__":
    for job in sys.argv[1:] or JOBS:
        JOBS[job]()
    print(f"{len(sys.argv[1:] or JOBS)} images")
