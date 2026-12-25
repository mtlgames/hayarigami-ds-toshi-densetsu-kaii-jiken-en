#!/usr/bin/env python3
"""Who is on screen, and which chapter, for every scenario message: context for translators and reviewers.

    python -X utf8 tools/stage.py read [--size 90000]   work/read/<key>_NN.txt: the script as plain reading text

The game draws no speaker names. Command 01F5 N S loads picture texN into slot S, 01F7 fades a slot in or out (its
fourth byte is the alpha), so the portraits showing are a hint: usually the speaker or the person the narrator is
talking to. Needs the ROM."""
import argparse
import bisect
import functools
import re
import struct
from pathlib import Path

import textfmt
from scriptdat import labels, walk

ROOT = Path(__file__).resolve().parents[1]
# picture number -> who it shows; matched by eye against the name cards (g2d/tex6100-6808), 2026-12-26
PORTRAITS = {
    20: "Kogure", 2415: "Kogure", 21: "Indou", 22: "Hitomi", 2307: "Hitomi", 2414: "Hitomi", 23: "Suimei",
    2502: "Suimei (shadow)", 2100: "Miyuki Kawahara", 2101: "Nao Hayashi", 2300: "Mari Horikawa",
    2306: "Mari Horikawa", 2900: "Mari Horikawa", 2301: "Yuka Kamiyama", 2901: "Yuka Kamiyama", 2302: "Keiko Yamano",
    2303: "Sasaki", 2902: "Sasaki", 2304: "Principal Nagamine", 2903: "Principal Nagamine", 2305: "Shota Nozawa",
    2400: "Domyoji", 2401: "Kyoko Yukimura", 2410: "Kyoko Yukimura", 2402: "Satoko Anzai", 2417: "Satoko Anzai",
    2403: "priest", 2904: "priest", 2404: "Superintendent Innami", 2405: "Ryo Kobayashi", 2406: "Yukari Saito",
    2407: "Sachiko Sagami", 2408: "Professor Matsuura", 2409: "Yuuka", 2411: "Yuuka", 2412: "Yuuka", 2413: "Yuuka",
    2416: "Yuuka", 2500: "Yuuka", 2501: "Yuuka", 2508: "Yuuka (schoolgirl)", 2503: "Miki Shimohashi",
    2507: "Miki Shimohashi", 2504: "Kosugi", 2512: "Kosugi (shadow)", 2506: "old woman", 2509: "Kaoru Haguro",
    2510: "Tomoko Sakura", 2511: "Tomoko Sakura (shadow)", 3003: "Tomoko Sakura", 2700: "Taino", 2708: "Taino (shadow)",
    2701: "Atsuko Shiina", 2707: "Atsuko Shiina", 2709: "Atsuko Shiina (shadow)", 2702: "Miku Harada",
    2703: "Akemi Harada", 2704: "Sakurai", 2705: "Kyoko Nagasaki", 2706: "Domei Kirisaki",
    2710: "Domei Kirisaki (shadow)", 2800: "Kozo Takada", 2801: "Kohei Tsutsumi", 2802: "Hisako Mareki",
    2803: "Ochiai", 2804: "Atsufumi Fukuoka"}


@functools.cache
def script(key):
    """textfmt.Script of the original dump."""
    import build
    return textfmt.Script(build.Image(build.ROM.read_bytes()).files[f"dat/{textfmt.SCRIPTS[key]}.dat"], key)


@functools.cache
def scan(key):
    """{message id: (label id it belongs to, portraits on screen when it starts, text y)} of one script file."""
    source = script(key)
    ids = {int(e.id.split(":")[1], 16): e.id for e in source.entries}
    starts = sorted((offset, label) for label, offset in labels(source.data) if offset > 8)
    offsets = [offset for offset, _ in starts]
    out, slots, seen = {}, {}, {}  # slots: slot -> name; seen: the names showing, in the order they appeared
    for event in walk(source.data):
        if event[0] != "cmd":
            continue
        offset, op, args = event[1:]
        if op == 0x01F5:
            number, slot = struct.unpack_from("<HH", args)
            seen.pop(slot, None)
            slots[slot] = PORTRAITS.get(number)
        elif op == 0x01F7:
            slot = struct.unpack_from("<H", args, 6)[0]
            seen.pop(slot, None)
            if args[3] and slots.get(slot):
                seen[slot] = slots[slot]
        if offset in ids:
            i = bisect.bisect_right(offsets, offset) - 1
            y = struct.unpack_from("<H", args, 2)[0] if op == 0x0003 else 0
            out[ids[offset]] = (starts[i][1] if i >= 0 else 0, ", ".join(dict.fromkeys(seen.values())), y)
    return out


def info(ident):
    """(label, portraits, y) of an entry id; (0, "", 0) for text outside the scenario."""
    key = ident.split(":")[0]
    return scan(key).get(ident, (0, "", 0)) if key in textfmt.SCRIPTS else (0, "", 0)


def plain(jp):
    """The Japanese as reading text: no effects, no ruby, no line breaks."""
    jp = re.sub(r"\[choice:[^\]]*\]", " <choice> ", jp).replace("[/choice]", "").replace("[w]", " / ")
    jp = jp.replace("[name:8]", "<surname>").replace("[name:9]", "<given>")
    jp = re.sub(r"\[var:([^\]]*)\]", lambda m: f"<{keyword(m[1])}>", jp)
    return re.sub(r"\[[^\]]*\]", "", jp).strip()


@functools.cache
def keywords():
    """{keyword id: entry id} and {keyword id: Japanese}."""
    import build
    path, parse = textfmt.DATA["keyword"]
    source = parse(build.Image(build.ROM.read_bytes()).files[path])
    jp = {e.id: e.jp for e in source.entries}
    ids = {row[0] & 0xFFFF: f"keyword:{i}:word" for i, row in enumerate(source.rows)}
    return ids, {n: jp[k] for n, k in ids.items() if k in jp}


def keyword(arg):
    """The Japanese word a [var:XXXX] code draws."""
    return keywords()[1].get(struct.unpack("<H", bytes.fromhex(arg))[0], "nothing")


def reading(size):
    out = ROOT / "work" / "read"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.txt"):
        old.unlink()
    for key in textfmt.SCRIPTS:
        parts, text, count, before, face = [], [], 0, None, None
        for entry in script(key).entries:
            if entry.box != "msg":
                continue
            label, shown, _ = info(entry.id)
            if label != before:
                if count > size and label // 1000 != (before or 0) // 1000:
                    parts.append(text)
                    text, count, face = [], 0, None
                text.append(f"## label {label} ({entry.id})")
                before = label
            if shown != face:
                text.append(f"@{shown or 'nobody'}")
                face = shown
            line = plain(entry.jp)
            text.append(line)
            count += len(line)
        for n, part in enumerate(parts + [text], 1):
            path = out / f"{key}_{n:02d}.txt"
            path.write_text("\n".join(part) + "\n## END\n", encoding="utf-8", newline="\n")
            print(f"{path.name}: {len(part)} lines, {sum(map(len, part))} characters")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["read"])
    ap.add_argument("--size", type=int, default=90000)
    reading(ap.parse_args().size)
