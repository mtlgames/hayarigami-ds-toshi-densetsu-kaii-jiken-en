#!/usr/bin/env python3
"""Torture lines in the message box: every glyph, lines filled to the pixel, automatic pages, choices, codes.

    python -X utf8 tools/debug/torture.py [--out work/qa/torture] [--jobs 8]

Builds build/torture.nds (the English script plus the lines below) and shoots each line with view.py. Read the shots:
every character drawn, no line past the box, pages and choices complete."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402


def exact(line, chars="abcdefghijklmnopqrstuvwxyz"):
    """A one-word line of exactly `line` pixels, ending in a visible |."""
    out, size, i = "", 0, 0
    room = line - latin.text_width("|")
    while size + latin.width(chars[i % len(chars)]) <= room - 2:
        out += chars[i % len(chars)]
        size += latin.width(chars[i % len(chars)])
        i += 1
    while size < room:  # fill the rest with 2 px glyphs, then a 3 px one
        char = "i" if room - size != 3 else ","
        if latin.width(char) > room - size:
            raise ValueError(f"cannot fill {room - size} px")
        out, size = out + char, size + latin.width(char)
    return out + "|"


def choices(ident, lead, picks):
    """A message's own codes with new text: its choices are taken in order, the last ones keep repeating."""
    jp = next(r["jp"] for r in extract.read("episode0") if r["id"] == ident)
    region, texts = insert.REGION.match(jp), {}

    def pick(m):
        body = m[2].replace("[n]", "")
        words = insert.CODE.sub("", body)
        if words not in texts:
            texts[words] = picks[min(len(texts), len(picks) - 1)]
        first = body.index(words[0])
        return m[1] + "".join(insert.CODE.findall(body[:first])) + texts[words] + \
            "".join(insert.CODE.findall(body[first:])) + m[3]
    return lead + region[2] + insert.PICK.sub(pick, region[3]) + region[4]


def lines():
    ascii_ = "".join(chr(c) for c in range(0x21, 0x7F) if chr(c) not in "[]")
    full = exact(insert.LINE)
    long = " ".join(["Kazami-san reads every file in the basement archive, and each one is stranger than the last."] * 5)
    return {
        "ep0:2f2c": f"{ascii_[:40]} {ascii_[40:72]} {ascii_[72:]}[n]“Quote” ‘one’ — café ♪ … a  double  space[p]",
        "ep0:4bdc": f"{full}[n]{full}[n]{full}[n]{full}[p]",
        "ep0:6450": long + "[p]",
        "ep0:15e24": "[name:8]-kun? Is that [name:9], or [name:9] [name:8]?[w]“Do you know each other, sir?”[p]",
        "ep0:18c28": "Runs meet: four[|]more[|]xy[|]z, then the end.[p]",  # runs of 4n and other lengths
        "ep0:a10": "“Her name is [var:f500], and she is a vampire whose name history remembers with fear.”[p]",
        "ep0:6ca4": choices("ep0:6ca4", full, [exact(insert.CHOICE - 2 * insert.ICON),
                                             "They may share a name and nothing else, and he may never have known it"]),
        "ep0:65a0": choices("ep0:65a0", "I...", ["I replied, just in case it was real and somebody would die",
                                               "It was so silly that I ignored it, like everyone else did",
                                               "I sent it on to somebody else"]),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "torture"))
    ap.add_argument("--jobs", default="8")
    a = ap.parse_args()
    py = [sys.executable, "-X", "utf8"]
    rom = str(ROOT / "build" / "torture.nds")
    texts = lines()
    sets = [arg for key, text in texts.items() for arg in ("--set", f"{key}={text}")]
    subprocess.run(py + [str(ROOT / "tools" / "marker.py"), "--only-set", *sets, "--out", rom], check=True)
    sys.exit(subprocess.call(py + [str(ROOT / "tools" / "debug" / "view.py"), *texts, "--rom", rom, "--out", a.out,
                                   "--block", "2", "--jobs", a.jobs]))


if __name__ == "__main__":
    main()
