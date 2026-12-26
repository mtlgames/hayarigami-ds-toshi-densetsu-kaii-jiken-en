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
        specks = np.zeros(a.shape[:2], bool)  # black bits of kana the red test above cannot see: below K, right of S
        for x0, y0, x1, y1 in ((59, 123, 65, 129), (66, 130, 73, 136), (54, 140, 70, 151), (79, 126, 92, 139)):
            specks[y0:y1, x0:x1] = True
        specks &= a[..., 0] < 30  # the black only: the stain keeps its outline
        specks = cv2.dilate(specks.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        stain = ((a[..., 1] < 45) & (a[..., 0] < 75) & ~specks).astype(np.float32)  # filled from the blood alone, not the paper
        mixed = cv2.GaussianBlur(a[..., :3].astype(np.float32) * stain[..., None], (0, 0), 3.0)
        mixed /= np.maximum(cv2.GaussianBlur(stain, (0, 0), 3.0), 1e-4)[..., None]
        a[..., :3][specks] = np.clip(mixed, 0, 255).astype(np.uint8)[specks]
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
    "I witnessed the culprit", "behind the serial murders", "happening in Tokyo.",
    "I can't go into detail", "in a mail.", "But I want to stop the", "culprit somehow.",
    "If you are willing to help,", "please reply with your", "phone number.",
    "If you find it hard to", "help, please send", "this mail to 10 friends", "within 3 days.",
    "If you don't, you may", "become the next victim", "of the serial murders...",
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
    flatten(a, [(52, 34), (67, 34), (67, 45), (52, 45)], thresh=5)  # the top of a column, above the sheet's quad
    lift(a, quad, thresh=14, k=15)
    lift(a, [(196, 40), (219, 42), (214, 114), (193, 112)], thresh=10, k=17, grow=2)  # the upright greeting
    body = ["I'm not mad at you, Onee-chan.",
            "Because I still like you, Onee-chan.",
            "You're really bad at games, Onee-chan,",
            "and you didn't know very much about",
            "comics, but it was super fun when you",
            "played with me... I'll tell Mama.",
            "I'll say Onee-chan isn't a bad person.",
            "So let's play together again, okay?",
            "Next time, can I bring my friend?",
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
    write(a, main, (128, 18), [("Inuyama High Girl Spirited Away", 64, 9, 13, PRINT, "mm", 126)], 0.2)
    write(a, sub, (110, 10), [("Police Consider Foul Play", 55, 5, 9.5, PRINT, "mm", 108)], 0.22)
    write(a, side, (50, 18), [("Science Teacher", 25, 5, 8, PRINT, "mm", 49),
                              ("Missing", 25, 13.5, 8.5, PRINT, "mm", 49)], 0.22)
    save(a, "tex3511")


def rekindled():
    a = orig("tex4439")
    area = [(159, 17), (187, 22), (180, 60), (151, 55)]  # between the rules round the headline
    lift(a, area, thresh=14, k=15)
    filler = polygon(a, [(149, 46), (158.5, 47), (157, 62), (149, 62)])  # a short print column the area cuts into
    a[filler] = orig("tex4439")[filler]
    quad = [(187.5, 20.5), (180, 60.5), (153, 55.5), (160.5, 15.5)]  # reads downwards
    write(a, quad, (40, 27), [("House Burns", 20, 7.5, 9, PRINT, "mm", 37),
                              ("Down, 2 Dead", 20, 19, 9, PRINT, "mm", 38)], 0.2)
    save(a, "tex4439")


def regrain(a, box, shift):
    """Replace a column (x0, y0, x1, y1) with the grain found shift pixels to either side, at its own brightness."""
    x0, y0, x1, y1 = box
    rgb = a[..., :3].astype(np.float32)
    mask = np.zeros(a.shape[:2], np.float32)
    mask[y0:y1, x0:x1] = 1
    keep = 1 - mask
    level = cv2.GaussianBlur(rgb * keep[..., None], (0, 0), 7.0)
    level /= np.maximum(cv2.GaussianBlur(keep, (0, 0), 7.0), 1e-4)[..., None]
    grain = rgb - cv2.GaussianBlur(rgb, (0, 0), 4.0)
    mid = (x0 + x1) // 2
    donor = np.where((np.arange(a.shape[1]) < mid)[None, :, None],
                     np.roll(grain, shift, axis=1), np.roll(grain, -shift, axis=1))
    soft = cv2.GaussianBlur(mask, (0, 0), 1.0)
    soft = np.maximum(soft, mask * 0.9)[..., None]
    a[..., :3] = np.clip(rgb * (1 - soft) + (level + donor) * soft, 0, 255).astype(np.uint8)


def flatten(a, points, thresh=10, grow=1):
    """Paint strokes on a plain surface over with the surface's own shading (a fitted curve) and grain."""
    inside = polygon(a, points) & (a[..., 3] > 0)
    ys, xs = np.nonzero(inside)
    x, y = (xs - xs.mean()) / 32, (ys - ys.mean()) / 32
    basis = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], axis=1)
    values = a[..., :3][inside].astype(float)
    grey = values.mean(axis=1)
    plain = grey > np.percentile(grey, 45)
    for _ in range(6):
        coef = np.linalg.lstsq(basis[plain], values[plain], rcond=None)[0]
        fit = basis @ coef
        plain = np.abs(grey - fit.mean(axis=1)) < thresh
    mask = np.zeros(a.shape[:2], np.uint8)
    mask[ys, xs] = grey < fit.mean(axis=1) - thresh
    if grow:
        mask = cv2.dilate(mask, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    paint = mask[ys, xs].astype(bool)
    noise = np.random.default_rng(2).normal(0, min(np.std((grey - fit.mean(axis=1))[plain]), 5), len(xs))
    values[paint] = np.clip(fit + noise[:, None], 0, 255)[paint]
    a[ys, xs, :3] = values.astype(np.uint8)


def stone():
    a = orig("tex4612")
    regrain(a, (57, 14, 73, 160), 16)  # the column of the inscription
    # spelled out as in the script: the narrator only later sees that it is 1103
    items = [("One One", 64, 41, 13, PRINT, "mm"), ("Zero Three", 64, 58, 13, PRINT, "mm"),
             ("Died", 64, 84, 12, PRINT, "mm"), ("1948", 64, 100, 13, PRINT, "mm")]
    whole = [(0, 0), (128, 0), (128, 192), (0, 192)]
    c = cover(a, whole, canvas((128, 192), items))
    first = cover(a, whole, canvas((128, 192), items[:1]))  # the top of the stone is darker: a brighter edge there
    ink(a, np.roll(c, 1, axis=1), (105, 110, 112), strength=0.5)  # lit edge of the cut
    ink(a, np.roll(first, 1, axis=1), (135, 142, 145), strength=0.8)
    ink(a, c, (6, 8, 10))
    save(a, "tex4612")


def clinic():
    a = orig("tex4416")
    top = [(54, 13), (112, 23), (110, 46), (54, 36)]
    name = [(108, 43), (178, 53), (173, 87), (106, 77)]
    clinic_line = [(124, 87), (253, 103), (251, 128), (122, 112)]
    for quad in (top, name, clinic_line):
        lift(a, quad, thresh=20, k=21)
    lift(a, [(226, 99), (256, 102), (256, 128), (222, 126)], thresh=6, k=25)  # the last kana, black on near black
    heal(a, polygon(a, [(55.5, 15.5), (71, 18), (71, 38), (55, 36)]), radius=5)  # the first kanji, in the shade
    write(a, [(67, 14.7), (125, 24.7), (123, 47.7), (67, 37.7)], (58, 22),  # right of the shade on the left
          [("Obstetrics &", 29, 6, 10, PRINT, "mm", 56), ("Gynecology", 29, 16, 10, PRINT, "mm", 56)], (8, 10, 10),
          gain=1.5)
    write(a, name, (70, 34), [("Granada", 35, 17, 22, PRINT, "mm", 68)], (14, 18, 18))
    write(a, [(108, 85), (224, 99.5), (222, 119.5), (106, 105)], (120, 20),  # stops where the wall goes black
          [("Maternity Clinic", 60, 10, 18, PRINT, "mm", 114)], (6, 8, 8), gain=1.5)
    save(a, "tex4416")


def floor_plan():
    a = orig("tex4505")
    rooms = [(("Prep Room",), 73.4, 7, 25, -10.5), (("Science", "Lab"), 78, 26, 24, -8),
             (("Earth", "Science"), 82.2, 53.4, 23, -8), (("Music", "Room"), 163.5, 14, 27, -7),
             (("Crafts", "Room"), 168, 41, 27, -7)]  # 技術室: the first character has a separate left part, so not 美
    # the slanting walls (x at the top of the picture, x per row) of the left and right block of rooms
    blocks = (((59.5, 0.18), (86.3, 0.21)), ((149, 0.15), (174.5, 0.17)))
    for lines, x, y, wide, angle in rooms:
        high = 9 if len(lines) == 1 else 13
        if len(lines) == 1:  # the prep room is 8 pixels high: stay between its two walls
            flatten(a, [(62, 5.6), (86.3, 2.6), (87.3, 8.6), (62.8, 12)], thresh=9, grow=0)
        else:
            (left, ls), (right, rs) = blocks[x > 120]
            top, low = y - 5.5, y + 5.5  # clear of the door marks below the lab
            flatten(a, [(left + ls * top + 2.2, top), (right + rs * top - 1.4, top),
                        (right + rs * low - 1.4, low), (left + ls * low + 2.2, low)], thresh=10)
        high = 8 if len(lines) == 1 else 17
        items = [(t, 15, high / 2 + (i - (len(lines) - 1) / 2) * 7.6, 7.5 if len(lines) > 1 else 6.2,
                  PRINT, "mm", wide - (3 if len(lines) > 1 else 4)) for i, t in enumerate(lines)]
        write(a, rot_quad(x, y, 30, high, angle), (30, high), items, 0.05, gain=1.6 if len(lines) == 1 else 1.4)
    # the prep room's two walls as they were: flattening its Japanese and the letters may not eat into them
    was = orig("tex4505")
    walls = np.zeros((a.shape[0] * S, a.shape[1] * S), np.uint8)
    for line in ([(60, 4.9), (69, 3), (73, 2.6)], [(61, 13), (68, 12.5), (73, 11.3), (77, 10.5), (82, 9.6), (88, 8.6)]):
        cv2.polylines(walls, [np.int32(np.array(line) * S)], False, 255, 2 * S)
    keep = (cv2.resize(walls, a.shape[1::-1], interpolation=cv2.INTER_AREA) > 60) & (was[..., :3].max(2) < 40)
    a[keep] = was[keep]
    save(a, "tex4505")


def pack(a, dx):
    """The brand on Suimei's cigarettes; the packet sits dx pixels further right in the first picture."""
    flatten(a, [(x + dx, y) for x, y in ((21.5, 36), (42, 40), (36, 64), (15.5, 64))], thresh=14)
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
        items = [("Unofficial Metropolitan Police", 7, 4.6, 8, PRINT, "lm", 87),  # ends before the burnt edge
                 ("Subject:", 66, 12, 8, PRINT, "rm", 40)]
    write(a, quad, size, items, 0.15, gain=1.4)
    if name == "tex4710":  # the narration reads this much of the faded name
        write(a, quad, size, [("Kiri", 69, 12, 8, PRINT, "lm", 20)], 0.55)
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


def portrait(name="bg3418", left=0):
    """The same portrait stands `left` pixels further left and in grey behind the staff roll (end036)."""
    a = orig(name)
    plate = [(148, 185.3), (203.3, 150), (206.8, 167), (167, 192), (149.5, 192)]  # inside its edge
    flatten(a, [(x - left, y) for x, y in plate], thresh=11)
    write(a, rot_quad(177.8 - left, 171.6, 62, 13, -32.8), (62, 13),
          [("Kyoko Yukimura", 31, 6.5, 10, PRINT, "mm", 55)], 0.12, gain=1.4)
    save(a, name)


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
        items = [("CURSE", 34, 19, 30, HAND, "mm", 62), ("YOU", 35, 45, 33, HAND, "mm", 62)]
    else:
        narrow = name == "bg3410"
        width = 104 if narrow else 180
        quad = [(128 - width / 2, 20), (128 + width / 2, 20), (128 + width / 2, 176), (128 - width / 2, 176)]
        size = (width, 156)
        first, step, points = (38, 67, 74) if narrow else (42, 73, 82)  # the narrow sheet keeps a bottom margin
        items = [(t, width / 2, first + step * i, points, HAND, "mm", width - 6) for i, t in enumerate(lines)]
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
    "end036": lambda: portrait("end036", 20),
    "bg3410": lambda: brush_word("bg3410", ["KILL", "YOU"]),
    "bg3413": lambda: brush_word("bg3413", ["KILL", "YOU"]),
    "bg3412": lambda: brush_word("bg3412", ["CURSE", "YOU"]),
    "bg3415": lambda: brush_word("bg3415", ["CURSE", "YOU"]),
}

if __name__ == "__main__":
    for job in sys.argv[1:] or JOBS:
        JOBS[job]()
    print(f"{len(sys.argv[1:] or JOBS)} images")
