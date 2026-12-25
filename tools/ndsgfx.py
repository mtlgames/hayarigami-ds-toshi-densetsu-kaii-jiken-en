#!/usr/bin/env python3
"""Recon renderer for g2d/*.tx2: decompress (LZ10, Huffman, RLE) and draw every image to work/gfx_survey/.

A tx2 is a table of u32 offsets (NCGR, NCLR, NCER, NANR, ...; FFFFFFFF = absent) padded to 0x18, then the
Nitro files. With an NCER the cells are composed; otherwise the tiles are drawn as a 256 px wide bitmap or
tile sheet. Usage: ndsgfx.py [NAME_PREFIX ...]
"""
import struct
import sys
from pathlib import Path

import ndspy.lz10
import ndspy.rom
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "gfx_survey"

OBJ_SIZES = [[(8, 8), (16, 16), (32, 32), (64, 64)], [(16, 8), (32, 8), (32, 16), (64, 32)],
             [(8, 16), (8, 32), (16, 32), (32, 64)]]


def unhuff(d):
    bits = d[0] & 0xF
    size = int.from_bytes(d[1:4], "little")
    tree = 5
    pos = 4 + (d[4] + 1) * 2
    out = bytearray()
    node = tree
    low = None
    while len(out) < size:
        word = struct.unpack_from("<I", d, pos)[0]
        pos += 4
        for i in range(31, -1, -1):
            right = (word >> i) & 1
            v = d[node]
            child = (node & ~1) + (v & 0x3F) * 2 + 2 + right
            if v & (0x40 if right else 0x80):
                sym = d[child]
                if bits == 8:
                    out.append(sym)
                elif low is None:
                    low = sym
                else:
                    out.append(low | sym << 4)
                    low = None
                node = tree
                if len(out) >= size:
                    break
            else:
                node = child
    return bytes(out)


def unrle(d):
    size = int.from_bytes(d[1:4], "little")
    out = bytearray()
    i = 4
    while len(out) < size:
        f = d[i]
        i += 1
        if f & 0x80:
            out += bytes([d[i]]) * ((f & 0x7F) + 3)
            i += 1
        else:
            n = (f & 0x7F) + 1
            out += d[i:i + n]
            i += n
    return bytes(out[:size])


def decompress(d):
    """Undo any stack of BIOS compression. A plain txp starts with 18 00 00 00."""
    while d[:4] != b"\x18\0\0\0" and d[:4] not in (b"RGCN", b"RCSN", b"RLCN"):
        if d[0] == 0x10:
            d = ndspy.lz10.decompress(d)
        elif d[0] in (0x24, 0x28):
            d = unhuff(d)
        elif d[0] == 0x30:
            d = unrle(d)
        else:
            break
    return d


def sections(d):
    """{magic: file bytes} of the Nitro files in a txp."""
    out = {}
    for off in struct.unpack_from("<6I", d, 0):
        if off != 0xFFFFFFFF and off + 16 <= len(d):
            out[d[off:off + 4]] = d[off:off + struct.unpack_from("<I", d, off + 8)[0]]
    return out


def palette(nclr):
    size, off = struct.unpack_from("<II", nclr, 0x20)
    start = 0x18 + off
    cols = []
    for k in range(min(size, len(nclr) - start) // 2):
        c = struct.unpack_from("<H", nclr, start + 2 * k)[0]
        cols.append(tuple(((c >> s) & 31) * 255 // 31 for s in (0, 5, 10)))
    return cols


def chars(ncgr):
    """(pixels per byte-index list, bpp, linear, width in tiles, height in tiles)"""
    th, tw, depth = struct.unpack_from("<HHI", ncgr, 0x18)
    linear = ncgr[0x24] & 1
    size, off = struct.unpack_from("<II", ncgr, 0x28)
    raw = ncgr[0x18 + off:0x18 + off + size]
    bpp = 4 if depth == 3 else 8
    if bpp == 4:
        px = bytearray()
        for b in raw:
            px += bytes((b & 15, b >> 4))
    else:
        px = bytearray(raw)
    return px, bpp, linear, tw, th


def sheet_image(px, bpp, linear, tw, th, pal):
    width = tw * 8 if tw not in (0, 0xFFFF) else 256
    if linear:
        height = (len(px) + width - 1) // width
        img = Image.new("P", (width, max(height, 1)), 0)
        img.putdata(bytes(px).ljust(width * height, b"\0"))
    else:
        cols = width // 8
        n = len(px) // 64
        img = Image.new("P", (width, max((n + cols - 1) // cols, 1) * 8), 0)
        for t in range(n):
            tile = Image.frombytes("P", (8, 8), bytes(px[t * 64:t * 64 + 64]))
            img.paste(tile, (t % cols * 8, t // cols * 8))
    img.putpalette([v for c in pal[:256] for v in c])
    return img.convert("RGB")


def cell_images(ncer, px, bpp, linear, pal):
    """One RGB image per cell."""
    count, attr, data_off, mapping = struct.unpack_from("<HHII", ncer, 0x18)
    base = 0x18 + data_off
    stride = 16 if attr & 1 else 8
    oam = base + count * stride
    for i in range(count):
        nobj, _, obj_off = struct.unpack_from("<HHI", ncer, base + i * stride)
        objs = []
        for k in range(nobj):
            a0, a1, a2 = struct.unpack_from("<HHH", ncer, oam + obj_off + 6 * k)
            shape, size = a0 >> 14, a1 >> 14
            if shape == 3:
                continue
            w, h = OBJ_SIZES[shape][size]
            y = a0 & 0xFF
            y -= 256 if y >= 128 else 0
            x = a1 & 0x1FF
            x -= 512 if x >= 256 else 0
            eight = bool(a0 & 0x2000)
            tile = (a2 & 0x3FF) << (mapping & 7)
            flip_x = bool(a1 & 0x1000) and not a0 & 0x100
            flip_y = bool(a1 & 0x2000) and not a0 & 0x100
            start = tile * (64 if bpp == 4 else 32)  # tile number counts 32-byte units
            bank = 0 if eight else (a2 >> 12) * 16
            im = Image.new("P", (w, h), 0)
            if linear:
                im.putdata(bytes(px[start:start + w * h]).ljust(w * h, b"\0"))
            else:
                for t in range(w * h // 64):
                    chunk = bytes(px[start + t * 64:start + t * 64 + 64]).ljust(64, b"\0")
                    im.paste(Image.frombytes("P", (8, 8), chunk), (t % (w // 8) * 8, t // (w // 8) * 8))
            if flip_x:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            if flip_y:
                im = im.transpose(Image.FLIP_TOP_BOTTOM)
            sub = [pal[(bank + c) % len(pal)] if pal else (c * 16,) * 3 for c in range(256)]
            rgb = im.copy()
            rgb.putpalette([v for c in sub for v in c])
            mask = Image.frombytes("L", im.size, bytes(0 if p == 0 else 255 for p in im.tobytes()))
            objs.append((x, y, rgb.convert("RGB"), mask))
        if not objs:
            continue
        x0 = min(o[0] for o in objs)
        y0 = min(o[1] for o in objs)
        canvas = Image.new("RGB", (max(o[0] + o[2].width for o in objs) - x0,
                                   max(o[1] + o[2].height for o in objs) - y0), (255, 0, 255))
        for x, y, rgb, mask in reversed(objs):
            canvas.paste(rgb, (x - x0, y - y0), mask)
        yield canvas


def stack(images, width=512):
    """Shelf-pack images into one."""
    x = y = row = 0
    places = []
    for im in images:
        if x + im.width > width and x:
            x, y, row = 0, y + row + 2, 0
        places.append((im, x, y))
        x += im.width + 2
        row = max(row, im.height)
    out = Image.new("RGB", (max(width, max(i.width for i in images)), y + row), (40, 40, 40))
    for im, px, py in places:
        out.paste(im, (px, py))
    return out


def render(data):
    sec = sections(data)
    if b"RGCN" not in sec:
        return None
    px, bpp, linear, tw, th = chars(sec[b"RGCN"])
    pal = palette(sec[b"RLCN"]) if b"RLCN" in sec else [(i, i, i) for i in range(256)]
    pal = pal + [(0, 0, 0)] * (256 - len(pal))
    if b"RECN" in sec:
        cells = list(cell_images(sec[b"RECN"], px, bpp, linear, pal))
        if cells:
            return stack(cells)
    return sheet_image(px, bpp, linear, tw, th, pal)


def main():
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROOT / "rom" / "hayarigami.nds"))
    folder = rom.filenames.subfolder("g2d")
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = tuple(sys.argv[1:])
    done, failed = 0, []
    for name in folder.files:
        if not name.endswith(".tx2") or (wanted and not name.startswith(wanted)):
            continue
        try:
            img = render(decompress(rom.files[folder.idOf(name)]))
            if img is None:
                failed.append(f"{name}: no NCGR")
                continue
            img.save(OUT / (name[:-4] + ".png"))
            done += 1
        except Exception as e:  # recon: report and go on
            failed.append(f"{name}: {type(e).__name__} {e}")
    print(f"{done} images -> {OUT}; {len(failed)} failed", *failed[:20], sep="\n")


if __name__ == "__main__":
    main()
