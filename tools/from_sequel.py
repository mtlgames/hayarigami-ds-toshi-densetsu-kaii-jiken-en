#!/usr/bin/env python3
"""English of the sequel (../hayarigami-2-ds-toshidensetsu-kaii-jiken-en, read only) for text both games share.

    python -X utf8 tools/from_sequel.py [--out work/tl/fix_sequel.tsv]

Writes id<TAB>English for every untranslated string that stands in the sequel's script with the same Japanese (ruby,
line breaks and codes aside) and passes this game's checks; `batches.py fix FILE --since none` then merges it. Strings
with a control code are left out: the two games number them differently. Lists the near misses (same database title,
another body), so a translator can start from the sequel's wording."""
import argparse
import csv
import re
import sys
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parents[1]
SEQUEL = ROOT.parent / "hayarigami-2-ds-toshidensetsu-kaii-jiken-en" / "script"
CODE = re.compile(r"\[[^\]]*\]")


def key(jp):
    return re.sub(r"[\s　]", "", CODE.sub("", jp))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="work/tl/fix_sequel.tsv")
    out = ROOT / ap.parse_args().out
    known, titles, bodies = {}, {}, {}
    for path in sorted(SEQUEL.glob("*.tsv")):
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                if not r["en"]:
                    continue
                if not CODE.sub("", r["en"]) == r["en"].replace("[n]", ""):
                    continue
                known.setdefault((r["box"], key(r["jp"])), r["en"])
                if r["box"] == "occult_title":
                    titles[r["id"].split(":")[1]] = r
                elif r["box"] == "occult_body":
                    bodies[r["id"].split(":")[1]] = r
    terms, rows, near = batches.glossary(), [], []
    by_title = {key(r["jp"]): n for n, r in titles.items()}
    for ident, e in batches.index().items():
        if e["en"] or not batches.needs_english(e):
            continue
        en = known.get((e["box"], key(e["jp"])))
        if en and not batches.structure(e["jp"]) and not batches.problems(e, en, terms):
            rows.append((ident, en))
        elif e["box"] == "occult_title" and key(e["jp"]) in by_title:
            n = by_title[key(e["jp"])]
            near.append((ident, e["jp"], titles[n]["en"], n in bodies))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(f"{i}\t{en}\n" for i, en in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} strings to {out.relative_to(ROOT)}; {len(near)} database titles known but not usable as they are")
    for row in near:
        print("  ", *row)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
