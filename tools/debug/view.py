#!/usr/bin/env python3
"""String viewer: draw any script message in the game's own box and shoot it.

    python -X utf8 tools/debug/view.py ep0:11a8 ep0:1214 [--rom build/x.nds] [--out work/qa/view]
    python -X utf8 tools/debug/view.py --file ep0 --from 0x1000 --to 0x2000

A string id is "<file key>:<hex offset of its message-start command (0003) in the dump's unpacked script>", also for
a built ROM (the build records where it put each message in ROM.moved.json). Any offset inside a message is accepted
and mapped to its start. Shots: OUT/<file>_<first id>/vNNNN.png plus ids.tsv (page 2 of a message is id#2);
--jobs emulators at a time, one per --block pages of one file."""
import argparse
import bisect
import concurrent.futures
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from scenes import FILES  # noqa: E402  (tools/debug is sys.path[0])
from scriptdat import labels, walk  # noqa: E402
from skill import SKILL  # noqa: E402

# scene the viewer starts from, where the file's first label plays a movie or the staff roll
START = {}


def messages(key):
    """Offsets of every 0003 command of a script file, and its first chapter label."""
    d = (ROOT / "work" / "unpack" / "dat" / f"{FILES[key]}.dat").read_bytes()
    found = [e[1] for e in walk(d) if e[0] == "cmd" and e[2] == 3]
    lab = sorted(i for i, o in labels(d) if o and i >= 10000) or sorted(i for i, o in labels(d) if o and i < 1000)
    return found, lab[0]


def moved(rom):
    """Where the build put each message ({key: {id offset: [page offsets]}}), None for the dump."""
    data = Path(rom).read_bytes()
    sha1 = hashlib.sha1(data).hexdigest()
    if sha1 in (ROOT / "rom.sha1").read_text(encoding="utf-8").lower():
        return None
    side = Path(rom).with_suffix(".moved.json")
    if not side.exists():
        sys.exit(f"{side} is missing: rebuild {rom}")
    side = json.loads(side.read_text(encoding="utf-8"))
    if side["sha1"] != sha1:
        sys.exit(f"{rom} is not the build its .moved.json describes: rebuild it")
    return side["moved"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--file", choices=list(FILES))
    ap.add_argument("--from", dest="lo", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--to", dest="hi", type=lambda s: int(s, 0), default=1 << 30)
    ap.add_argument("--rom", default=str(ROOT / "rom" / "hayarigami.nds"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "view"))
    ap.add_argument("--block", type=int, default=20, help="pages per emulator run")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    wanted = {}
    for ident in a.ids:
        key, off = ident.split(":")
        found, _ = messages(key)
        i = bisect.bisect(found, int(off, 16)) - 1
        if i < 0:
            sys.exit(f"{ident}: before the first message")
        wanted.setdefault(key, []).append(found[i])
    if a.file:
        wanted.setdefault(a.file, []).extend(o for o in messages(a.file)[0] if a.lo <= o < a.hi)
    if not wanted:
        ap.error("no ids")
    places = moved(a.rom)
    jobs = []
    for key, offs in wanted.items():
        label = START.get(key) or messages(key)[1]
        pages = []  # (shown id, offset in this ROM's script)
        for o in offs:
            where = [o] if places is None else places[key].get(str(o))
            if where is None:
                print(f"{key}:{o:x}: no text, skipped")
                continue
            pages += [(f"{key}:{o:x}" + (f"#{n}" if n > 1 else ""), at) for n, at in enumerate(where, 1)]
        jobs += [(key, label, pages[i:i + a.block]) for i in range(0, len(pages), a.block)]

    def run(job):
        key, label, block = job
        out = Path(a.out) / block[0][0].replace(":", "_").replace("#", "_p")
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("v*.png"):
            old.unlink()
        (out / "ids.tsv").write_text("".join(f"v{n:04d}.png\t{i}\n" for n, (i, _) in enumerate(block, 1)),
                                     encoding="utf-8")
        view = ",".join(f"{key}:{at:x}" for _, at in block)
        done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", a.rom, "--out", str(out),
                               "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
                               "--var", f"SCENE='{key}_{label}'", "--var", f"VIEW='{view}'",
                               "--frames", str(2600 + 240 * len(block) + 40), "--smoke"],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        missing = len(block) - len(list(out.glob("v*.png")))
        return out, done.returncode or (1 if missing else 0), done.stdout

    failed = 0
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        for out, rc, text in pool.map(run, jobs):
            print(f"{out}: exit {rc}" + (f"\n{text}" if rc else ""), flush=True)
            failed += rc != 0
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
