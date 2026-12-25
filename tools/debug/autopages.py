"""Messages that play without a button in the Japanese and need more pages in English: the added pages must turn alone.

python -X utf8 tools/debug/autopages.py   -> id, how the message ends, the text with its page breaks
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import insert  # noqa: E402
import textfmt  # noqa: E402


def main():
    texts, sources = insert.english(), textfmt.sources(build.Image(build.ROM.read_bytes()))
    ids = [row[0] & 0xFFFF for row in sources["keyword"].rows]
    words = {ids[int(key.split(":")[1])]: text for key, text in texts["keyword"].items() if key.endswith(":word")}
    for name in textfmt.SCRIPTS.values():
        for entry in sources[name].entries:
            en = texts.get(name, {}).get(entry.id)
            if entry.box != "msg" or not en or textfmt.BUTTON.search(entry.jp):
                continue
            out = insert.wrap_message(insert.place(en, entry.jp, words), words, insert.start_y(sources[name].head(entry)))
            if "[np]" in out:
                short = re.sub(r"\[c:[^\]]*\]", "~", out)
                print(entry.id, short[-34:].replace("~", ""), "|", short[:420], sep="\t")


if __name__ == "__main__":
    main()
