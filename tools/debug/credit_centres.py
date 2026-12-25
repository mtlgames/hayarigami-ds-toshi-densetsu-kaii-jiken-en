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


def ink_of(sheet, cell):
    p = np.array(sheet.picture(cell).convert("RGBA"))
    return (p[..., 3] > 0) & (p[..., :3].max(2) > 120)


def rows(sheet, cell):
    """(middle y, left, right) of each line of ink."""
    ink = ink_of(sheet, cell)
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
    for n in range(22):  # from end022 on: the pictures behind the roll
        name = f"end{n:03}"
        try:
            old, new = (gfx.Sheet(ndsgfx.decompress(files[f"g2d/{name}.tx2"])) for files in (before, after))
        except KeyError:
            continue
        for cell in range(len(old.cells)):
            theirs = ink_of(old, cell)
            for y, left, right in rows(new, cell):
                line = np.where(theirs[max(0, y - 4):y + 5].any(0))[0]  # the Japanese at the same height
                if not len(line):
                    continue
                line = line + old.corner.get(cell, (0, 0))[0]
                if abs(left + right - line[0] - line[-1]) > 6:
                    print(f"{name}.{cell} y {y}: JP {line[0]}-{line[-1]}, EN {left}-{right}, "
                          f"{(left + right - line[0] - line[-1]) // 2:+} px")


if __name__ == "__main__":
    main()
