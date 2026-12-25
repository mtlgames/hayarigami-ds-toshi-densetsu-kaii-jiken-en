#!/usr/bin/env python3
"""Recon reader for the scenario bytecode (dat/episode*.dat, ex_*.dat, opening.dat, sukima.dat).

Format notes: docs/re/script.md. Usage: scriptdat.py FILE [--ops] [--from HEX --len HEX]
"""
import argparse
import collections
import struct


def labels(d):
    """[(label id, code offset)] from the header."""
    count = struct.unpack_from("<I", d, 4)[0]
    return [struct.unpack_from("<II", d, 8 + 8 * i) for i in range(count)]


def decode(raw):
    return bytes(b ^ 0xFF for b in raw).decode("cp932", "backslashreplace")


def walk(d, start=None, end=None):
    """Yield ("cmd", offset, opcode, args) and ("text", offset, raw bytes).

    A command is FF, length (counting these 4 bytes), u16 opcode. Text is XORed Shift-JIS that runs to
    the next FF (a command) or 00 (terminator/padding). Commands and text start on multiples of 4.
    """
    if start is None:
        start = 8 + 8 * struct.unpack_from("<I", d, 4)[0]
    end = len(d) if end is None else end
    i = start
    while i < end:
        if d[i] == 0xFF:
            length = d[i + 1]
            if length < 4 or i + length > len(d):
                yield ("bad", i, bytes(d[i:i + 4]))
                i += 4
                continue
            yield ("cmd", i, struct.unpack_from("<H", d, i + 2)[0], bytes(d[i + 4:i + length]))
            i += (length + 3) // 4 * 4
        elif d[i] == 0:
            i += 1
        else:
            j = i
            while j < end and d[j] not in (0, 0xFF):
                j += 1
            yield ("text", i, bytes(d[i:j]))
            i = (j + 3) // 4 * 4


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--ops", action="store_true", help="opcode histogram instead of a listing")
    ap.add_argument("--from", dest="start", type=lambda s: int(s, 16))
    ap.add_argument("--len", dest="size", type=lambda s: int(s, 16), default=0x200)
    a = ap.parse_args()
    d = open(a.file, "rb").read()
    end = None if a.start is None else a.start + a.size
    if a.ops:
        c = collections.Counter(e[2] for e in walk(d) if e[0] == "cmd")
        print(" ".join(f"{op:04x}:{n}" for op, n in sorted(c.items())))
        return
    for e in walk(d, a.start, end):
        if e[0] == "cmd":
            print(f"{e[1]:06x} {e[2]:04x} {e[3].hex()}")
        elif e[0] == "text":
            print(f"{e[1]:06x} TEXT {decode(e[2])!r}")
        else:
            print(f"{e[1]:06x} BAD {e[2].hex()}")


if __name__ == "__main__":
    main()
