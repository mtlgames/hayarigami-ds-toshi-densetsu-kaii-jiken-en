"""insert.place: lines the Japanese centres stay centred in English; dates and places keep their column."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import insert


def row(name, ident):
    return next(r["jp"] for r in extract.read(name) if r["id"] == ident)


def spots(text):
    return [insert.number(f"[c:{k}:{v}]") for k, v in insert.PLACE.findall(text)]


def test_centred_lines():
    jp = row("episode1", "ep1:18d68")  # three lines, each placed so that it is centred
    codes = insert.PLACE.findall(jp)
    en = "".join(f"[c:{k}:{v}]{line}[n]" for (k, v), line in zip(codes, ("Love.", "A black serpent", "inside my body.")))
    out = insert.place(en, jp, {})
    for at, line in zip(spots(out), ("Love.", "A black serpent", "inside my body.")):
        middle = at + insert.latin.text_width(line) / 2
        assert abs(middle - insert.MIDDLE) <= 6, (at, line)


def test_lines_centred_with_blanks():
    """The diary of Episode 1 and the closing words of Episode 2: position codes at 0, blanks do the centring."""
    for name, ident in (("episode1", "ep1:2fe50"), ("episode1", "ep1:2fb2c"), ("episode2", "ep2:9a238"),
                        ("episode2", "ep2:9a310"), ("episode2", "ep2:9a3f8")):
        assert abs(insert.centre(row(name, ident), {}) - insert.MIDDLE) <= 14, ident


def test_column_moves_left_when_it_must():
    jp = row("episode1", "ep1:191f4")  # Saturday 9:25, the university hospital
    codes = ["[c:%s:%s]" % c for c in insert.PLACE.findall(jp)]
    short = insert.place(f"{codes[0]}Saturday, 9:25 AM", jp, {})
    assert spots(short) == [insert.number(codes[0])]
    long = insert.place(f"{codes[0]}Saturday, 9:25 AM[n]{codes[1]}Kamone University Hospital, Ward B", jp, {})
    assert spots(long)[0] == spots(long)[1] < insert.number(codes[0])


def test_code_in_mid_line_is_dropped():
    jp = row("episode1", "ep1:18d68")
    k, v = insert.PLACE.search(jp).groups()
    out = insert.place(f"[c:{k}:{v}]One line [c:{k}:{v}]now.", jp, {})
    assert len(spots(out)) == 1 and re.sub(r"\[[^\]]*\]", "", out) == "One line now."


def test_no_break_between_title_and_name():
    out = insert.wrap_message("I have faith that you will prove to us that there is no such thing, Dr. Shikibu, ma'am!")
    assert "Dr. Shikibu" in out


def test_missing_button_wait_is_mended():
    ident = "ep2:41484"
    old, new = insert.MENDED[ident]
    text = insert.english()["episode2"][ident]
    assert new in text and old not in text


def test_paragraphs_are_left_alone():
    jp = row("episode2", "ep2:3eee0")
    k, v = insert.PLACE.search(jp).groups() if insert.PLACE.search(jp) else ("00d2", "0000")
    en = f"[c:{k}:{v}]If we could get a sample of Satoko Anzai's saliva, we'd have our proof.[p]"
    assert insert.place(en, jp, {}) == en
