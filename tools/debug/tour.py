#!/usr/bin/env python3
"""QA tour: what textqa.py does not see (menus, database, logic boards, chapter openings, endings, staff roll, redrawn
pictures), as sheets for the visual-QA reviewers.

    python -X utf8 tools/debug/tour.py [CASE ...] [--jobs 6] [--rom build/x.nds]
    python -X utf8 tools/debug/tour.py --list

A menu case runs the same input on the English and the Japanese ROM and shows the frames in pairs, English left. A
play case presses A through a chapter opening or ending, English only. A picture sheet pairs the cells of the built ROM
with the dump's. Sheets: work/qa/tour/<case>_<n>.png; a case fails when its emulator does."""
import argparse
import concurrent.futures
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import gfx  # noqa: E402
from measure import NODES  # noqa: E402 (tools/debug is sys.path[0])
from skill import SKILL  # noqa: E402

OUT, RUNS = ROOT / "work" / "qa" / "tour", ROOT / "work" / "qa" / "tour_runs"
SCREEN = (256, 384)
S = "s:1;"  # take a shot


def keys(*names, wait=70):
    """Press each key, wait, shoot. A name can be "a", "right*40" (held) or "t48,63" (a tap)."""
    out = ""
    for name in names:
        key, _, held = name.partition("*")
        out += f"{key}:{held or (10 if key.startswith('t') else 6)};-:{wait};{S}"
    return out


# case: (scene, input after it, frame from which every story flag reads as set)
MENUS = {
    "title": ("title_menu", S, 0),
    "newgame": ("title_newgame", S + keys("a", "a", "a", wait=300), 0),
    "select": ("title_select", S + keys("a", wait=200) + keys("a", wait=200) + keys(*["right"] * 9, wait=90), 0),
    "select_story": ("title_select", S + keys("a", wait=200) + keys("a", wait=300) + keys("left", wait=120) +
                     keys("a", wait=300), 0),
    "sound": ("title_sound_all", S + keys("right", "right", "right", "a"), 0),
    "sound_locked": ("title_sound", S + keys("down", "down", "right", "a"), 0),
    "load": ("title_load", S + keys("a", wait=200), 0),
    "option": ("title_option", S + keys("down", "down", "down", "down", "down"), 0),
    "menu": ("menu", S + keys("down", "down", "down", "left", "up", "up", "up", "up"), 0),
    "save": ("menu_saved", S + keys("a", "a", wait=200), 0),
    "save_ask": ("menu_save_ask", S, 0),
    "ingame_load": ("menu_load", S + keys("a", wait=200), 0),
    "delete": ("menu_delete", S + keys("a", wait=200), 0),
    "ingame_option": ("menu_option", S, 0),
    "ingame_select": ("menu_select", S, 0),
    "tree": ("menu_tree", S + keys("down", "down", "right"), 0),
    "database": ("menu_db", S + keys("down", "right", "right"), 0),
    "database_all": ("menu_db_all", S + keys(*["right"] * 11), 0),
    "database_entry": ("menu_db_all_entry", S + keys("down*60", "down*60", "down*60", "b", wait=120), 0),
    "name": ("menu_name", S + "-:60;" + keys("start", wait=80) + "left:6;-:30;" + keys("a", wait=300) +
             keys("start", wait=80), 0),
    "title_ask": ("menu_title_ask", S, 0),
    "shortcut": ("shortcut", S, 0),
    "backlog": ("backlog", S + keys("up", "up", "up"), 0),
    "name_entry": ("op_40", "".join(keys("a", wait=90) for _ in range(11)), 0),
}
# chapters with a logic board: the board complete, moved about, then its keyword list and a profile
# one scene for each of the ten diagrams (07D8 1-3, 101, 102, 201, 202, 301, 401, 501, 601); ranko has none
BOARDS = ["ep0_12001", "ep0_17001", "ep0_15011", "ep1_20021", "ep1_21001", "ep2_31001", "ep2_36101", "ep3_40011",
          "kirisaki_51001", "hitomi_60011", "yuka_71000"]
# the message types itself out first (English takes longer), then the menu, its logic entry, the board
BOARD = "-:500;a:6;-:500;x:6;-:120;t48,63:10;-:90;a:12;-:300;"
for board in BOARDS:
    MENUS[f"board_{board}"] = (board, BOARD + S + keys("right*40", "down*40", "left*40", "y", "a", "b", "y", wait=150) +
                               keys("y", wait=150), NODES)
# frames of A presses after the scene is up, a shot every 90
PLAYS = {name: 4200 for name in """op_1 op_21 op_40 ep0_10001 ep0_18001 ep0_17001 ep1_20001 ep1_29000 ep1_29999
    ep2_30001 ep2_39000 ep3_40001 ep3_49000 ep3_42000 kirisaki_50001 kirisaki_54002 hitomi_60001 hitomi_69001 yuka_70001
    yuka_79902 ranko_80001 ranko_80091 sukima_201 sukima_210 sukima_218 sukima_301""".split()}
STAFF = 26000  # frames to the end of the staff roll
LABEL = 14


def emulate(rom, out, scene, after, frames, extra):
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(out), "--script",
           str(ROOT / "tools" / "debug" / "warp.lua"), "--var", f"SCENE='{scene}'", "--frames", str(frames),
           "--timeout", "1200", *extra]
    if after:
        cmd += ["--var", f"AFTER='{after.rstrip(';')}'"]
    done = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace")
    return "" if done.returncode == 0 else f"exit {done.returncode}: {done.stdout[-300:]}"


def paste(tiles, columns, path):
    """tiles: [(label, picture)] -> one labelled sheet."""
    w, h = max(p.width for _, p in tiles) + 4, max(p.height for _, p in tiles) + LABEL + 4
    sheet = Image.new("RGB", (columns * w, -(-len(tiles) // columns) * h), (70, 0, 70))
    draw = ImageDraw.Draw(sheet)
    for n, (label, picture) in enumerate(tiles):
        x, y = n % columns * w, n // columns * h
        draw.text((x + 2, y + 1), label, (255, 255, 0))
        sheet.paste(picture.convert("RGB"), (x, y + LABEL))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def clear(prefix):
    for old in OUT.glob(f"{prefix}_[0-9]*.png"):
        old.unlink()


def distinct(folder, pattern, crop, start=0):
    """[(name, picture)] of a run's shots, without those that repeat the one before."""
    out, last = [], None
    for path in sorted(folder.glob(pattern)):
        picture = Image.open(path).convert("RGB").crop((0, 0, *crop))
        if int(path.stem[1:]) >= start and picture.tobytes() != last:
            out.append((path.stem, picture))
            last = picture.tobytes()
    return out


def menu(name, rom):
    scene, after, nodes = MENUS[name]
    extra = ["--var", f"NODES={nodes}", "--debugger"] if nodes else []
    base = 2400 if scene.startswith("title") or nodes or scene.startswith("op") else 4900
    length = base + sum(int(step.split(":")[1]) for step in after.split(";") if step)
    sides = {}
    for side, image in (("EN", rom), ("JP", build.ROM)):
        error = emulate(image, RUNS / name / side, scene, after, length, extra)
        if error:
            return f"{side} {error}"
        sides[side] = {p.stem: Image.open(p).convert("RGB").crop((0, 0, *SCREEN))
                       for p in sorted((RUNS / name / side).glob("s[0-9]*.png"))}
    if len(sides["EN"]) != after.count(S) or sides["EN"].keys() != sides["JP"].keys():
        return f"{len(sides['EN'])} and {len(sides['JP'])} shots of {after.count(S)}"
    clear(f"menu_{name}")
    tiles, last = [], None
    for stem in sides["EN"]:
        pair = [sides[side][stem] for side in sides]
        if [p.tobytes() for p in pair] != last:
            tiles += [(f"{side} {stem}", p) for side, p in zip(sides, pair)]
        last = [p.tobytes() for p in pair]
    for n in range(0, len(tiles), 6):
        paste(tiles[n:n + 6], 6, OUT / f"menu_{name}_{n // 6 + 1}.png")
    return ""


def play(name, rom):
    folder = RUNS / f"play_{name}"
    error = emulate(rom, folder, name, "down:4;-:6;a:4;-:16;" * (PLAYS[name] // 30), PLAYS[name] + 1700, ["--shot-every", "90"])
    if error:
        return error
    clear(f"play_{name}")
    tiles = distinct(folder, "f[0-9]*.png", SCREEN, 1500)
    for n in range(0, len(tiles), 12):
        paste(tiles[n:n + 12], 6, OUT / f"play_{name}_{n // 12 + 1}.png")
    return ""


def staff(_, rom):
    folder = RUNS / "staffroll"
    error = emulate(rom, folder, "staffroll", "", STAFF, ["--shot-every", "130"])
    if error:
        return error
    clear("staffroll")
    tiles = distinct(folder, "f[0-9]*.png", (256, 192), 4500)
    for n in range(0, len(tiles), 28):
        paste(tiles[n:n + 28], 7, OUT / f"staffroll_{n // 28 + 1}.png")
    return ""


def pictures(_, rom):
    """Every redrawn cell, from the built ROM and from the dump."""
    new, old = build.Image(Path(rom).read_bytes()).files, build.Image(build.ROM.read_bytes()).files
    groups = {}
    for path in sorted(gfx.ART.rglob("*.png")):
        name, cell = path.name.split(".")[:2]
        pair = []
        for side, files in (("EN", new), ("JP", old)):
            picture = gfx.load(files, name).picture(int(cell))
            back = Image.new("RGBA", picture.size, (70, 90, 120, 255))
            pair.append((f"{side} {name}.{cell}", Image.alpha_composite(back, picture)))
        height = pair[0][1].height
        groups.setdefault((path.parent.name, "s" if height <= 40 else "m" if height <= 70 else "l"), []).append(pair)
    shape = {"s": (40, 4), "m": (24, 6), "l": (9, 6)}  # pairs on a sheet, columns
    for old_sheet in OUT.glob("picture_*.png"):
        old_sheet.unlink()
    for (group, kind), pairs in groups.items():
        count, columns = shape[kind]
        for n in range(0, len(pairs), count):
            paste([t for pair in pairs[n:n + count] for t in pair], columns,
                  OUT / f"picture_{group}_{kind}{n // count + 1}.png")
    return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="*")
    ap.add_argument("--rom", type=Path, default=build.OUT)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    cases = {"staffroll": staff, "pictures": pictures} | {f"play_{n}": play for n in PLAYS} | {n: menu for n in MENUS}
    if a.list:
        print("\n".join(cases))
        return 0
    chosen = a.cases or list(cases)
    if not a.cases:
        shutil.rmtree(OUT, ignore_errors=True)
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        jobs = {pool.submit(cases[c], c.removeprefix("play_"), a.rom): c for c in chosen}
        for job in concurrent.futures.as_completed(jobs):
            error = job.result()
            failed += bool(error)
            print(f"{jobs[job]}: {error or 'ok'}", flush=True)
    print(f"{len(chosen)} cases, {failed} failed, {len(list(OUT.glob('*.png')))} sheets in {OUT}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
