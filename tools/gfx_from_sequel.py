#!/usr/bin/env python3
"""Redrawn pictures of the sequel (../hayarigami-2-ds-toshidensetsu-kaii-jiken-en, read only) for cells both games share.

    python -X utf8 tools/gfx_from_sequel.py [--write]

Compares every cell the sequel has redrawn (its gfx/out/GROUP/NAME.K.png) with every cell of this game: the same
original pixels mean the same Japanese, so the sequel's English picture fits. Lists the matches, and the near ones (same
image name and size, some pixels differ), whose generator is worth copying. --write puts the matches in
gfx/out/sequel/."""
import argparse
import concurrent.futures
import shutil
import sys
from pathlib import Path

import numpy as np

import build
import gfx
import ndsgfx

SEQUEL = gfx.ROOT.parent / "hayarigami-2-ds-toshidensetsu-kaii-jiken-en"


def cells(job):
    """[(cell, size, pixels)] of one packed image; [] when it is no picture."""
    name, data = job
    try:
        sheet = gfx.Sheet(ndsgfx.decompress(data))
    except (KeyError, IndexError, ValueError):
        return name, []
    return name, [(k, *(lambda im: (im.size, im.tobytes()))(sheet.picture(k)))
                  for k in range(len(sheet.cells)) if sheet.cells[k][1]]


def read(rom, suffix, names=None):
    image = build.Image(rom.read_bytes())
    jobs = [(Path(p).stem, image.rom.files[fid]) for p, fid in image.ids.items()
            if p.startswith("g2d/") and p.endswith(suffix) and (names is None or Path(p).stem in names)]
    with concurrent.futures.ProcessPoolExecutor() as pool:
        return dict(pool.map(cells, jobs, chunksize=8))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    write = ap.parse_args().write
    drawn = {(p.name.split(".")[0], int(p.name.split(".")[1])): p for p in (SEQUEL / "gfx" / "out").rglob("*.png")}
    theirs = read(SEQUEL / "rom" / "hayarigami2.nds", ".txp", {name for name, _ in drawn})
    ours = read(build.ROM, ".tx2")
    known = {(size, px): (name, k) for name, got in theirs.items() for k, size, px in got if (name, k) in drawn}
    own = {tuple(p.name.split(".")[:2]) for p in gfx.ART.rglob("*.png") if p.parent.name != "sequel"}
    same, near = [], []
    for name, got in ours.items():
        for k, size, px in got:
            if (name, str(k)) in own:
                continue  # this repo's generators draw it
            if (size, px) in known:
                same.append((name, k, drawn[known[size, px]]))
            elif (name, k) in drawn:
                other = next((p for j, s, p in theirs.get(name, []) if j == k and s == size), None)
                if other:
                    a, b = (np.frombuffer(x, np.uint8).reshape(-1, 4) for x in (px, other))
                    near.append((name, k, f"{(a != b).any(1).mean():.0%}"))
    out = gfx.ART / "sequel"
    files = build.Image(build.ROM.read_bytes()).files
    for name in sorted({n for n, _, _ in same}):
        cells_of = {k: p for n, k, p in same if n == name}
        try:
            gfx.redraw((files[f"g2d/{name}.tx2"], cells_of))
        except ValueError as e:  # its tiles are shared with a cell only this game draws: redraw the whole image
            print(f"{name}: not taken, cells {sorted(cells_of)}: {str(e).split(': ', 1)[-1]}")
            continue
        for k, path in cells_of.items():
            if write:
                out.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, out / f"{name}.{k}.png")
    print(f"{len(same)} cells the same:", *(f"{n}.{k}<-{p.parent.name}/{p.stem}" for n, k, p in same))
    print(f"{len(near)} cells with the same name and size, pixels differing:", *(f"{n}.{k}:{d}" for n, k, d in near))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
