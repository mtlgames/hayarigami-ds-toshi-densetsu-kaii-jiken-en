#!/usr/bin/env python3
"""Graphics text: read a g2d image as pictures, put redrawn pictures back into its own tiles and palette.

    python -X utf8 tools/gfx.py export NAME ..     -> work/gfx/jp/NAME.K.png (cell K as RGBA; 0 for a plain sheet)
    python -X utf8 tools/gfx.py check [NAME ..]    -> every gfx/out/**/NAME.K.png fits its image (what the build does)
    python -X utf8 tools/gfx.py show NAME .. [--zoom 3] [--out X.png]  -> original beside redrawn, as the build stores it

The build calls apply(): it writes every gfx/out/<group>/NAME.K.png over cell K of g2d/NAME.tx2. Same size as the
export, colours snapped to the palette the pixel already uses (a 4bpp sprite: its own 16), nothing else in the file
changes. Cells share tiles (a menu entry in two colours): two pictures that want different pixels in one tile are an
error, so redraw both alike."""
import argparse
import concurrent.futures
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import lz10  # noqa: E402
import ndsgfx  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "gfx" / "out"
JP = ROOT / "work" / "gfx" / "jp"


# Cells rebuilt from fewer sprites: {image: {cell: (sprites kept, pixels they move right)}}. The menu's データベース
# borrows its first 32 px from データ削除; "Database" and "Delete Data" have no such part in common.
FEWER = {"sina001": {47: (2, -32), 57: (2, -32)}}
# Sprites taken out: {image: {cell: (sprites it has, which go)}}. In the shortcut panel 選択肢までスキップ borrows its
# スキップ from オートスキップ; "Next Choice" does not end in "Skip".
WITHOUT = {"sina001": {8: (33, (5, 6))}}
# Sprites put elsewhere: {image: {cell: {tile: x from the cell's origin}}}. The board's mode names (free cursor, keyword
# slot, keyword, guide) are put together from word sprites cut for the Japanese; here each word fills the start of its
# first sprite, and the sprites stand a word gap apart, from the left edge like the original.
PLACED = {"logic003": {10: {81: -127, 85: -95, 89: -127, 77: -85},
                       11: {98: -127, 102: -127, 104: -127, 93: -94, 97: -94, 90: -78, 92: -62, 77: -55},
                       12: {98: -127, 102: -127, 104: -127, 90: -94, 92: -78, 77: -71},
                       13: {105: -127, 107: -111, 77: -106},
                       14: {98: -127, 102: -127, 104: -127, 108: -94, 110: -94}}}
# image: {cell: {row of sprites: x where the line starts afterwards}}. The staff roll leaves out the sprite where the
# Japanese has a wide space, 8 px that split an English company name; the two halves of these rows move together, to
# 2 px (a word gap with the letters' own). The halves are not equally long, so the whole line then moves until its ink
# is centred like the Japanese (tools/debug/credit_centres.py measures it).
CLOSER = {"end001": {0: {120: -96, 136: -64}}, "end009": {0: {120: -93}, 3: {56: -71}},
          "end010": {0: {120: -96, 136: -60}}, "end013": {0: {96: -66}}, "end018": {1: {96: -149}},
          "end019": {0: {120: -35, 144: -108}},
          "end020": {3: {96: -80}}, "end021": {3: {56: -80}}}

# Lines moved as a whole: {image: (cells of the line, new x of the first one from the cell's origin)}. The first line of
# the case-file title strips: the English phrase and number are shorter than the cells and stood left of the middle (or,
# with "Unregistered", right of it).
SLID = {**{name: (range(15), x) for name, x in (("tex5100", -108), ("tex5300", -106), ("tex5400", -104),
                                                ("tex5600", -106))},
        **{name: (range(13), -121) for name in ("tex5500", "tex5700", "tex5800")}}


def unpack(name, data):
    """The decompressed tx2, with the sprites of its cells in the five tables changed (a second pass changes
    nothing)."""
    data = bytearray(ndsgfx.decompress(data))
    if not any(name in table for table in (FEWER, WITHOUT, PLACED, CLOSER, SLID)):
        return bytes(data)
    ncer = next(off for off in struct.unpack_from("<6I", data, 0) if data[off:off + 4] == b"RECN")
    count, attr, off = struct.unpack_from("<HHI", data, ncer + 0x18)
    base, stride = ncer + 0x18 + off, 16 if attr & 1 else 8

    def shift(at, move):
        a1 = struct.unpack_from("<H", data, at + 2)[0]
        struct.pack_into("<H", data, at + 2, a1 & 0xFE00 | (a1 + move) & 0x1FF)

    for cell, (keep, move) in FEWER.get(name, {}).items():
        sprites, _, first = struct.unpack_from("<HHI", data, base + cell * stride)
        if sprites <= keep:
            continue
        struct.pack_into("<H", data, base + cell * stride, keep)
        for k in range(keep):
            shift(base + count * stride + first + 6 * k, move)
    for cell, (had, gone) in WITHOUT.get(name, {}).items():
        sprites, _, first = struct.unpack_from("<HHI", data, base + cell * stride)
        if sprites != had:
            continue
        at = base + count * stride + first
        left = [bytes(data[at + 6 * k:at + 6 * k + 6]) for k in range(had) if k not in gone]
        data[at:at + 6 * len(left)] = b"".join(left)
        struct.pack_into("<H", data, base + cell * stride, len(left))
    blank = set()
    for cell, columns in PLACED.get(name, {}).items():
        sprites, _, first = struct.unpack_from("<HHI", data, base + cell * stride)
        for at in range(base + count * stride + first, base + count * stride + first + 6 * sprites, 6):
            a0, a1, a2 = struct.unpack_from("<HHH", data, at)
            tile = a2 & 0x3FF
            if (a1 ^ columns[tile]) & 0x1FF:
                shift(at, columns[tile] - a1)  # shift() keeps nine bits, so this sets the column
                blank.add((tile, ndsgfx.OBJ_SIZES[a0 >> 14][a1 >> 14]))
    if blank:  # the Japanese under sprites that now overlap would show between the new words
        mapping = struct.unpack_from("<I", data, ncer + 0x20)[0]
        ncgr = next(off for off in struct.unpack_from("<6I", data, 0) if data[off:off + 4] == b"RGCN")
        pixels = ncgr + 0x18 + struct.unpack_from("<I", data, ncgr + 0x2C)[0]
        for tile, (w, h) in blank:
            at = pixels + (tile << (mapping & 7)) * 32  # 4 bits a pixel, as all of PLACED
            data[at:at + w * h // 2] = bytes(w * h // 2)
    for cell, rows in CLOSER.get(name, {}).items():
        sprites, _, first = struct.unpack_from("<HHI", data, base + cell * stride)
        found = []  # (row, x, width, where)
        for at in range(base + count * stride + first, base + count * stride + first + 6 * sprites, 6):
            a0, a1 = struct.unpack_from("<HH", data, at)
            found.append(((a0 & 0xFF ^ 0x80) - 0x80, (a1 & 0x1FF ^ 0x100) - 0x100,
                          ndsgfx.OBJ_SIZES[a0 >> 14][a1 >> 14][0], at))
        top = min(f[0] for f in found)
        for row, start in rows.items():
            line = sorted(f[1:] for f in found if f[0] == top + row)
            hole = next((i for i in range(1, len(line)) if line[i][0] - line[i - 1][0] - line[i - 1][1] == 8), 0)
            for i, (_, _, at) in enumerate(line):
                shift(at, start - line[0][0] - (6 if hole and i >= hole else 0))
    if name in SLID:
        cells, x = SLID[name]
        spots = []  # where each sprite of the line is described
        for cell in cells:
            sprites, _, first = struct.unpack_from("<HHI", data, base + cell * stride)
            spots += range(base + count * stride + first, base + count * stride + first + 6 * sprites, 6)
        move = x - ((struct.unpack_from("<H", data, spots[0] + 2)[0] & 0x1FF ^ 0x100) - 0x100)
        for at in spots:
            shift(at, move)
    return bytes(data)


class Sheet:
    """One tx2, decompressed. cells[k] is {(x, y): [pixel index, ..]} from the top sprite down, with its size."""

    def __init__(self, data):
        self.data = bytearray(data)
        self.at = {data[off:off + 4]: off for off in struct.unpack_from("<6I", data, 0)
                   if off != 0xFFFFFFFF and off + 16 <= len(data)}
        self.sec = ndsgfx.sections(data)
        self.px, self.bpp, self.linear, self.tw, self.th = ndsgfx.chars(self.sec[b"RGCN"])
        self.old = bytes(self.px)
        self.pal = ndsgfx.palette(self.sec[b"RLCN"])
        self.written = {}
        self.corner = {}  # cell: where its picture's top left pixel stands from the cell's origin
        self.cells = list(self._cells()) if b"RECN" in self.sec else [self._plain()]

    def _plain(self):
        width = self.tw * 8 if self.tw not in (0, 0xFFFF) else 256
        height = -(-len(self.px) // width)
        where = {}
        for i in range(len(self.px)):
            if self.linear:
                x, y = i % width, i // width
            else:
                tile, inner = divmod(i, 64)
                x, y = tile % (width // 8) * 8 + inner % 8, tile // (width // 8) * 8 + inner // 8
            where[x, y] = [(i, 0)]
        return (width, height), where

    def _cells(self):
        ncer = self.sec[b"RECN"]
        count, attr, off, mapping = struct.unpack_from("<HHII", ncer, 0x18)
        base, stride = 0x18 + off, 16 if attr & 1 else 8
        for i in range(count):
            n, _, first = struct.unpack_from("<HHI", ncer, base + i * stride)
            where = {}
            for k in range(n):
                a0, a1, a2 = struct.unpack_from("<HHH", ncer, base + count * stride + first + 6 * k)
                if a0 >> 14 == 3:
                    continue
                w, h = ndsgfx.OBJ_SIZES[a0 >> 14][a1 >> 14]
                left, top = (a1 & 0x1FF ^ 0x100) - 0x100, (a0 & 0xFF ^ 0x80) - 0x80
                start = ((a2 & 0x3FF) << (mapping & 7)) * (64 if self.bpp == 4 else 32)
                bank = 0 if a0 & 0x2000 or self.bpp == 8 else (a2 >> 12) * 16
                flips = not a0 & 0x100
                for y in range(h):
                    for x in range(w):
                        at = y * w + x if self.linear else (y // 8 * (w // 8) + x // 8) * 64 + y % 8 * 8 + x % 8
                        if start + at < len(self.px):
                            dx = w - 1 - x if flips and a1 & 0x1000 else x
                            dy = h - 1 - y if flips and a1 & 0x2000 else y
                            where.setdefault((left + dx, top + dy), []).append((start + at, bank))
            if not where:
                yield (0, 0), {}
                continue
            x0, y0 = min(x for x, _ in where), min(y for _, y in where)
            self.corner[i] = x0, y0
            size = max(x for x, _ in where) - x0 + 1, max(y for _, y in where) - y0 + 1
            yield size, {(x - x0, y - y0): v for (x, y), v in where.items()}

    def shown(self, spots):
        """RGBA of one place: the first sprite whose pixel is not 0."""
        for i, bank in spots:
            if self.old[i] or b"RECN" not in self.sec:
                return (*self.pal[(bank + self.old[i]) % len(self.pal)], 255)
        return 0, 0, 0, 0

    def now(self, spots):
        """The same place with the pictures put so far."""
        for i, bank in spots:
            if self.px[i] or b"RECN" not in self.sec:
                return (*self.pal[(bank + self.px[i]) % len(self.pal)], 255)
        return 0, 0, 0, 0

    def picture(self, k):
        size, where = self.cells[k]
        im = Image.new("RGBA", size)
        for spot, spots in where.items():
            im.putpixel(spot, self.shown(spots))
        return im

    def nearest(self, wanted):
        """{(bank, rgb): palette index} for a set of them. Index 0 of a sprite is see-through, never a colour."""
        first = int(b"RECN" in self.sec)
        out = {}
        for bank in {b for b, _ in wanted}:
            colours = [rgb for b, rgb in wanted if b == bank]
            count = 16 if self.bpp == 4 else min(256, len(self.pal))
            pal = np.array([self.pal[(bank + c) % len(self.pal)] for c in range(first, count)])
            for at in range(0, len(colours), 2048):
                part = colours[at:at + 2048]
                far = ((np.array(part)[:, None] - pal[None]) ** 2).sum(2)
                out.update(((bank, rgb), int(c) + first) for rgb, c in zip(part, far.argmin(1)))
        return out

    def _set(self, i, value, spot):
        if self.written.setdefault(i, value) != value:
            raise ValueError(f"cell pixel {spot}: another picture already drew this shared tile differently")
        self.px[i] = value

    def put(self, k, im):
        """Write the picture over cell k: only pixels that differ from the original are touched."""
        size, where = self.cells[k]
        im = im.convert("RGBA")
        if im.size != size:
            raise ValueError(f"cell {k} is {size[0]}x{size[1]}, the picture {im.width}x{im.height}")
        new, inks = im.load(), []
        for y in range(size[1]):
            for x in range(size[0]):
                want, spots = new[x, y], where.get((x, y))
                want = (*want[:3], 255) if want[3] >= 128 else (0, 0, 0, 0)
                if spots is None:
                    if want[3]:
                        raise ValueError(f"cell {k}: ({x}, {y}) is outside every sprite and cannot hold ink")
                elif want in (self.shown(spots), self.now(spots)):
                    continue  # as it was, or a picture before this one drew it; redraw() checks the result
                elif not want[3]:
                    for i, _ in spots:
                        self._set(i, 0, (x, y))
                elif len(spots) > 1 and want == self.now(spots[1:]):
                    self._set(spots[0][0], 0, (x, y))  # see through to the plate under the lettering
                else:
                    inks.append((*spots[0], want[:3], (x, y)))
        index = self.nearest({(bank, rgb) for _, bank, rgb, _ in inks})
        for i, bank, rgb, spot in inks:
            self._set(i, index[bank, rgb], spot)

    def bytes(self):
        head = self.at[b"RGCN"] + 0x18 + struct.unpack_from("<I", self.sec[b"RGCN"], 0x2C)[0]
        raw = self.px if self.bpp == 8 else bytes(a | b << 4 for a, b in zip(self.px[::2], self.px[1::2]))
        self.data[head:head + len(raw)] = raw
        return bytes(self.data)


def art():
    """{image name: {cell: picture path}} of every redrawn picture."""
    out = {}
    for path in sorted(ART.rglob("*.png")):
        m = re.fullmatch(r"(\w+)\.(\d+)\.png", path.name)
        if not m:
            raise ValueError(f"{path}: name it IMAGE.CELL.png")
        if int(m[2]) in out.setdefault(m[1], {}):
            raise ValueError(f"{path}: drawn twice")
        out[m[1]][int(m[2])] = path
    return out


def load(files, name):
    return Sheet(unpack(name, files[f"g2d/{name}.tx2"]))


def redraw(job):
    """The unpacked tx2 with its pictures in; a job is (packed or unpacked tx2, {cell: path})."""
    data, cells = job
    sheet = Sheet(unpack(next(iter(cells.values())).name.split(".")[0], data))
    for k, path in sorted(cells.items()):
        try:
            sheet.put(k, Image.open(path))
        except (ValueError, IndexError) as e:
            raise ValueError(f"{path.relative_to(ROOT)}: {e}") from None
    out = sheet.bytes()
    if len(sheet.cells) > 1:  # cells share tiles: one picture may have changed what another cell shows
        new = Sheet(out)
        for k in range(len(sheet.cells)):
            was = np.array(sheet.picture(k)).astype(int)
            want = np.array(Image.open(cells[k]).convert("RGBA")).astype(int) if k in cells else was
            got = np.array(new.picture(k)).astype(int)
            kept = ((want == was).all(2) | (want[..., 3] < 128) & (was[..., 3] == 0)) & (got != was).any(2)
            if kept.any():
                y, x = np.argwhere(kept)[0]
                name = next(iter(cells.values())).name.split(".")[0]
                raise ValueError(f"{name} cell {k}: {int(kept.sum())} pixels that should stay were changed by another "
                                 f"cell's picture, the first at ({x}, {y}): " + ("redraw both alike" if k in cells else
                                                                               "this cell needs a picture too"))
    return out


def apply(image, only=()):
    """Write the redrawn pictures into image.files; returns how many images changed."""
    todo = {f"g2d/{name}.tx2": cells for name, cells in art().items() if not only or name in only}
    jobs = [(image.files[path], cells) for path, cells in todo.items()]
    if len(jobs) > 8:
        with concurrent.futures.ProcessPoolExecutor(4) as pool:  # other sessions share the memory
            done = list(pool.map(redraw, jobs, chunksize=4))
    else:
        done = [redraw(job) for job in jobs]
    for path, data in zip(todo, done):
        # the few RLE files come back as LZ10: the game reads the kind from the first byte
        image.files[path] = data if path in image.packed else lz10.compress(data)
    return len(todo)


def pairs(image, names, zoom, width=1500):
    """Contact sheet: each redrawn cell of the images, the original left of (or above) what the build stores."""
    boxes = []
    for name in names:
        old = load(image.files, name)
        done = art().get(name, {})
        new = Sheet(redraw((image.files[f"g2d/{name}.tx2"], done)))
        for k in sorted(done):
            (w, h), wide = old.cells[k][0], old.cells[k][0][0] > 160
            box = Image.new("RGBA", (w, 2 * h + 2) if wide else (2 * w + 2, h), (90, 0, 90, 255))
            box.alpha_composite(old.picture(k))
            box.alpha_composite(new.picture(k), (0, h + 2) if wide else (w + 2, 0))
            boxes.append(box.resize((box.width * zoom, box.height * zoom), Image.NEAREST))
    x = y = row = 0
    places = []
    for box in boxes:
        if x and x + box.width > width:
            x, y, row = 0, y + row + 8, 0
        places.append((x, y))
        x, row = x + box.width + 8, max(row, box.height)
    out = Image.new("RGB", (max(p[0] + b.width for p, b in zip(places, boxes)), y + row), (20, 60, 20))
    for place, box in zip(places, boxes):
        out.paste(box.convert("RGB"), place)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["export", "check", "show"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "gfx" / "show.png")
    a = ap.parse_args()
    import build  # here: the build imports this module
    image = build.Image(build.ROM.read_bytes())
    if a.what == "check":
        print(f"{apply(image, a.names)} redrawn images fit")
        return
    if a.what == "show":
        sheet = pairs(image, a.names, a.zoom)
        sheet.save(a.out)
        print(a.out, sheet.size)
        return
    JP.mkdir(parents=True, exist_ok=True)
    for name in a.names:
        sheet = load(image.files, name)
        for k in range(len(sheet.cells)):
            if sheet.cells[k][1]:
                sheet.picture(k).save(JP / f"{name}.{k}.png")
        print(name, f"{sheet.bpp}bpp", *(f"{k}:{w}x{h}" for k, ((w, h), _) in enumerate(sheet.cells)))


if __name__ == "__main__":
    main()
