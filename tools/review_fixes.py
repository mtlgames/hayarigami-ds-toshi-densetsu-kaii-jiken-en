"""A reviewer agent's report -> work/tl/fix_NAME.tsv for `batches.py fix`, without retyping its corrections.

    python -X utf8 tools/review_fixes.py REPORT NAME [--skip ID,ID] [--story]

REPORT is the agent's output file (JSON lines: its last message counts) or a text file. Issue lines are
`id<TAB>problem<TAB>full corrected English`; everything else in the report is left out. Prints the count and any
issue line that is not in that form, to be handled by hand.

--story: a story-pass report with one `# REPORT <chapter>` part per chapter. Each part is also saved as
work/qa/story/reports/<chapter>.md, and work/review/delta_NAME.txt lists every correction against the present line,
for the reviewer who confirms the fixes. Run it before `batches.py fix`.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ID = re.compile(r"^`?((?:ep\d|op|arm9|keyword|kw|logic|occult|selecter|sukima|hitomi|kirisaki|ranko|yuka):[\w:]+)")


def last_message(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("{"):
        return text
    last = ""
    for line in text.splitlines():
        message = json.loads(line).get("message") or {}
        if message.get("role") != "assistant":
            continue
        content = message.get("content")
        parts = [content] if isinstance(content, str) else [c["text"] for c in content if c.get("type") == "text"]
        last = "\n".join(parts) if any(p.strip() for p in parts) else last
    return last


def fixes(report, skip=()):
    rows, odd = {}, []
    for line in report.splitlines():
        m = ID.match(line)
        if not m or m[1] in skip:
            continue
        cells = line.strip("`").split("\t")
        if len(cells) == 3 and cells[2].strip():
            rows[m[1]] = cells[2].rstrip()  # leading spaces are layout
        else:
            odd.append(line)
    return rows, odd


def story_parts(report):
    """{chapter: its part of the report}; reviewers add backticks or .txt to the name now and then."""
    parts = re.split(r"(?m)^#+ (?:REPORT|CHAPTER)[ :]*`?([\w-]+)(?:\.txt)?`?[^\n]*\n", report)
    return dict(zip(parts[1::2], parts[2::2]))


def save_story(report, rows, name):
    chapters = ROOT / "work/qa/story"
    (chapters / "reports").mkdir(parents=True, exist_ok=True)
    parts = story_parts(report)
    if not parts:
        sys.exit("no `# REPORT <chapter>` line in the report")
    text = []
    for chapter, part in parts.items():
        source = chapters / "chapters" / f"{chapter}.txt"
        if not source.exists():
            sys.exit(f"no chapter file {source.name}")
        (chapters / "reports" / f"{chapter}.md").write_text(part, encoding="utf-8", newline="\n")
        entries = re.split(r"(?m)^(?=>> )", source.read_text(encoding="utf-8"))
        at = {e[3:].split(" | ")[0]: n for n, e in enumerate(entries) if e.startswith(">> ")}
        mine = [i for i in fixes(part)[0] if i in rows]
        lost = [i for i in mine if i not in at]
        text.append(f"# CHAPTER {chapter}: {len(mine)} corrections" + (f", not in this chapter: {lost}" if lost else ""))
        for i in mine:
            if i in at:
                text.append(f"{entries[at[i] - 1].strip()}\n{entries[at[i]].strip()}\n   NEW {rows[i]}\n")
        said = re.search(r"### Assessment\s*\n+(.*)", part)
        print(f"{chapter}: {len(mine)} corrections; {said[1][:160] if said else 'NO ASSESSMENT'}")
    out = ROOT / "work/review" / f"delta_{name}.txt"
    out.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    print(f"changes to confirm: {out.name}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report")
    ap.add_argument("name")
    ap.add_argument("--skip", default="")
    ap.add_argument("--story", action="store_true")
    a = ap.parse_args()
    report = last_message(Path(a.report))
    rows, odd = fixes(report, a.skip.split(","))
    if a.story:
        save_story(report, rows, a.name)
    out = ROOT / "work/tl" / f"fix_{a.name}.tsv"
    out.write_text("".join(f"{k}\t{v}\n" for k, v in rows.items()), encoding="utf-8", newline="\n")
    print(f"{len(rows)} corrections to {out.name}")
    print("\n".join(f"  by hand: {line[:200]}" for line in odd))
