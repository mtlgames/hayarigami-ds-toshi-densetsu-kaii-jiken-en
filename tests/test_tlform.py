"""The translator's form (tools/tlform.py) loses no code: written back, a string holds every code of the original."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import textfmt
import tlform

CODE = re.compile(r"\[[^\]]*\]")


def rows():
    for name in list(textfmt.SCRIPTS.values()) + ["logic", "occult", "keyword", "selecter", "arm9"]:
        yield from extract.read(name)


def test_every_code_comes_back():
    for row in rows():
        stored = tlform.clean(row["jp"])
        short = tlform.short(row["jp"], row["box"])
        assert not re.search(r"\[(?:c|wait|pause|slot|choice|var):|\[\|\]", short), short
        back = tlform.expand(short, row["jp"])
        keep = [[t for t in CODE.findall(s) if t != "[n]"] for s in (back, stored)]
        assert keep[0] == keep[1], row["id"]


def test_keywords_the_english_swaps_are_found():
    jp = "[wait:10]自称・[var:6b10]の[wait:10][var:6c10]だ。[c:0321:0100][p]"
    en = "[c1]It was [v2], star [c2]of the [v1].[c3][p]"
    assert tlform.short_en(tlform.expand(en, jp), jp) == en


def test_layout_stays_with_its_line():
    jp = "[c:00d6:1e00]鏡の無い部屋───[n][wait:50][c:00d6:1e00]火事───[p]"
    assert tlform.short(jp, "msg") == "[x1]鏡の無い部屋───[n][x2]火事───[p]"


def test_wrapping_is_dropped():
    assert tlform.short("ここは警視庁の[n]地下です・・・[n]・・・[p]", "msg") == "ここは警視庁の地下です・・・・・・[p]"
    assert tlform.short("と言う。[n]「はい」[n]・一つ[p]", "msg") == "と言う。[n]「はい」[n]・一つ[p]"


def test_two_speakers_do_not_share_a_line():
    import batches
    jp, said = "「誰？」[n][c1]「私」[p]", "two speakers share a line: [n] between them, like the Japanese"
    assert said in batches.style(jp, '"Who?" [c1]"Me."[p]', '"Who?" "Me."')
    assert said not in batches.style(jp, '"Who?"[n][c1]"Me."[p]', '"Who?""Me."')


def test_choice_lines_join():
    jp = ("ぼくは[n][c:0066][c:00d6:2800][choice:0000000000000000]電話は全てこの[n][c:00d6:0800]番号に繋がる"
          "[c:006a:0100a612][c:00d9:0e00][c:006b][/choice][c:0067]")
    assert tlform.short(jp, "msg") == "ぼくは[n][c1][choice1]電話は全てこの番号に繋がる[c2][/choice][c3]"
    assert tlform.expand("I[n][c1][choice1]Every call[c2][/choice][c3]", jp).startswith(
        "I[n][c:0066][c:00d6:2800][choice:0000000000000000]Every call[c:006a:0100a612]")
