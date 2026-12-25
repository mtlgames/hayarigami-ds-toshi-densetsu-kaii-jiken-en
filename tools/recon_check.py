#!/usr/bin/env python3
"""Phase 1 check: the claims in docs/re/ hold on the ROM in rom/. Exit 1 on the first broken one."""
import struct
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.lz10
import ndspy.rom

from ndsgfx import decompress, unhuff, unrle
from nftr import Font
from scriptdat import decode, labels, walk
from unpack import walk as files

ROOT = Path(__file__).resolve().parents[1]
NOT_SCRIPT = ("logic.dat", "OccultFile.dat", "Selecter.dat", "keyword.dat")
# 0065 targets that are no label of their own file, two per script (docs/re/script.md)
SPECIAL_JUMPS = (10047, 50011)


def check(ok, what):
    if not ok:
        sys.exit(f"recon check FAILED: {what}")


def main():
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROOT / "rom" / "hayarigami.nds"))
    scripts = chars = jumps = 0
    for path, fid in files(rom.filenames):
        if not (path.startswith("dat/") and path.endswith(".dat")) or path.endswith(NOT_SCRIPT):
            continue
        d = ndspy.lz10.decompress(rom.files[fid])
        events = list(walk(d))
        commands = {e[1]: e for e in events if e[0] == "cmd"}
        ids = set()
        for label, off in labels(d):
            ids.add(label)
            if off in commands:  # episode1/3 carry one placeholder label that points into the header
                check(commands[off][2] == 1, f"{path}: label {label:x} is not on opcode 0001")
        check(sum(off not in commands for _, off in labels(d)) <= 1, f"{path}: labels off command boundaries")
        for e in events:
            if e[0] == "cmd" and e[2] == 0x65:
                target = struct.unpack_from("<I", e[3])[0]
                check(target in ids or target in SPECIAL_JUMPS, f"{path}: jump at {e[1]:x} to an unknown label")
                jumps += 1
            elif e[0] == "text":
                chars += len(decode(e[2]))
        scripts += 1
    check(scripts == 10 and chars > 600_000 and jumps > 1000, f"{scripts} scripts, {chars} chars, {jumps} jumps")
    arm9 = ndspy.codeCompression.decompress(rom.arm9)
    check("セーブを実行しますか？".encode("cp932") in arm9, "arm9 system prompt not found after BLZ decompression")
    images = fonts = 0
    for path, fid in files(rom.filenames):
        if path.endswith(".tx2"):
            check(decompress(rom.files[fid])[:4] == b"\x18\0\0\0", f"{path}: no txp header after decompression")
            images += 1
        elif path.endswith(".NFTR"):
            check(len(Font.parse(decompress_font(rom.files[fid])).glyphs) > 100, f"{path}: font does not parse")
            fonts += 1
    check(images == 1080 and fonts == 3, f"{images} images, {fonts} fonts")
    for doc in ("script.md", "text-sources.md", "graphics.md"):
        check((ROOT / "docs" / "re" / doc).is_file(), f"docs/re/{doc} is missing")
    print(f"recon check ok: {scripts} scripts, {chars} characters, {jumps} jumps, {images} images, {fonts} fonts")


def decompress_font(data):
    """ndsgfx.decompress stops at txp/Nitro screen magics, a font's is RTFN."""
    while data[:4] != b"RTFN":
        if data[0] == 0x10:
            data = ndspy.lz10.decompress(data)
        elif data[0] in (0x24, 0x28):
            data = unhuff(data)
        elif data[0] == 0x30:
            data = unrle(data)
        else:
            sys.exit("recon check FAILED: unknown font compression")
    return data


if __name__ == "__main__":
    main()
