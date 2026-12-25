#!/usr/bin/env python3
"""Phase 5 gate: the marker ROM builds and boots with an id in every string, every text group has a measured box with
a shot, and docs/boxes.tsv, the build's pixel budgets and the English script agree.

    python -X utf8 tools/boxes_check.py [--reshoot]

Shots live in work/qa/measure (gitignored): they are taken again (about two minutes) when one is missing or when the
code that draws or fits text changed since. Exits 1 on any failure."""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402
import textfmt  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
BOXES = ROOT / "docs" / "boxes.tsv"
TEXT = ROOT / "work" / "qa" / "boxes_text.tsv"
STAMP = ROOT / "work" / "qa" / "measure" / "stamp.txt"
MARKER = ROOT / "build" / "marker.nds"
DRAWS = ["asm/vwf.s", "fonts/latin.txt", "tools/hooks.py", "tools/insert.py", "tools/latin.py", "tools/nftr.py",
         "tools/textfmt.py", "tools/debug/measure.py", "tools/debug/torture.py", "tools/debug/warp.lua"]
OTHER = {"msg": insert.LINE, "choice": insert.CHOICE, "occult_body": insert.BODY, "logic_profile": insert.PROFILE}
CHOICE = re.compile(r"\[choice:[^\]]*\](.*?)\[/choice\]", re.S)
CODE = re.compile(r"\[[^\]]*\]")


def rows():
    """docs/boxes.tsv as {group: [wrap, line_max, shot, note]}."""
    lines = [x for x in BOXES.read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    return {x.split("\t")[0]: x.split("\t")[1:] for x in lines}


def drawn(text):
    return CODE.sub("", text.replace("[n]", "\\n").replace("[p]", "\\n"))


def export(sources, english):
    """The text list boxes.py reads: a message's choices are strings of their own box."""
    out = []
    for name, source in sources.items():
        for e in source.entries:
            en = english.get(name, {}).get(e.id, "")
            out.append(f"{e.id}\t{e.box}\t{drawn(CHOICE.sub('', e.jp))}\t{drawn(CHOICE.sub('', en))}")
            for i, jp in enumerate(CHOICE.findall(e.jp)):
                picks = CHOICE.findall(en)
                out.append(f"{e.id}#c{i}\tchoice\t{drawn(jp)}\t{drawn(picks[i]) if i < len(picks) else ''}")
    TEXT.parent.mkdir(parents=True, exist_ok=True)
    TEXT.write_text("\n".join(out) + "\n", encoding="utf-8")
    return {x.split("\t")[1] for x in out}


def budgets(boxes, groups):
    """Mismatches between the table, the build's numbers and the groups the script uses."""
    numbers = {**{box: width for box, (width, _) in insert.BOX.items()}, **OTHER}
    bad = [f"{g}: no row in docs/boxes.tsv" for g in sorted(groups - boxes.keys())]
    bad += [f"{g}: a box no string uses" for g in sorted((boxes.keys() | numbers.keys()) - groups)]
    bad += [f"{g}: {boxes[g][1]} px in docs/boxes.tsv, {numbers.get(g)} in tools/insert.py"
            for g in sorted(groups & boxes.keys()) if boxes[g][1] != str(numbers.get(g))]
    return bad


def unmarked(sources):
    """Strings whose marker text does not start with their id (formats, and names: 8 letters, excepted)."""
    out = []
    for source in sources.values():
        for e in source.entries:
            short = e.id.split(":", 1)[1].split(":")[0]
            if "%s" not in e.jp and short not in marker.mark(e, 2.0):
                out.append(e.id)
    return out


def digest():
    h = hashlib.sha1()
    for path in DRAWS:
        h.update((ROOT / path).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reshoot", action="store_true")
    a = ap.parse_args()
    sources = textfmt.sources(build.Image(build.ROM.read_bytes()))
    boxes = rows()
    bad = budgets(boxes, export(sources, insert.english()))
    bad += [f"{i}: marker text without its id" for i in unmarked(sources)[:20]]
    print("\n".join(bad) or f"{len(boxes)} boxes match tools/insert.py; every string carries its id", flush=True)

    building = subprocess.Popen(PY + [str(ROOT / "tools" / "marker.py")], stdout=subprocess.DEVNULL)
    shots = [ROOT / row[2] for row in boxes.values()]
    fresh = STAMP.exists() and STAMP.read_text(encoding="utf-8").strip() == digest()
    if a.reshoot or not fresh or not all(shot.exists() for shot in shots):
        if subprocess.call(PY + [str(ROOT / "tools" / "debug" / "measure.py")]):
            building.wait()
            sys.exit("measure.py failed: no shots to check")
        STAMP.write_text(digest() + "\n", encoding="utf-8")

    fails = [bool(bad)]
    fails.append(subprocess.call(PY + [f"{SKILL}/scripts/boxes.py", str(TEXT), str(BOXES), "--root", str(ROOT)]))
    fails.append(building.wait())
    if not fails[-1]:
        fails.append(subprocess.call(PY + [f"{SKILL}/scripts/emu.py", str(MARKER), "--out",
                                           str(ROOT / "work" / "qa" / "marker_smoke"), "--route",
                                           str(ROOT / "tools" / "routes" / "boot.txt"), "--smoke"]))
    print("boxes_check:", "FAILED" if any(fails) else "passed")
    sys.exit(1 if any(fails) else 0)


if __name__ == "__main__":
    main()
