"""Drawing helpers for the graphics-text generators (tools/gfx_*.py). Pictures are RGBA, as gfx.Sheet.picture gives.

    picture, others = open_cell("sina001", 2)       # the original cell; pixels other cells share
    erase(picture, (30, 4, 88, 18))                 # take the lettering out of a rect (paper or art behind it)
    text(picture, "Skip", box=(30, 4, 88, 18), fill=(255, 255, 255), edge=(40, 0, 0))          # the UI pixel font
    text(picture, "New Game", box=(0, 0, 72, 56), font="CaveatBrush.ttf", size=24, fill=..., edge=..., edge_width=2)
    save(picture, "menu", "sina001", 2)             # gfx/out/menu/sina001.2.png
"""
import functools
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import build  # noqa: E402
import gfx  # noqa: E402

ROOT = gfx.ROOT
SHEETS = {"latin": "latin.txt", "narrow": "narrow.txt"}  # pixel fonts: 8 px and 7 px capitals


@functools.cache
def _files():
    return build.Image(build.ROM.read_bytes()).files


@functools.cache
def sheet(name):
    return gfx.load(_files(), name)


def open_cell(name, cell=0):
    """(picture of the original cell, set of its (x, y) whose tile another cell of the image shows too)."""
    s = sheet(name)
    elsewhere = {i for k, (_, where) in enumerate(s.cells) if k != cell for spots in where.values() for i, _ in spots}
    shared = {spot for spot, spots in s.cells[cell][1].items() if any(i in elsewhere for i, _ in spots)}
    return s.picture(cell), shared


def save(picture, group, name, cell=0):
    out = gfx.ART / group
    out.mkdir(parents=True, exist_ok=True)
    picture.save(out / f"{name}.{cell}.png")


def erase(picture, rect, mask=None, grow=1, radius=3, clear=False):
    """Inpaint the lettering inside rect (x0, y0, x1, y1). Without a mask, letters are the pixels far from the rect's
    commonest colour. mask: a function of the rect's RGB int array giving the lettering as booleans. clear=True
    makes the rect see-through instead (labels that float without a background)."""
    x0, y0, x1, y1 = rect
    a = np.array(picture)
    part = a[y0:y1, x0:x1]
    if clear:
        part[:] = 0
    else:
        rgb = part[..., :3].copy()
        if mask is None:
            colours, counts = np.unique(rgb.reshape(-1, 3), axis=0, return_counts=True)
            ground = colours[counts.argmax()].astype(int)
            ink = np.abs(rgb.astype(int) - ground).sum(2) > 90
        else:
            ink = mask(rgb.astype(int))
        ink = cv2.dilate(ink.astype(np.uint8), np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
        whole = a[..., :3].copy()  # inpaint with the surroundings in view
        full = np.zeros(whole.shape[:2], np.uint8)
        full[y0:y1, x0:x1] = ink
        part[..., :3] = cv2.inpaint(whole, full, radius, cv2.INPAINT_TELEA)[y0:y1, x0:x1]
    picture.paste(Image.fromarray(a))


@functools.cache
def _pixel_font(which):
    out = {}
    for block in (ROOT / "fonts" / SHEETS[which]).read_text(encoding="utf-8").split("\n\n"):
        lines = [line for line in block.splitlines() if line and not line.startswith(";")]
        if lines:
            for i, name in enumerate(lines[0][2:].split(" ")):
                out[name] = np.array([[c == "#" for c in row.split(" ")[i]] for row in lines[1:]])
    return out


def _pixel_line(which, string):
    font = _pixel_font(which)
    high = len(next(iter(font.values())))
    parts = []
    for char in string:
        parts += [np.zeros((high, 3 if which == "latin" else 2), bool) if char == " " else font[char],
                  np.zeros((high, 1), bool)]
    return Image.fromarray(np.hstack(parts[:-1]).astype(np.uint8) * 255)


def mask_of(string, font="latin", size=0, smooth=True):
    """L mask of one line; capitals start at the top row. Pixel fonts ("latin", "narrow") take no size."""
    if font in SHEETS:
        return _pixel_line(font, string)
    face = ImageFont.truetype(str(ROOT / "fonts" / font), size)
    left, top, right, bottom = face.getbbox(string, anchor="ls")
    top, bottom = face.getbbox("H", anchor="ls")[1], face.getbbox("gjpy", anchor="ls")[3]
    im = Image.new("L" if smooth else "1", (right - left, bottom - top), 0)
    ImageDraw.Draw(im).text((-left, -top), string, 255, face, "ls")
    return im.convert("L")


def text(picture, string, box, fill, edge=None, edge_width=1, font="latin", size=0, align="center", leading=None,
         squeeze=False, smooth=True):
    """Draw string (lines split at \\n) inside box (x0, y0, x1, y1), vertically centred on its capitals. align: left,
    center or right. edge: outline colour. squeeze: condense a TrueType line that is too wide instead of failing."""
    x0, y0, x1, y1 = box
    lines = [mask_of(s, font, size, smooth) for s in string.split("\n")]
    cap = {"latin": 8, "narrow": 7}.get(font) or mask_of("H", font, size).height
    if font not in SHEETS:
        face = ImageFont.truetype(str(ROOT / "fonts" / font), size)
        cap = -face.getbbox("H", anchor="ls")[1]
    leading = leading or cap + 4
    y = y0 + (y1 - y0 - (cap + leading * (len(lines) - 1))) // 2
    whole = Image.new("L", picture.size, 0)
    for im in lines:
        if im.width > x1 - x0:
            if not squeeze or font in SHEETS:
                raise ValueError(f"{string!r} is {im.width} px wide, the box {x1 - x0}")
            im = im.resize((x1 - x0, im.height), Image.LANCZOS)
        x = {"left": x0, "center": x0 + (x1 - x0 - im.width) // 2, "right": x1 - im.width}[align]
        whole.paste(im, (x, y), im)
        y += leading
    if edge is not None:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE if edge_width > 1 else cv2.MORPH_RECT,
                                           (2 * edge_width + 1, 2 * edge_width + 1))
        _blend(picture, edge, Image.fromarray(cv2.dilate(np.array(whole), kernel)))
    _blend(picture, fill, whole)


def _blend(picture, colour, mask):
    """Ink over a picture that may be see-through there: half-covered pixels stay clear, the build has no alpha."""
    over = Image.new("RGBA", picture.size, (*colour[:3], 0))
    over.putalpha(mask)
    a, solid = np.array(Image.alpha_composite(picture, over)), np.array(picture)[..., 3] >= 128
    m = np.array(mask)
    a[..., 3] = np.where(solid | (m >= 128), 255, 0)
    a[~solid & (m >= 128), :3] = colour[:3]
    picture.paste(Image.fromarray(a))
