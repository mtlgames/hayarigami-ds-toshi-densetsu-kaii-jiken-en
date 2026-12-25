#!/usr/bin/env python3
"""Full ARM listing of the unpacked arm9 -> work/re/arm9.s, with literal values and a caller index.

    python -X utf8 tools/debug/listing.py              # write the listing
    python -X utf8 tools/debug/listing.py f 2015eb0    # print the function holding an address
    python -X utf8 tools/debug/listing.py x 2015eb0    # callers (bl/b) and literal-pool words equal to an address

Functions are split at every bl target."""
import re
import struct
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
ARM9 = ROOT / "work" / "re" / "arm9.dec.bin"
OUT = ROOT / "work" / "re" / "arm9.s"
BASE = 0x02000000
CODE_END = 0x60000


def write():
    import capstone
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROOT / "rom" / "hayarigami.nds"))
    data = ndspy.codeCompression.decompress(rom.arm9)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    ARM9.write_bytes(data)
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    md.skipdata = True
    lines, targets = [], set()
    for ins in md.disasm(data[:CODE_END], BASE):
        word = struct.unpack_from("<I", data, ins.address - BASE)[0] if ins.size == 4 else 0
        text = f"{ins.mnemonic} {ins.op_str}"
        m = re.search(r"\[pc(?:, #(-?0x[0-9a-f]+|-?\d+))?\]", text)
        if m:
            at = ins.address + 8 + int(m[1] or "0", 0) - BASE
            if 0 <= at < len(data) - 3:
                text += f"  ; ={struct.unpack_from('<I', data, at)[0]:#010x}"
        if ins.mnemonic in ("bl", "blx") and ins.op_str.startswith("#"):
            targets.add(int(ins.op_str[1:], 16))
        lines.append((ins.address, word, text))
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for addr, word, text in lines:
            if addr in targets:
                f.write(f"\n== {addr:08x}\n")
            f.write(f"{addr:08x} {word:08x} {text}\n")
    print(OUT, len(lines), "instructions,", len(targets), "functions")


def function(addr):
    block = ""
    for chunk in OUT.read_text(encoding="utf-8").split("\n== ")[1:]:
        if int(chunk[:8], 16) > addr:
            break
        block = chunk
    print("== " + block)


def xref(addr):
    current = "?"
    for line in OUT.read_text(encoding="utf-8").splitlines():
        if line.startswith("== "):
            current = line[3:]
        elif re.search(rf"\bb\w* #0x{addr:x}\b", line) or f"=0x{addr:08x}" in line:
            print(f"in {current}: {line}")
    data = ARM9.read_bytes()
    for i in range(CODE_END, len(data) - 3, 4):
        if struct.unpack_from("<I", data, i)[0] == addr:
            print(f"data word at {BASE + i:08x}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        write()
    else:
        for a in sys.argv[2:]:
            {"f": function, "x": xref}[sys.argv[1]](int(a, 16))
