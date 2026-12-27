#!/usr/bin/env python3
"""build.py: unpack the dump, apply the edits, repack -> build/hayarigami_en.nds.

    python -X utf8 tools/build.py                # build
    python -X utf8 tools/build.py --recompress   # recompress every packed blob, edited or not (slow path check)

The edits (tools/insert.py): English fonts, arm9 engine work, the `en` column of script/*.tsv; redrawn
pictures (tools/gfx.py); the DS menu title (MENU_TITLE). A blob whose unpacked
content is unchanged keeps the dump's bytes, so an Image packed with no edits is the dump."""
import argparse
import collections.abc
import concurrent.futures
import struct
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.lz10
import ndspy.rom
from ndspy import _common

import check_rom
import lz10
import ndsrom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "hayarigami.nds"
OUT = ROOT / "build" / "hayarigami_en.nds"
STATIC_END = 0xBB4  # arm9 module params: end address of the compressed image (0x02000000 + its length)
MENU_TITLE = "Hayarigami DS\nToshi Densetsu Kaii Jiken\nNIPPON ICHI SOFTWARE"  # what the DS menu shows
TITLES, TITLES_END, TITLE_SIZE = 0x240, 0x840, 0x100  # banner: one UTF-16 title per language, Japanese first


def walk(folder, prefix=""):
    """(NitroFS path, file id) for every file."""
    for name in folder.files:
        yield prefix + name, folder.idOf(name)
    for name, sub in folder.folders:
        yield from walk(sub, prefix + name + "/")


def is_packed(path, data):
    """LZ10 blobs. Huffman and RLE graphics have their own type bytes and stay as they are."""
    return data[:1] == b"\x10" and not path.endswith(".sdat")


class Files(collections.abc.MutableMapping):
    """NitroFS path -> unpacked bytes. A file is unpacked when it is first read: a build touches few of them."""

    def __init__(self, stored, packed):
        self.stored, self.packed, self.read, self.edited = stored, packed, {}, {}

    def original(self, path):
        if path not in self.read:
            data = self.stored[path]
            self.read[path] = bytes(ndspy.lz10.decompress(data) if path in self.packed else data)
        return self.read[path]

    def changed(self):
        """Paths whose content is not the dump's."""
        return [path for path, data in self.edited.items() if data != self.original(path)]

    def __getitem__(self, path):
        return self.edited[path] if path in self.edited else self.original(path)

    def __setitem__(self, path, data):
        if path not in self.stored:
            raise KeyError(path)
        self.edited[path] = bytes(data)

    def __delitem__(self, path):
        raise TypeError("files of the dump cannot be removed")

    def __iter__(self):
        return iter(self.stored)

    def __len__(self):
        return len(self.stored)


class Image:
    """The dump, unpacked: `files` (NitroFS path -> unpacked bytes) and `arm9` (decompressed). Edit, then pack()."""

    def __init__(self, orig):
        self.orig = orig
        self.rom = ndspy.rom.NintendoDSRom(orig)
        self.ids = dict(walk(self.rom.filenames))
        self.packed = {path for path, fid in self.ids.items() if is_packed(path, self.rom.files[fid])}
        self.files = Files({path: self.rom.files[fid] for path, fid in self.ids.items()}, self.packed)
        self.arm9 = bytes(ndspy.codeCompression.decompress(self.rom.arm9))
        self._arm9 = self.arm9
        self.banner = self.rom.iconBanner

    def pack(self, recompress=False):
        """The ROM image with the edits in. recompress: rebuild every compressed blob, not only the edited ones."""
        rom = ndspy.rom.NintendoDSRom(self.orig)
        changed = self.files.changed()
        todo = sorted(self.packed) if recompress else [p for p in changed if p in self.packed]
        if len(todo) > 8:
            with concurrent.futures.ProcessPoolExecutor(4) as pool:  # other sessions share the memory
                blobs = list(pool.map(lz10.compress, [self.files[p] for p in todo], chunksize=4))
        else:
            blobs = [lz10.compress(self.files[p]) for p in todo]
        for path, blob in zip(todo, blobs):
            rom.files[self.ids[path]] = blob
        for path in changed:
            if path not in self.packed:
                rom.files[self.ids[path]] = self.files[path]
        if recompress or self.arm9 != self._arm9:
            rom.arm9 = pack_arm9(self.arm9)
        rom.iconBanner = self.banner
        return ndsrom.save(rom, self.orig)


def pack_arm9(raw):
    """BLZ-compress arm9 and point its module params at the new end. ndspy's output is not the dump's in one
    footer byte; it decompresses the same."""
    out = bytearray(ndspy.codeCompression.compress(raw, isArm9=True))
    struct.pack_into("<I", out, STATIC_END, 0x02000000 + len(out))
    return bytes(out)


def english_banner(banner):
    """The banner with MENU_TITLE in all six language slots (the dump has the same Japanese title in each)."""
    out = bytearray(banner)
    title = MENU_TITLE.encode("utf-16-le")
    if len(title) > TITLE_SIZE - 2 or MENU_TITLE.count("\n") > 2:
        raise ValueError("the menu title takes up to 127 characters on 3 lines")
    out[TITLES:TITLES_END] = title.ljust(TITLE_SIZE, b"\0") * ((TITLES_END - TITLES) // TITLE_SIZE)
    struct.pack_into("<H", out, 2, _common.crc16(out[0x20:TITLES_END]))
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--recompress", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    import gfx  # here: both import modules that import this one
    import insert
    check_rom.check()
    image = Image(ROM.read_bytes())
    moved = insert.apply(image, insert.english())
    print(f"{gfx.apply(image)} redrawn images")
    image.banner = english_banner(image.banner)
    data = image.pack(a.recompress)
    insert.write(a.out, data, moved)
    print(f"{a.out} {len(data)} bytes, {'identical to the dump' if data == image.orig else 'differs from the dump'}")


if __name__ == "__main__":
    sys.exit(main())
