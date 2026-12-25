#!/usr/bin/env python3
"""Box measuring: every string filled to its box's exact pixel budget (insert.BOX, BODY, PROFILE) and ending in |,
then a shot of each box. A | that is cut or past the frame means the budget is too wide.

    python -X utf8 tools/debug/measure.py [--only save_slots,notice] [--jobs 10] [--no-build]

Writes build/measure.nds and work/qa/measure/<shot>.png."""
import argparse
import concurrent.futures
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import ndspy.lz10  # noqa: E402
import ndspy.rom  # noqa: E402

import build  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import textfmt  # noqa: E402
from scriptdat import walk  # noqa: E402
from skill import SKILL  # noqa: E402
from torture import exact, lines  # noqa: E402
from view import moved  # noqa: E402

ROM = ROOT / "build" / "measure.nds"
OUT = ROOT / "work" / "qa" / "measure"
SAVE = OUT / "_save" / "hayarigami.dsv"  # written by the dump, so its names are Japanese
NAME = "Wwoooon|"  # 8 letters, 48 px
MESSAGES = {"ep0:6450": 0, "ep0:6ca4": 0}  # torture lines to shoot: message id -> page
BOARD = "-:150;a:6;-:150;x:6;-:90;t48,63:10;-:60;a:12;-:300;"  # a chapter's logic diagram, complete from NODES on
NODES = 2765
# shot: (scene, input after it, NODES, frames[, script, message or box to view])
SHOTS = {
    "save_slots": ("title_load", "", 0, 2400),
    "save_ask": ("menu_save_ask", "", 0, 4400),
    "saved": ("menu_saved", "", 0, 5000),
    "title_ask": ("menu_title_ask", "", 0, 4400),
    "menu_help": ("menu", "", 0, 4000),
    "menu_name": ("menu_name", "", 0, 4300),
    "name_ask": ("menu_name", "-:60;start:6;-:80;left:6;-:30;a:6;-:300;start:6;-:80", 0, 4900),
    "db": ("menu_db", "", 0, 4300),
    "db_all": ("menu_db_all", "", 0, 4300),
    "db_entry": ("menu_db_all_entry", "", 0, 4700),
    "sound": ("title_sound_all", "", 0, 2500),
    "sound_late": ("title_sound_all", "right:6;-:60;right:6;-:60;right:6;-:60", 0, 2700),
    "notice": ("title_select", "", 0, 2900),
    "notice2": ("title_select", "a:6;-:200", 0, 3100),
    "sukima": ("title_select", "a:6;-:200;a:6;-:300;left:6;-:120;a:6;-:300", 0, 3900),
    "slot": ("ep0_10111", "", 0, 2800),
    "keywords": ("ep0_12001", BOARD + "y:6;-:120;a:6;-:150", NODES, 3480),
    "profile": ("ep0_12001", BOARD + "y:6;-:120;y:6;-:150", NODES, 3480),
    "name_prompt": ("op_40", "", 0, 2890, "op", "name_prompt"),
    "message": ("ep0_10001", "", 0, 2890, "ep0", "ep0:6450"),
    "choice": ("ep0_10001", "", 0, 2890, "ep0", "ep0:6ca4"),
}


def full(entry):
    """The entry's text at its box's budget, within its byte field."""
    if "%s" in entry.jp:
        return entry.jp.replace("\u3000", " ")
    if entry.box in ("occult_body", "logic_profile"):
        room = insert.BODY if entry.box == "occult_body" else insert.PROFILE
        return "[n]".join([exact(room)] * (entry.jp.count("[n]") + 1))
    text = NAME if entry.box in ("name", "name_default") else exact(insert.BOX[entry.box][0])
    if entry.max and len(text) > entry.max:
        text = text[:entry.max - 1] + "|"
    lead = "[n]" if entry.jp.startswith("[n]") else ""
    return lead + "[n]".join([text] * (entry.jp.count("[n]") + 1 - bool(lead)))


def command_at(key, box):
    """The offset, in the built script, of the first command that draws a box's text (the string viewer's target)."""
    if box in MESSAGES:  # an id: its page in this build
        return moved(ROM)[key][str(int(box.split(":")[1], 16))][MESSAGES[box]]
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM))
    data = rom.files[rom.filenames.idOf(f"dat/{textfmt.SCRIPTS[key]}.dat")]
    data = ndspy.lz10.decompress(data) if data[:1] == b"\x10" else data
    ops = [op for op, (name, _) in textfmt.ARG_TEXT.items() if name == box]
    return next(e[1] for e in walk(data) if e[0] == "cmd" and e[2] in ops)


def make_save():
    """A save with slot 1 in use, for the slot list."""
    subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(build.ROM), "--out",
                    str(SAVE.parent), "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
                    "--var", "SCENE='menu_saved'", "--frames", "5600"], check=True, stdout=subprocess.DEVNULL)


def shoot(name, scene, after, nodes, frames, key=None, box=None):
    if name == "save_slots" and not SAVE.exists():
        make_save()
    out = OUT / "_run" / name
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(ROM), "--out", str(out),
           "--script", str(ROOT / "tools" / "debug" / "warp.lua"), "--var", f"SCENE='{scene}'",
           "--frames", str(frames)]
    if key:
        cmd += ["--var", f"VIEW='{key}:{command_at(key, box):x}'"]
    if after:
        cmd += ["--var", f"AFTER='{after}'"]
    if nodes:  # patched code and logic boards need the interpreter, slower than the JIT
        cmd += ["--var", f"NODES={nodes}", "--debugger"]
    if name == "save_slots":
        cmd += ["--sav", str(SAVE)]
    done = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    if done.returncode == 0:
        shutil.copy(out / "final.png", OUT / f"{name}.png")
    return name, done.returncode, done.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--no-build", action="store_true")
    a = ap.parse_args()
    if not a.no_build:
        image = build.Image(build.ROM.read_bytes())
        texts = {name: {e.id: full(e) for e in source.entries if e.box != "msg"}
                 for name, source in textfmt.sources(image).items()}
        texts["episode0"].update({i: text for i, text in lines().items() if i in MESSAGES})
        where = insert.apply(image, texts)
        insert.write(ROM, image.pack(), where)
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = [n for n in SHOTS if not a.only or n in a.only.split(",")]
    wanted.sort(key=lambda n: -SHOTS[n][3])  # the longest first, so none runs alone at the end
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        for name, rc, text in pool.map(lambda n: shoot(n, *SHOTS[n]), wanted):
            print(f"{name}: exit {rc}" + (f"\n{text}" if rc else ""), flush=True)
            failed += rc != 0
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    assert latin.text_width(exact(100)) == 100 and latin.text_width(NAME) == insert.NAME
    main()
