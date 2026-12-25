"""Pages the wrap had to add: a Japanese page whose English needs two, broken in the middle of a sentence.

python -X utf8 tools/debug/overflow.py   -> id, what stands before the break | what comes after it
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import textfmt  # noqa: E402

CODE = re.compile(r"\[[^\]]*\]")
ENDS = re.compile(r"[.!?:…\-][\"'>)]*$|[>\"]$")


def plain(text):
    return " ".join(CODE.sub("", re.sub(r"\[(?:n|w)\]", " ", text)).split())


def added(image, texts):
    """[(id, last words of a page, first words of the next)] for every break in mid-sentence."""
    sources = textfmt.sources(image)
    ids = [row[0] & 0xFFFF for row in sources["keyword"].rows]
    words = {ids[int(key.split(":")[1])]: text for key, text in texts["keyword"].items() if key.endswith(":word")}
    out = []
    for name in textfmt.SCRIPTS.values():
        source = sources[name]
        for entry in source.entries:
            en = texts.get(name, {}).get(entry.id)
            if entry.box != "msg" or not en:
                continue
            placed = insert.place(en, entry.jp, words)
            wrapped = insert.wrap_message(placed, words, insert.start_y(source.head(entry)))
            before, after = placed.count("[p]") + placed.count("[np]"), wrapped.count("[p]") + wrapped.count("[np]")
            if after <= before:
                continue
            pages = [plain(p) for p in re.split(r"\[n?p\]", wrapped)]
            whole = [plain(p) for p in re.split(r"\[n?p\]", placed)]
            for one, two in zip(pages, pages[1:]):
                if one and two and not ENDS.search(one) and not any(w.endswith(one) for w in whole):
                    out.append((entry.id, one, two))
    return out


if __name__ == "__main__":
    found = added(build.Image(build.ROM.read_bytes()), insert.english())
    for key, one, two in found:
        print(f"{key}\t...{one[-60:]} | {two[:70]}{'...' if len(two) > 70 else ''}")
    print(f"{len(found)} pages broken in mid-sentence")
