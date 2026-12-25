#!/usr/bin/env python3
"""Save editor: put a game-written save's slot on another scene, and fix the checksums.

    python -X utf8 tools/debug/save.py BASE OUT [--slot 1] [--scene ep2_30001] [--set OFF=HEXBYTES].. [--show]

BASE is a save the game wrote (scene menu_saved leaves work/states/_run/menu_saved/hayarigami.dsv). The layout is
in docs/re/debug.md."""
import argparse
import binascii
import struct
from pathlib import Path

SYSTEM_LEN = 0x93C           # system block, followed by its u32 CRC
SLOT0 = SYSTEM_LEN + 4
SLOT_LEN = 0x6D4             # game state, followed by its u32 CRC
SLOTS = 3
LABEL_AT, BITS_AT, MAGIC_AT = 0x4A0, 0x4A8, 0x4AC
NAMES_AT = (0x320, 0x340)    # surname, given name: ASCII, zero-ended
FILES = {"op": 0, "ep0": 1, "ep1": 2, "ep2": 3, "ep3": 4, "kirisaki": 5, "hitomi": 6, "yuka": 7, "ranko": 8,
         "sukima": 9}


def crc(data):
    """CRC-16/GENIBUS (CCITT poly, init and final XOR 0xFFFF), stored as a u32."""
    return binascii.crc_hqx(bytes(data), 0xFFFF) ^ 0xFFFF


def slot_at(n):
    return SLOT0 + (n - 1) * (SLOT_LEN + 4)


def used(save, n):
    return struct.unpack_from("<H", save, slot_at(n) + MAGIC_AT)[0] == 0xC9


def fix(save):
    """Rewrite the system checksum and every slot checksum that belongs to a used slot."""
    struct.pack_into("<I", save, SYSTEM_LEN, crc(save[:SYSTEM_LEN]))
    for n in range(1, SLOTS + 1):
        a = slot_at(n)
        if used(save, n):
            struct.pack_into("<I", save, a + SLOT_LEN, crc(save[a:a + SLOT_LEN]))


def set_scene(save, slot, scene):
    name, label = scene.rsplit("_", 1)
    a = slot_at(slot)
    struct.pack_into("<I", save, a + LABEL_AT, int(label))
    bits = struct.unpack_from("<I", save, a + BITS_AT)[0]
    struct.pack_into("<I", save, a + BITS_AT, bits & ~0x7800 | (FILES[name] + 1) << 11)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("base")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--slot", type=int, default=1, choices=range(1, SLOTS + 1))
    ap.add_argument("--scene")
    ap.add_argument("--set", action="append", default=[], help="OFF=HEXBYTES inside the slot (OFF hex)")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--unlock", action="store_true", help="set every system flag (scenario select, database, sounds)")
    ap.add_argument("--names", nargs=2, metavar=("SURNAME", "GIVEN"), help="up to 8 letters each")
    ap.add_argument("--fill", nargs="+", default=[], metavar="SCENE", help="copy the slot to the others, on these scenes")
    a = ap.parse_args()
    save = bytearray(Path(a.base).read_bytes())
    start = slot_at(a.slot)
    if not used(save, a.slot):
        raise SystemExit(f"slot {a.slot} of {a.base} is empty")
    if a.unlock:
        save[0x10:SYSTEM_LEN] = b"\xff" * (SYSTEM_LEN - 0x10)
    if a.scene:
        set_scene(save, a.slot, a.scene)
    for at, name in zip(NAMES_AT, a.names or ()):
        save[start + at:start + at + 9] = name.encode("ascii").ljust(9, b"\0")[:9]
    for n, scene in zip([n for n in range(1, SLOTS + 1) if n != a.slot], a.fill):
        save[slot_at(n):slot_at(n) + SLOT_LEN] = save[start:start + SLOT_LEN]
        set_scene(save, n, scene)
    for item in a.set:
        off, data = item.split("=")
        data = bytes.fromhex(data)
        save[start + int(off, 16):start + int(off, 16) + len(data)] = data
    fix(save)
    if a.show:
        label, bits = (struct.unpack_from("<I", save, start + o)[0] for o in (LABEL_AT, BITS_AT))
        print(f"slot {a.slot}: label {label} file {(bits >> 11 & 0xF) - 1} 4a8 {bits:#x}")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_bytes(save)
        print(a.out)


if __name__ == "__main__":
    main()
