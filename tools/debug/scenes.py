#!/usr/bin/env python3
"""Write tools/debug/scenes.tsv from the scripts in the ROM: every chapter, ending, logic diagram, credits and menu.

    python -X utf8 tools/debug/scenes.py [--dump]     # --dump only prints what each file's labels hold

Labels group by thousands into chapters (10xxx, 20xxx...); endings are labels ending 990 or higher. A logic
diagram is opcode 0579. Needs work/unpack (tools/unpack.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from scriptdat import labels, walk  # noqa: E402

FILES = {"op": "opening", "ep0": "episode0", "ep1": "episode1", "ep2": "episode2", "ep3": "episode3",
         "kirisaki": "kirisaki", "hitomi": "hitomi", "yuka": "yuka", "ranko": "ranko", "sukima": "sukima"}
CREDITS = []  # the labels that start the staff roll
FRAMES = 2800
LONG = {}  # scene -> frames, where the screen is still black at FRAMES
SWAP = {"kirisaki_54001": "kirisaki_54002", "yuka_79901": "yuka_79902"}  # scene -> the scene to shoot instead, where the label only sets a screen up


def load(name):
    d = (ROOT / "work" / "unpack" / "dat" / f"{name}.dat").read_bytes()
    return d, {i: o for i, o in labels(d) if o}


def scenes():
    out = []
    for key, name in FILES.items():
        d, lab = load(name)
        chapters = {}
        for i in sorted(lab):
            if key in ("op", "sukima") and i < 1000:
                out.append(f"{key}_{i}")
            elif 10000 <= i:
                chapters.setdefault(i // 1000, i)
                if i % 1000 >= 990:
                    out.append(f"{key}_{i}")
        out += [f"{key}_{i}" for i in chapters.values()]
        # first logic-diagram slot (0579) and diagram screen (07D9) in the story; labels below 10000 are shared
        # subroutines that no chapter starts at
        story = sorted((o, i) for i, o in lab.items() if i >= 10000)
        for op in (0x579, 0x7d9):
            hits = [e[1] for e in walk(d) if e[0] == "cmd" and e[2] == op and story and e[1] >= story[0][0]]
            if hits:
                out.append(f"{key}_{[i for o, i in story if o <= hits[0]][-1]}")
    out += CREDITS
    return list(dict.fromkeys(SWAP.get(name, name) for name in out))


def menu_names():
    text = (ROOT / "tools" / "debug" / "warp.lua").read_text(encoding="utf-8")
    block = text.split("local MENUS = {", 1)[1].split("\n}", 1)[0]
    return [line.split("=")[0].strip() for line in block.splitlines() if "base =" in line]


def dump():
    for key, name in FILES.items():
        d, lab = load(name)
        big = sorted(i for i in lab if i >= 10000)
        slots = [e[1] for e in walk(d) if e[0] == "cmd" and e[2] == 0x579]
        chapters = {}
        for i in big:
            chapters.setdefault(i // 1000, []).append(i)
        print(key, "labels<1000:", len([i for i in lab if i < 1000]), "slots:", len(slots),
              "chapters:", {k: (v[0], v[-1]) for k, v in chapters.items()})


def main():
    if sys.argv[1:] == ["--dump"]:
        return dump()
    rows = ["# scene<TAB>proof<TAB>frames. Written by tools/debug/scenes.py; 0=01 is warp.lua's virtual proof."]
    for name in scenes():
        rows.append(f"{name}\t0=01\t{LONG.get(name, FRAMES)}")
    for name in menu_names():
        frames = 5600 if name.startswith("menu") or name in ("shortcut", "backlog", "staffroll") else 2400
        rows.append(f"{name}\t0=01\t{600 if name == 'title' else 2800 if name.startswith('title') else frames}")
    (ROOT / "tools" / "debug" / "scenes.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows) - 1} scenes")


if __name__ == "__main__":
    main()
