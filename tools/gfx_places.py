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


# ---------------------------------------------------------------- hospital, school, doors
# picture: fascia corners of the lettering
HOSPITAL = {
    "bg0901": [(24, 85), (72, 73), (72, 86), (24, 96)],
    "bg1005": [(7, 80), (71, 64), (71, 81), (7, 96)],
    "bg1320": [(0, 88), (71, 70), (71, 88), (0, 101)],
}


def hospital(name):
    a = orig(name)
    quad = HOSPITAL[name]
    lift(a, quad, thresh=12, k=13, light=True)
    size = (56, 15)
    items = [("Kamone University", 28, 4, 8.5, PRINT, "mm", 54), ("Hospital", 28, 11.3, 8.5, PRINT, "mm", 54)]
    c = cover(a, quad, canvas(size, items))
    ink(a, np.roll(c, 1, axis=0), (30, 30, 32), strength=0.8)  # the raised letters' shadow
    ink(a, c, (215, 214, 208), gain=1.45)
    save(a, name)


def school(name):
    a = orig(name)
    plate = [(95.5, 68.5), (157, 68.5), (157, 80), (95.5, 80)]
    inside = polygon(a, plate)
    rgb = a[..., :3][inside].astype(int)
    letters = rgb[rgb.sum(1) >= np.percentile(rgb.sum(1), 90)].mean(0)
    lift(a, plate, thresh=8, k=11, light=True)
    write(a, plate, (62, 12), [("Hanamine High School", 31, 6.3, 8.5, PRINT, "mm", 56)],
          tuple(np.clip(letters * 1.25, 0, 255)), gain=1.45)
    save(a, name)


def ward(name):
    a = orig(name)
    if name == "bg1311":  # the same sign, thirteen pixels further right and in the dark
        lift(a, box(233, 59, 256, 71), thresh=5, k=11)
        a[..., :3][60:70, 233:256] = np.clip(a[..., :3][60:70, 233:256].astype(int) + 14, 0, 255)  # the plate, to read on
        write(a, box(232, 59.5, 256, 70.5), (24, 11), [("Ward 2", 12, 5.5, 9, PRINT, "mm", 23)], (2, 2, 2),
              gain=1.5)
    else:
        lift(a, box(220, 61, 245, 71), thresh=14, k=11)
        write(a, box(218, 60.5, 248, 71.5), (30, 11), [("Ward 2", 15, 5.5, 9, PRINT, "mm", 28)], 0.15, gain=1.45)
    save(a, name)


def archive_door():
    a = orig("bg4312", 1)
    lift(a, box(160, 73, 228, 85), thresh=10, k=13)
    write(a, box(160, 72, 228, 86), (68, 14),
          [("Police History", 34, 3.8, 7.5, PRINT, "mm", 66), ("Compilation Office", 34, 10.4, 7.5, PRINT, "mm", 66)],
          (6, 6, 8), gain=1.5)
    save(a, "bg4312", 1)
    a = orig("tex4904", 1)  # the same plate, its upper half above the picture
    lift(a, box(159, 0, 227, 14), thresh=6, k=13)
    write(a, box(159, 0, 227, 14), (68, 14), [("Compilation Office", 34, 7, 9, PRINT, "mm", 66)], (2, 2, 3),
          gain=1.5)
    save(a, "tex4904", 1)


# ---------------------------------------------------------------- bus stop, funeral, vacant lot
def bus_stop(name):
    a = orig(name)
    lift(a, box(188, 40, 211, 51), thresh=14, k=13)
    lift(a, box(190, 33, 209, 40), thresh=14, k=9, light=True)
    dim = a[46, 199, :3].astype(float)
    write(a, box(187, 40, 212, 51), (25, 11), [("Kohiko", 12.5, 5.5, 9, PRINT, "mm", 24)], 0.15, gain=1.5)
    write(a, box(190, 33, 209, 40.5), (19, 7.5), [("Mount", 9.5, 3.8, 7, PRINT, "mm", 18)],
          tuple(np.clip(dim * 1.3, 0, 255)), gain=1.45)
    save(a, name)


def funeral():
    a = orig("bg1702")
    for x in (4, 25):  # the cards on the wreaths
        lift(a, box(x, 22, x + 8, 43), thresh=30, k=11)
        write(a, [(x + 8, 22), (x + 8, 43), (x, 43), (x, 22)], (21, 8),
              [("Family", 10.5, 4, 8, PRINT, "mm", 20)], 0.2, gain=1.45)
    for x, y in ((73, 42), (185, 43)):  # the lanterns
        lift(a, box(x - 1, y, x + 8, y + 21), thresh=25, k=13)
        write(a, [(x + 9, y), (x + 9, y + 21), (x - 2, y + 21), (x - 2, y)], (21, 11),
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
    lift(a, plate, thresh=14, k=15, light=True)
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
    lift(a, [(40, 128), (63, 92), (78, 97), (55, 134)], thresh=25, k=21)
    write(a, label, (46, 26), [("Forensic", 23, 7.5, 12, PRINT, "mm", 42), ("Medicine", 23, 19, 12, PRINT, "mm", 42)],
          (15, 18, 22), gain=1.3)
    save(a, "tex4809")


# ---------------------------------------------------------------- the haiku, one column a picture
HAIKU = {  # picture: (line, centre of the column x, y, point size, longest length)
    "tex5918": ("The reek of the stone\u2014", 14, 62, 15, 112),
    "tex5919": ("summer grass turns red,", 14, 98, 16, 150),
    "tex5920": ("the dew burns hot.", 14, 125, 16, 140),
    "tex5921": ("\u2014Matsuo Basho", 13, 140, 14, 100),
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
    face = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / HAND), points)
    left, top, right, bottom = face.getbbox(line)
    word = Image.new("L", (right - left, bottom - top), 0)
    ImageDraw.Draw(word).text((-left, -top), line, 255, face)
    if word.width > longest:
        word = word.resize((longest, word.height), Image.LANCZOS)
    word = word.rotate(-90, expand=True)  # reads downwards
    mask = Image.new("L", (a.shape[1], a.shape[0]), 0)
    mask.paste(word, (x + 2 - word.width // 2, y - word.height // 2))
    core = np.array(mask) > 110
    around = cv2.dilate(core.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    a[:] = key
    a[around] = (*np.round(edge).astype(int), 255)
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
