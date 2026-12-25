#!/usr/bin/env python3
"""arm9 strings the code reads itself (a fixed-length copy) instead of passing on their pointer: relocating or
growing one breaks it, so each needs a byte limit in textfmt.COPIED. Needs work/re/arm9.s (tools/debug/listing.py).

    python -X utf8 tools/debug/inline_reads.py"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import textfmt  # noqa: E402

LOOK = 14  # instructions followed after the literal load
SAFE = set()  # ids whose inline read is harmless


def main():
    data = build.Image(build.ROM.read_bytes()).arm9
    ids = {0x02000000 + int(e.id.split(":")[1], 16): e for e in textfmt.Arm9(data).entries}
    lines = (ROOT / "work" / "re" / "arm9.s").read_text(encoding="utf-8").split("\n")
    hits = 0
    for i, line in enumerate(lines):
        m = re.search(r"ldr\s+(\w+), \[pc.*=0x([0-9a-f]{8})", line)
        entry = m and ids.get(int(m[2], 16))
        if not entry:
            continue
        reg = m[1]
        for later in lines[i + 1:i + 1 + LOOK]:
            text = re.sub(r"\s+", " ", later[17:].split(";")[0])
            if re.search(rf"\bldr\w* \w+, \[{reg}\b|\bldm\w* {reg}\b", text):
                known = int(entry.id.split(":")[1], 16) in textfmt.COPIED or entry.id in SAFE
                print(line[:8], entry.id, entry.jp, "|", text, "" if known else "  <- NOT in textfmt.COPIED")
                hits += not known
                break
            if re.search(rf"\b(mov|ldr|add|sub|pop)\w* {reg}\b", text) or re.search(r"\b(bl|bx|b) ", text):
                break
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
