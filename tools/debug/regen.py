#!/usr/bin/env python3
"""Phase 2 check and state library: every scene from a cold boot, edited saves, and the string viewer.

    python -X utf8 tools/debug/regen.py [--rom rom/hayarigami.nds] [--jobs 8] [--resume] [--no-scenes]

Runs the skill's scene_states.py over tools/debug/scenes.tsv into work/states, then edits the save the menu_saved
scene wrote (tools/debug/save.py) onto other chapters and boots each through Continue, then shoots three messages
through the string viewer. A run whose emulator crashes (the sequel's JIT dies on logic-diagram screens) is run
again with --debugger (interpreter). Exit 0 only when everything passes."""
import argparse
import concurrent.futures
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(f"{SKILL}/scripts")
import scene_states  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
CRASH = 0xC0000005
SAVE_CASES = ["ep1_20001", "ep2_30001", "ep3_40001", "kirisaki_50001", "ranko_80001"]
# title -> Continue -> slot 1 -> confirm
LOAD_ROUTE = "900 -;6 a;400 -;10 t192,43;60 -;10 a;400 -;10 a;200 -;8 left;20 -;8 a;900 -"
VIEW_IDS = ["ep0:243c", "ep0:3464", "ep0:805c"]

_run = scene_states.emu_run


def emu_run(rom, out, *args):
    # emulators run at idle priority: on a busy machine a run can starve far past emu.py's 300 s default
    args = (*args, "--timeout", "2400")
    rc, text = _run(rom, out, *args)
    if rc == CRASH:
        rc, text = _run(rom, out, *args, "--debugger")
    return rc, text


scene_states.emu_run = emu_run


def regen(extra):
    """scene_states.py's own main; it exits non-zero on any miss."""
    try:
        return scene_states.main(["regen", str(ROOT / "tools" / "debug" / "scenes.tsv"), "--warp",
                                  str(ROOT / "tools" / "debug" / "warp.lua"), "--out",
                                  str(ROOT / "work" / "states"), *extra]) or 0
    except SystemExit as e:
        return e.code


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(ROOT / "rom" / "hayarigami.nds"))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--no-scenes", action="store_true", help="only the save cases and the viewer")
    a = ap.parse_args()
    if not (ROOT / "work" / "unpack" / "dat" / "opening.dat").exists():  # the viewer reads the unpacked scripts
        subprocess.run(PY + [str(ROOT / "tools" / "unpack.py")], check=True)
    extra = ["--rom", a.rom, "--jobs", str(a.jobs)] + (["--resume"] if a.resume else [])
    if not a.no_scenes and regen(extra):
        sys.exit("regen: scenes failed")

    base = ROOT / "work" / "states" / "_run" / "menu_saved" / "hayarigami.dsv"
    saves = ROOT / "work" / "saves"
    for scene in SAVE_CASES:
        subprocess.run(PY + [str(ROOT / "tools" / "debug" / "save.py"), str(base), str(saves / f"case_{scene}.dsv"),
                             "--scene", scene], check=True)

    def save_case(scene):
        out = ROOT / "work" / "states" / "_sav" / f"case_{scene}"
        rc, text = emu_run(a.rom, str(out), "--sav", str(saves / f"case_{scene}.dsv"), "--route-str", LOAD_ROUTE,
                           "--script", str(ROOT / "tools" / "debug" / "warp.lua"), "--var", "SCENE_FLAG=0",
                           "--var", "SCENE_VAL=1", "--var", f"EXPECT={scene.rsplit('_', 1)[1]}", "--smoke")
        return scene_states.why(rc, text, str(out))

    misses = []
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        for scene, why in zip(SAVE_CASES, pool.map(save_case, SAVE_CASES)):
            print(f"save {scene}: {why or 'ok'}", flush=True)
            misses += [scene] if why else []
    if misses:
        sys.exit(f"regen: save cases failed: {' '.join(misses)}")
    if subprocess.run(PY + [str(ROOT / "tools" / "debug" / "view.py"), *VIEW_IDS, "--rom", a.rom,
                            "--out", str(ROOT / "work" / "states" / "_view")]).returncode:
        sys.exit("regen: string viewer failed")
    print("regen ok")


if __name__ == "__main__":
    main()
