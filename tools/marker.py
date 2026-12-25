#!/usr/bin/env python3
"""Marker build: every string replaced by its id and English filler -> build/marker.nds.

    python -X utf8 tools/marker.py [--set ID=TEXT ...] [--ratio 2.0] [--out build/marker.nds]

Filler is RATIO letters per Japanese character, so page counts, memory and boxes see what a real translation costs.
Codes stay in place. --set puts a given text in one string (torture lines, box measuring); --only-set leaves every
other string as script/*.tsv has it."""
import argparse
import itertools
import re
from pathlib import Path

import build
import check_rom
import insert
import latin
import textfmt

WORDS = ("The quick brown fox jumps over a lazy dog while Kazami-san reads about urban legends, rumors and "
         "strange cases in the basement archive.").split()
RUBY = re.compile(r"\[rb:[^\]]*\]|\[/rb\]|\[n\]")
PICK = 130  # px of a choice's filler: one line, whatever stands before it


def filler(count, words):
    """At least one word, about `count` letters."""
    out, size = [], 0
    while size < count or not out:
        word = next(words)
        out.append(word)
        size += len(word) + 1
    return " ".join(out)


def limited(text, width=0, size=0):
    """Cut to a pixel width and a byte size."""
    while (width and latin.text_width(text) > width) or (size and len(text) > size):
        text = text[:-1]
    return text.rstrip()


def mark_message(ident, jp, ratio, words):
    region = insert.REGION.match(jp)
    if region:
        picks = itertools.count(1)

        def pick(m):
            text = limited(f"{ident}#{next(picks)} " + filler(ratio * len(insert.CODE.sub("", m[2])), words), PICK)
            codes = "".join(c for c in insert.CODE.findall(RUBY.sub("", m[2])) if not c.startswith("[c:00d6"))
            return m[1] + text + codes + m[3]
        lead = mark_message(ident, region[1], ratio, words)
        return lead + region[2] + insert.PICK.sub(pick, region[3]) + mark_message(ident, region[4], ratio, words)
    out, first = [], True
    for part in insert.CODE.split(RUBY.sub("", jp)):
        if part.startswith("[") or not part.strip("\u3000 "):
            out.append(part if part.startswith("[") else "")
            continue
        text = filler(ratio * len(part) - (len(ident) + 1 if first else 0), words)
        out.append(f"{ident} {text} " if first else f" {text} ")  # a line can break at every inline code
        first = False
    return "".join(out)


def mark(entry, ratio):
    ident, jp = entry.id, entry.jp
    words = itertools.cycle(WORDS)
    if entry.box == "msg":
        text = mark_message(ident, jp, ratio, words)
        if insert.centre(jp, {}) is not None:  # the build wants these broken by the translator
            text = insert.flow(insert.PLACE.sub("", text), {}, insert.LINE, 99)
        return text if ident in text else f"{ident} {text}"  # a message can be nothing but a keyword
    if entry.box == "occult_body":
        return f"{ident} " + filler(ratio * len(jp), words)
    if entry.box == "logic_profile":
        return insert.wrap_lines(limited(f"{ident} " + filler(ratio * len(jp), words),
                                         insert.PROFILE * (jp.count("[n]") + 1) * 3 // 4), insert.PROFILE)
    if "%s" in jp:  # a format: keep what the game fills in
        return latin.to_sjis(jp).replace("\u3000", " ")
    short = ident.split(":", 1)[1].replace(":title", "t")
    return ("[n]" if jp.startswith("[n]") else "") + limited(
        f"{short} " + filler(ratio * len(jp), words), insert.BOX[entry.box][0],
        min(entry.max or insert.STRING, max(8, int(ratio * len(jp)))))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--only-set", action="store_true")
    ap.add_argument("--ratio", type=float, default=2.0)
    ap.add_argument("--out", type=Path, default=build.ROOT / "build" / "marker.nds")
    a = ap.parse_args()
    check_rom.check()
    image = build.Image(build.ROM.read_bytes())
    if a.only_set:
        texts = insert.english()
    else:
        texts = {name: {e.id: mark(e, a.ratio) for e in source.entries}
                 for name, source in textfmt.sources(image).items()}
    prefixes = {**textfmt.SCRIPTS, **{name: name for name in (*textfmt.DATA, "arm9")}}
    for item in a.set:
        ident, text = item.split("=", 1)
        texts.setdefault(prefixes[ident.split(":")[0]], {})[ident] = text
    moved = insert.apply(image, texts)
    for path in sorted(image.files.changed()):
        print(f"{path}: {len(image.files.original(path))} -> {len(image.files[path])} bytes")
    data = image.pack()
    insert.write(a.out, data, moved)
    print(a.out, len(data))


if __name__ == "__main__":
    main()
