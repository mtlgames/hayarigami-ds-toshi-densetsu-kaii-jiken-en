#!/usr/bin/env python3
"""extract.py: write every string of the dump to script/<source>.tsv (id, box, jp, en, max), keeping the English.
Parsers and writers: textfmt.py.

    python -X utf8 tools/extract.py

Plain tab-separated, no quoting; `max` is the byte limit of a fixed field. Codes: docs/re/script.md."""
import csv
import sys
from pathlib import Path

import build
import check_rom
import textfmt

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
FIELDS = ["id", "box", "jp", "en", "max"]
TSV = dict(delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None, lineterminator="\n")


def read(name):
    """The rows of script/<name>.tsv, [] when the file is not there."""
    path = SCRIPT / f"{name}.tsv"
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, **TSV))


def write(name, entries):
    english = {r["id"]: (r["jp"], r["en"]) for r in read(name) if r["en"]}
    for entry in entries:
        if entry.id in english and english[entry.id][0] != entry.jp:
            sys.exit(f"{entry.id}: the Japanese changed under existing English; move the English by hand first")
    lost = english.keys() - {e.id for e in entries}
    if lost:
        sys.exit(f"{name}: English for ids that no longer exist: {sorted(lost)[:5]}")
    SCRIPT.mkdir(exist_ok=True)
    with open(SCRIPT / f"{name}.tsv", "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, FIELDS, **TSV)
        out.writeheader()
        out.writerows({"id": e.id, "box": e.box, "jp": e.jp, "en": english.get(e.id, ("", ""))[1],
                       "max": e.max or ""} for e in entries)


def main():
    check_rom.check()
    total = chars = 0
    for name, source in textfmt.sources(build.Image(build.ROM.read_bytes())).items():
        write(name, source.entries)
        total += len(source.entries)
        chars += sum(len(textfmt.MESSAGE_TOKEN.sub("", e.jp)) for e in source.entries)
    print(f"{total} strings, {chars} characters -> {SCRIPT}")


if __name__ == "__main__":
    main()
