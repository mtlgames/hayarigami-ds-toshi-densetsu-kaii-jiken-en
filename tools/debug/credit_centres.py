#!/usr/bin/env python3
"""List the staff roll lines whose ink is not centred where the Japanese line was (more than 3 px off).

    python -X utf8 tools/debug/credit_centres.py [--rom build/hayarigami_en.nds]

Positions are pixels from the cell's origin, read from the sprites as each ROM places them (gfx.load() would move the
original's sprites too). end015.2 is meant to be off: its lines meet at their colons."""
import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import gfx  # noqa: E402
import ndsgfx  # noqa: E402


def rows(sheet, cell):
    """(middle y, left, right) of each line of ink."""
    p = np.array(sheet.picture(cell).convert("RGBA"))
    ink = (p[..., 3] > 0) & (p[..., :3].max(2) > 120)
    lines, y = [], 0
    filled = ink.any(1)
    while y < len(filled):
        if filled[y]:
            end = y
            while end < len(filled) and filled[end:end + 3].any():
                end += 1
            xs = np.where(ink[y:end].any(0))[0] + sheet.corner.get(cell, (0, 0))[0]
            lines.append(((y + end) // 2, int(xs[0]), int(xs[-1])))
            y = end
        y += 1
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, default=ROOT / "build" / "hayarigami_en.nds")
    a = ap.parse_args()
    before = build.Image(build.ROM.read_bytes()).files
    after = build.Image(a.rom.read_bytes()).files
    for n in range(36):
        name = f"end{n:03}"
        try:
            old, new = (gfx.Sheet(ndsgfx.decompress(files[f"g2d/{name}.tx2"])) for files in (before, after))
        except KeyError:
            continue
        for cell in range(len(old.cells)):
            theirs = rows(old, cell)
            for y, left, right in rows(new, cell):
                near = min(theirs, key=lambda t: abs(t[0] - y), default=None)
                if near and abs(near[0] - y) < 7 and abs(left + right - near[1] - near[2]) > 6:
                    print(f"{name}.{cell} y {y}: JP {near[1]}-{near[2]}, EN {left}-{right}, "
                          f"{(left + right - near[1] - near[2]) // 2:+} px")


if __name__ == "__main__":
    main()
