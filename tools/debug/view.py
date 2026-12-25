#!/usr/bin/env python3
"""String viewer: draw any script message in the game's own box and shoot it.

    python -X utf8 tools/debug/view.py ep0:11a8 ep0:1214 [--rom build/x.nds] [--out work/qa/view]
    python -X utf8 tools/debug/view.py --file ep0 --from 0x1000 --to 0x2000

A string id is "<file key>:<hex offset of its message-start command (0003) in the dump's unpacked script>", also for
a built ROM (the build records where it put each message in ROM.moved.json). Any offset inside a message is accepted
and mapped to its start. Shots: OUT/<file>_<first id>/vNNNN.png plus ids.tsv (page 2 of a message is id#2);
--jobs emulators at a time, one per --block pages of one file. textqa.py runs it over the whole script and compares
the shots with the text."""
import argparse
import bisect
import concurrent.futures
import dataclasses
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
from scenes import FILES  # noqa: E402  (tools/debug is sys.path[0])
from scriptdat import labels, walk  # noqa: E402
from skill import SKILL  # noqa: E402

# scene the viewer starts from, where the file's first label plays a movie or the staff roll
START = {}
FADES = (0x00D8, 0x02BD)  # text colour, screen brightness: a title card fades itself out with them
MOVES = (0x00D4, 0x0524)  # the text goes to another place or to the bottom screen
CHOICE, ANSWER = 0x0068, 0x0072  # a choice; the branch on its answer (some choice messages have no 0004 before it)
WAIT, SHOW = 1500, 240  # most frames warp.lua gives a page; frames of a common one


@dataclasses.dataclass
class Page:
    id: str      # id of the message, "#2" for its second page
    key: str
    at: int      # its 0003 command in this ROM's script
    stop: int    # where the viewer stops: its end, or the fade that ends a title card
    end: int     # its 0004 or 0072
    choice: bool
    spoils: bool  # it moves or fades the text, also of the pages after it: last of its emulator run

    def spec(self):
        return f"{self.key}:{self.at:x}-{self.stop:x}" + "?" * self.choice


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


def scripts(rom):
    """{file key: unpacked script bytes} of a ROM."""
    files = build.Image(Path(rom).read_bytes()).files
    return {key: files[f"dat/{name}.dat"] for key, name in FILES.items()}


def page(ident, key, data, at):
    stop, choice, spoils = None, False, False
    for event in walk(data, at):
        if event[0] == "text":
            stop = None
        elif event[0] == "cmd":
            if event[2] in (4, ANSWER):
                return Page(ident, key, at, stop or event[1], event[1], choice, spoils)
            choice |= event[2] == CHOICE
            spoils |= event[2] in FADES + MOVES
            if event[2] in FADES and stop is None:
                stop = event[1]
    raise ValueError(f"{ident}: no message end")


def pages(key, offsets, data, places):
    """Every page of these messages (offsets in the dump's script)."""
    out = []
    for o in offsets:
        where = [o] if places is None else places[key].get(str(o))
        if where is None:
            print(f"{key}:{o:x}: no text, skipped")
            continue
        out += [page(f"{key}:{o:x}" + (f"#{n}" if n > 1 else ""), key, data, at) for n, at in enumerate(where, 1)]
    return out


def blocks(todo, size):
    """Pages of one file in runs of at most `size`, cut after a page that spoils the next ones."""
    out = [[]]
    for p in todo:
        if len(out[-1]) >= size or out[-1] and out[-1][-1].spoils:
            out.append([])
        out[-1].append(p)
    return [b for b in out if b]


def shoot(rom, block, out):
    """Show pages of one file in one emulator run. Returns (exit code, pages shown, whether the last one got stuck,
    the emulator's output)."""
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("v*.png"):
        old.unlink()
    (out / "ids.tsv").write_text("".join(f"v{n:04d}.png\t{p.id}\n" for n, p in enumerate(block, 1)), encoding="utf-8")
    key = block[0].key
    label = START.get(key) or messages(key)[1]
    done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(out),
                           "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
                           "--var", f"SCENE='{key}_{label}'", "--var", f"VIEW='{','.join(p.spec() for p in block)}'",
                           "--frames", str(2700 + WAIT + 2 * SHOW * len(block)), "--smoke", "--timeout", "1200"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    log = out / "log.txt"
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
    shown = [line for line in lines if line.startswith(("VIEW ", "LATE "))]
    return done.returncode, len(shown), bool(shown) and shown[-1].startswith("LATE"), done.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--file", choices=list(FILES))
    ap.add_argument("--from", dest="lo", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--to", dest="hi", type=lambda s: int(s, 0), default=1 << 30)
    ap.add_argument("--rom", default=str(ROOT / "rom" / "hayarigami.nds"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "view"))
    ap.add_argument("--block", type=int, default=60, help="pages per emulator run")
    ap.add_argument("--jobs", type=int, default=6)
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
    places, data = moved(a.rom), scripts(a.rom)
    jobs = []
    for key, offs in wanted.items():
        jobs += blocks(pages(key, offs, data[key], places), a.block)

    def run(block):
        out = Path(a.out) / block[0].id.replace(":", "_").replace("#", "_p")
        return out, len(block), shoot(a.rom, block, out)

    failed = 0
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        for out, count, (rc, shown, stuck, text) in pool.map(run, jobs):
            bad = rc or stuck or shown < count
            print(f"{out}: exit {rc}, {shown} of {count} shown" + (", the last one is stuck" if stuck else "")
                  + (f"\n{text}" if rc else ""), flush=True)
            failed += bool(bad)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
