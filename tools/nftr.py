#!/usr/bin/env python3
"""NFTR (Nitro font) reader and writer.

    python -X utf8 tools/nftr.py work/unpack/g2d/font_00.NFTR [TEXT] [--out work/qa/font.png] [--zoom 4]

Font.parse(data).build() gives the glyphs, widths and code map back (tests/test_font.py); the CMAP blocks are
rewritten as one scan map, so the file differs from the dump byte for byte."""
import argparse
import struct
from pathlib import Path


class Font:
    """glyphs: list of (left, width, advance, [rows of pixel values]); cmap: code -> glyph index."""

    @classmethod
    def parse(cls, data):
        self = cls()
        magic, bom, version, size, header, blocks = struct.unpack_from("<4sHHIHH", data, 0)
        if magic != b"RTFN" or bom != 0xFEFF:
            raise ValueError("not an NFTR")
        self.version = version
        finf = header
        self.finf = bytearray(data[finf + 8:finf + struct.unpack_from("<I", data, finf + 4)[0]])
        glyph, width, cmap = struct.unpack_from("<3I", self.finf, 8)
        self.cell_w, self.cell_h, cell_size, self.baseline, self.max_w, self.bpp, self.flags = \
            struct.unpack_from("<BBHbBBB", data, glyph)
        count = (struct.unpack_from("<I", data, glyph - 4)[0] - 16) // cell_size
        widths = {}
        while width:
            first, last, following = struct.unpack_from("<HHI", data, width)
            for i in range(first, last + 1):
                widths[i] = struct.unpack_from("<bBb", data, width + 8 + 3 * (i - first))
            width = following
        self.default = struct.unpack_from("<bBb", self.finf, 4)
        self.alter = struct.unpack_from("<H", self.finf, 2)[0]
        self.glyphs = []
        for i in range(count):
            raw = data[glyph + 8 + i * cell_size:glyph + 8 + (i + 1) * cell_size]
            bits = int.from_bytes(raw, "big")
            total = 8 * cell_size
            rows = [[bits >> (total - self.bpp * (y * self.cell_w + x + 1)) & ((1 << self.bpp) - 1)
                     for x in range(self.cell_w)] for y in range(self.cell_h)]
            if i in widths:
                self.glyphs.append((*widths[i], rows))
        self.cmap = {}
        while cmap:
            first, last, kind, _, following = struct.unpack_from("<HHHHI", data, cmap)
            at = cmap + 12
            if kind == 0:
                start = struct.unpack_from("<H", data, at)[0]
                self.cmap.update((c, start + c - first) for c in range(first, last + 1))
            elif kind == 1:
                for c in range(first, last + 1):
                    index = struct.unpack_from("<H", data, at + 2 * (c - first))[0]
                    if index != 0xFFFF:
                        self.cmap[c] = index
            else:
                for i in range(struct.unpack_from("<H", data, at)[0]):
                    code, index = struct.unpack_from("<HH", data, at + 2 + 4 * i)
                    self.cmap[code] = index
            cmap = following
        return self

    def set(self, code, left, width, advance, rows):
        """Give a code its own new glyph (or replace the one no other code uses)."""
        glyph = (left, width, advance, rows)
        old = self.cmap.get(code)
        if old is not None and sum(i == old for i in self.cmap.values()) == 1 and old != self.alter:
            self.glyphs[old] = glyph
        else:
            self.cmap[code] = len(self.glyphs)
            self.glyphs.append(glyph)

    def width(self, code):
        index = self.cmap.get(code, self.alter)
        return self.glyphs[index][2]

    def build(self):
        cell_size = (self.cell_w * self.cell_h * self.bpp + 7) // 8
        glyphs = bytearray()
        for _, _, _, rows in self.glyphs:
            bits = 0
            for row in rows:
                for value in row:
                    bits = bits << self.bpp | value
            bits <<= 8 * cell_size - self.bpp * self.cell_w * self.cell_h
            glyphs += bits.to_bytes(cell_size, "big")
        glyphs += bytes(-len(glyphs) % 4)
        widths = b"".join(struct.pack("<bBb", *g[:3]) for g in self.glyphs)
        widths += bytes(-len(widths) % 4)
        codes = sorted(self.cmap.items())
        # ASCII first as a direct table (the common case is one lookup), the rest as one sorted scan map
        low = [(c, i) for c, i in codes if c < 0x80]
        high = [(c, i) for c, i in codes if c >= 0x80]
        maps = []
        if low:
            table = dict(low)
            first, last = low[0][0], low[-1][0]
            body = b"".join(struct.pack("<H", table.get(c, 0xFFFF)) for c in range(first, last + 1))
            maps.append((first, last, 1, body))
        if high:
            body = struct.pack("<H", len(high)) + b"".join(struct.pack("<HH", *p) for p in high)
            maps.append((0x80 if low else 0, 0xFFFF, 2, body))

        at = 16 + 8 + len(self.finf)
        glyph_at = at + 8
        out = [struct.pack("<4sIBBHbBBB", b"PLGC", 16 + len(glyphs), self.cell_w, self.cell_h, cell_size,
                           self.baseline, self.max_w, self.bpp, self.flags) + glyphs]
        at += len(out[-1])
        width_at = at + 8
        out.append(struct.pack("<4sIHHI", b"HDWC", 16 + len(widths), 0, len(self.glyphs) - 1, 0) + widths)
        at += len(out[-1])
        map_at = at + 8
        for n, (first, last, kind, body) in enumerate(maps):
            body += bytes(-len(body) % 4)
            size = 20 + len(body)
            following = at + size + 8 if n + 1 < len(maps) else 0
            out.append(struct.pack("<4sIHHHHI", b"PAMC", size, first, last, kind, 0, following) + body)
            at += size
        finf = bytearray(self.finf)
        struct.pack_into("<3I", finf, 8, glyph_at, width_at, map_at)
        head = struct.pack("<4sHHIHH", b"RTFN", 0xFEFF, self.version, at, 16, 3 + len(maps))
        return head + struct.pack("<4sI", b"FNIF", 8 + len(finf)) + bytes(finf) + b"".join(out)


def codes_of(text):
    for char in text:
        raw = char.encode("cp932")
        yield raw[0] if len(raw) == 1 else raw[0] << 8 | raw[1]


def render(font, lines, zoom=4):
    from PIL import Image
    im = Image.new("L", (260, len(lines) * (font.cell_h + 3) + 2), 40)
    for n, line in enumerate(lines):
        x = 2
        for code in codes_of(line):
            left, width, advance, rows = font.glyphs[font.cmap.get(code, font.alter)]
            for y, row in enumerate(rows):
                for dx in range(min(width, font.cell_w)):
                    if row[dx] and 0 <= x + left + dx < im.width:
                        im.putpixel((x + left + dx, 2 + n * (font.cell_h + 3) + y),
                                    60 + 195 * row[dx] // ((1 << font.bpp) - 1))
            x += advance
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("font")
    ap.add_argument("text", nargs="*")
    ap.add_argument("--out", default="work/qa/font.png")
    ap.add_argument("--zoom", type=int, default=4)
    a = ap.parse_args()
    f = Font.parse(Path(a.font).read_bytes())
    print(f"{len(f.glyphs)} glyphs, cell {f.cell_w}x{f.cell_h}, {f.bpp} bpp, baseline {f.baseline}, alter {f.alter}")
    render(f, a.text, a.zoom).save(a.out)
