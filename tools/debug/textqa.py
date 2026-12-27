#!/usr/bin/env python3
"""Show every page of the English script in the emulator and compare the picture with the text, glyph by glyph.

    python -X utf8 tools/debug/textqa.py [--file ep0] [--from 0x..] [--to 0x..] [--jobs 8]
    python -X utf8 tools/debug/textqa.py --again      only the pages that did not match last time
    python -X utf8 tools/debug/textqa.py --new        only pages that never matched with their present bytes and font
    python -X utf8 tools/debug/textqa.py --check      release gate: has every page matched, or been waived?

Each line must stand at its place (x 8 plus its margin and skips, 20 px a line; choices on the bottom screen) with
every pixel of its letters lit and dark pixels around them. Fails on a page that is not shown, not finished or
different, writes them to OUT/bad.tsv (id, reason, shot) and keeps their shots, and one shot of every 50 that match.
What it can't judge: the picture behind the text, and pages the viewer has to leave before a fade."""
import argparse
import concurrent.futures
import dataclasses
import hashlib
import re
import shutil
import struct
import sys
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import hooks  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import textfmt  # noqa: E402
import view  # noqa: E402  (tools/debug is sys.path[0])
from batches import keyword_english  # noqa: E402

ROM, OUT = ROOT / "build" / "hayarigami_en.nds", ROOT / "work" / "qa" / "text"
WAIVED = ROOT / "docs" / "text_waived.tsv"  # id, why the picture can't match (looked at by eye)
BOARD = "[c:07db:"  # opens a deduction board
PICTURES = ((0x190, 0x210), (0x388, 0x394), (0x515, 0x517), (0x57A, 0x57C))  # commands that move or fade a picture
NAMES = {"8": "Kazami", "9": "Junya"}
LEFT, LINE, BRACKET = 8, 20, latin.BRACKET
FIRST = -32  # the first skip of a choice counts from here (text-engine.md)
LIT, DARK = 150, 0.12  # brightest channel of a text pixel; share of pixels around the letters that may be as bright
GAP = 18  # px a line may move down: a choice may open its box at several heights
KEEP = 50
CODE = re.compile(r"(\[[^\]]*\])")
LETTERS = re.compile(r"\[(?:name|var|choice):|(?:^|\])[^\[\]]*[^\s\[\]]")  # a part that draws text


@dataclasses.dataclass
class Line:
    y: int  # screen row of the line's cell; meaningless for a choice
    below: bool = False  # on the bottom screen
    items: list = dataclasses.field(default_factory=list)  # (x, text)

    def text(self):
        return "".join(t for _, t in self.items)


def mask(text):
    """Rows of 0/1 of a line of text, and blanks where the game draws something the font does not say."""
    rows = [[] for _ in range(10)]
    for char in text.replace("…", "..."):
        glyph = latin.glyphs().get(char)
        for y in range(10):
            rows[y] += [0] * latin.SPACE if char == " " else glyph[y] + [0] if glyph else [0] * 12
    return np.array(rows, dtype=bool)


def top_row(y):
    """Screen row of the first line under a height value (0003 or 00D4); insert.page_lines counts the same way."""
    return max(0, y - 122) + 14


def layout(message, y, words, margin=0):
    """A decoded message -> ([Line], [choice Line]). Empty lines are left out."""
    lines, choices = [Line(top_row(y))], []
    target, x, first, inside = lines, margin, True, False
    for part in CODE.split(message):
        code = part.startswith("[") and part.endswith("]")
        if part in ("[n]", "[w]"):
            target.append(Line(target[-1].y + LINE, target[-1].below))
            x = 0 if target is choices else margin
        elif part.startswith("[choice:"):
            inside = True
        elif part == "[c:0524:0100]":
            target.append(Line(target[-1].y, True))
        elif part == "[c:0066]":
            target = choices
            choices.append(Line(0))
            x, first = 0, True
        elif part == "[c:0067]":
            target = lines
        elif part == "[/choice]":
            choices.append(Line(0))
            x, first, inside = 0, True, False
        elif part.startswith("[c:00d2:"):
            margin = x = insert.number(part)
        elif part.startswith("[c:00d4:"):
            target.append(Line(top_row(insert.number(part)), target[-1].below))
            x = margin
        elif part.startswith("[c:00d6:"):
            x += insert.number(part) + (FIRST if target is choices and first else 0)
            first = False
        elif part.startswith("[c:00d9:"):
            x += insert.ICON
        elif part.startswith("[name:"):
            target[-1].items.append((x, NAMES[part[6:-1]]))
            x += latin.text_width(NAMES[part[6:-1]])
        elif part.startswith("[var:"):
            word = words.get(int.from_bytes(bytes.fromhex(part[5:-1]), "little"), "")
            target[-1].items.append((x + BRACKET, word))
            x += 2 * BRACKET + latin.text_width(word)
        elif part and not code and (target is lines or inside):  # the engine skips blanks between choices
            target[-1].items.append((x, part))
            x += latin.text_width(part)
    for line in lines + choices:
        line.items = [(x, t) for x, t in line.items if t.strip()]
    return [line for line in lines if line.items], [line for line in choices if line.items]


def variants(message):
    """A message with parts that depend on story flags (006A ... 006B, 006C ... 006D): one version for each way to
    keep those that draw text."""
    out = [""]
    for part in re.split(r"(\[c:006a:[^\]]*\].*?\[c:006b\]|\[c:006c:[^\]]*\].*?\[c:006d\])", message):
        optional = part.startswith(("[c:006a:", "[c:006c:")) and LETTERS.search(part)
        out = [o + p for o in out for p in ((part, "") if optional else (part,))]
    return out


def drawn(lit, line, y0):
    """Whether the line stands at y0: share of its letters' pixels that are lit, share of lit pixels around."""
    want = np.zeros((14, 260), dtype=bool)
    for x, text in line.items:
        m = mask(text)
        x += LEFT
        if x < 1 or x + m.shape[1] > 259:
            return 0.0, 1.0
        want[2:12, x:x + m.shape[1]] |= m
    if y0 < 2 or y0 + 12 > lit.shape[0]:
        return 0.0, 1.0
    have = np.zeros((14, 260), dtype=bool)
    have[:, :256] = lit[y0 - 2:y0 + 12]
    around = np.zeros_like(want)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        around |= np.roll(want, (dy, dx), (0, 1))
    around &= ~want
    if not want.any():
        return 1.0, 0.0
    return (want & have).sum() / want.sum(), (around & have).sum() / around.sum()


def compare(shot, message, x, y, words):
    """What is wrong with the picture of this page, "" when every line is there."""
    lit = np.asarray(Image.open(shot).convert("RGB")).max(axis=2) >= LIT
    top, bottom = lit[:192], lit[192:384]
    lines, choices = layout(message, y, words, x)
    shift = None  # the font's place in its line, found on the first one
    for row, line in enumerate(lines, 1):
        spots = range(-10, 6) if shift is None else (shift,)
        screen = bottom if line.below else top
        best = max(((*drawn(screen, line, line.y + dy), dy) for dy in spots), key=lambda b: b[0] - b[1])
        if best[0] < 1 or best[1] > DARK:
            return f"line {row}: {best[0]:.0%} of its letters, {best[1]:.0%} lit around them: {line.text()}"
        shift = best[2]
    at = 0
    for row, line in enumerate(choices, 1):
        best = max(((*drawn(bottom, line, dy), dy) for dy in range(at, 180)), key=lambda b: b[0] - b[1])
        if best[0] < 1 or best[1] > DARK:
            return f"choice line {row}: {best[0]:.0%} of its letters, {best[1]:.0%} lit around them: {line.text()}"
        if at and best[2] - at > GAP:
            return f"choice line {row} stands {best[2] - at} px too low"
        at = best[2] + LINE
    return ""


def look(rom):
    """Hash of what draws the text in this ROM: the fonts, the engine routines and the keywords."""
    files = view.build.Image(Path(rom).read_bytes()).files
    parts = [files[path] for path in latin.FONTS] + [hooks.assemble(["vwf.s"])[0], files["dat/keyword.dat"]]
    return hashlib.sha1(b"".join(hashlib.sha1(bytes(p)).digest() for p in parts)).digest()


def quiet(rom, data, out):
    """A copy of the ROM whose messages wait a frame where they had a picture command. Out of its scene such a command
    works on a layer nobody loaded and takes the emulator down, on the Japanese ROM as well."""
    image = view.build.Image(Path(rom).read_bytes())
    for key, name in view.FILES.items():
        raw, inside = bytearray(data[key]), False
        for event in view.walk(data[key]):
            if event[0] != "cmd":
                continue
            at, op = event[1], event[2]
            inside = op == 3 or inside and op != 4
            if inside and any(lo <= op < hi for lo, hi in PICTURES):
                size = raw[at + 1] - 2
                raw[at + 2:at + 2 + size] = struct.pack("<HH", 0xC9, 1).ljust(size, b"\0")[:size]
        assert len(raw) == len(data[key])
        image.files[f"dat/{name}.dat"] = bytes(raw)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "quiet.nds"
    path.write_bytes(image.pack())
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", choices=list(view.FILES))
    ap.add_argument("--from", dest="lo", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--to", dest="hi", type=lambda s: int(s, 0), default=1 << 30)
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--new", action="store_true", help="only pages that never matched with these bytes")
    ap.add_argument("--check", action="store_true", help="show nothing: fail when a page never matched and is not "
                                                         "waived in docs/text_waived.tsv")
    ap.add_argument("--rom", type=Path, default=ROM)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--block", type=int, default=100, help="pages per emulator run")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    words, data, places = keyword_english(), view.scripts(a.rom), view.moved(a.rom)
    listed = a.out / "bad.tsv"
    only = {line.split("\t")[0] for line in listed.read_text(encoding="utf-8").splitlines()} if a.again else None
    seen_file = a.out / "seen.txt"
    known = set(seen_file.read_text(encoding="utf-8").split()) if seen_file.exists() else set()
    engine = look(a.rom)

    def mark(page):
        """The page's bytes with everything that draws them, as one hash."""
        return hashlib.sha1(engine + data[page.key][page.at:page.end]).hexdigest()

    waived = {line.split("\t")[0] for line in WAIVED.read_text(encoding="utf-8").splitlines()
              if line and line[0] != "#"} if WAIVED.exists() else set()
    if a.check:
        every = [p for key in view.FILES
                 for p in view.pages(key, [o for o in view.messages(key)[0] if str(o) in places[key]], data[key], places)]
        left = [p.id for p in every if mark(p) not in known and p.id not in waived]
        print(f"{len(every)} pages, {len(left)} never matched on screen" + (": " + " ".join(left[:20]) if left else ""))
        return 1 if left else 0
    blocks, total = [], 0
    for key in [a.file] if a.file else view.FILES:
        offsets = [o for o in view.messages(key)[0] if a.lo <= o < a.hi and str(o) in places[key]]
        todo = [p for p in view.pages(key, offsets, data[key], places) if (only is None or p.id in only)
                and not (a.new and (mark(p) in known or p.id in waived))]
        total += len(todo)
        blocks += view.blocks(todo, a.block)
    shots = a.out / "shots"
    shutil.rmtree(shots, ignore_errors=True)
    bad, seen, start = [], 0, time.time()
    still, one = [], threading.Lock()  # the quiet ROM, made when the first page needs it

    typed = str.maketrans({code: char for char, code in latin.CODES.items()})

    def check(page, shot, stuck):
        message = textfmt.decode_message(data[page.key], page.at + 12, page.end).translate(typed)
        x, y = struct.unpack_from("<HH", data[page.key], page.at + 4)
        reasons = [compare(shot, m, x, y, words) for m in variants(message)]
        if "" not in reasons:
            return reasons[0]
        return "stuck" if stuck and BOARD not in message else ""  # a page that opens a board has no next page

    def run(block):
        """[(page, reason, shot)] of one block, and the pages it did not get to."""
        out = shots / block[0].id.replace(":", "_").replace("#", "_p")
        shutil.rmtree(out, ignore_errors=True)
        rc, shown, stuck, text = view.shoot(a.rom, block, out)
        found = []
        if not shown:
            with one:
                if not still:
                    still.append(quiet(a.rom, data, a.out))
            block, later = block[:1], block[1:]
            rc, shown, stuck, text = view.shoot(still[0], block, out)
            block += later
        for n, page in enumerate(block[:shown], 1):
            shot = out / f"v{n:04d}.png"
            reason = check(page, shot, stuck and n == shown)
            found.append((page, reason, shot))
            if not reason and n % KEEP:
                shot.unlink()
        rest = block[shown:]
        if rest and not shown:  # the emulator did not get to the first page
            found.append((rest[0], f"not shown (exit {rc}): {text.strip().splitlines()[-1][:120] if text else ''}", out))
            rest = rest[1:]
        return found, rest

    def save():
        a.out.mkdir(parents=True, exist_ok=True)
        part = seen_file.with_suffix(".part")
        part.write_text("\n".join(sorted(known)) + "\n", encoding="utf-8")
        part.replace(seen_file)

    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        running ={pool.submit(run, block) for block in blocks}
        while running:
            done, running = concurrent.futures.wait(running, return_when=concurrent.futures.FIRST_COMPLETED)
            for job in done:
                found, rest = job.result()
                seen += len(found)
                bad += [(p.id, reason, shot) for p, reason, shot in found if reason]
                known |= {mark(p) for p, reason, _ in found if not reason}
                if rest:
                    running.add(pool.submit(run, rest))
            save()  # after every block: a run that is stopped goes on with --new
            print(f"{seen} of {total} pages, {len(bad)} to look at, {time.time() - start:.0f} s", flush=True)
    bad.sort(key=lambda b: (list(view.FILES).index(b[0].split(":")[0]), int(re.split("[:#]", b[0])[1], 16)))
    a.out.mkdir(parents=True, exist_ok=True)
    listed.write_text("".join(f"{i}\t{reason}\t{shot.relative_to(a.out).as_posix()}\n" for i, reason, shot in bad),
                      encoding="utf-8")
    save()
    print(f"{seen} pages shown, {len(bad)} different: {listed}")
    return 1 if bad or seen != total else 0


if __name__ == "__main__":
    sys.exit(main())
