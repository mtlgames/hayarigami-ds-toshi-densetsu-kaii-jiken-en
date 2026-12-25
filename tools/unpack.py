#!/usr/bin/env python3
"""Recon dump: write every NitroFS file, LZ10 ones decompressed, to work/unpack/ (arm9.bin and arm7.bin too)."""
import sys
from pathlib import Path

import ndspy.lz10
import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "unpack"


def walk(folder, prefix=""):
    for name in folder.files:
        yield prefix + name, folder.idOf(name)
    for name, sub in folder.folders:
        yield from walk(sub, prefix + name + "/")


def main():
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "rom" / "hayarigami.nds"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "arm9.bin").write_bytes(rom.arm9)
    (OUT / "arm7.bin").write_bytes(rom.arm7)
    packed = 0
    for path, fid in walk(rom.filenames):
        data = rom.files[fid]
        if data[:1] == b"\x10" and not path.endswith(".sdat"):
            data = ndspy.lz10.decompress(data)
            packed += 1
        dest = OUT / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    print(f"{len(rom.files)} files, {packed} LZ10 -> {OUT}")


if __name__ == "__main__":
    main()
