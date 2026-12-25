"""Font files, English glyphs, the hook block and the message wrapping. ROM parts skip when rom/ is absent."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import hooks
import insert
import latin
import nftr
import textfmt

needs_rom = pytest.mark.skipif(not build.ROM.exists(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def image():
    return build.Image(build.ROM.read_bytes())


@pytest.fixture(scope="module")
def sources(image):
    return textfmt.sources(image)


@needs_rom
@pytest.mark.parametrize("path", latin.FONTS)
def test_font_roundtrip(image, path):
    font = latin.load(image.files[path])
    again = nftr.Font.parse(font.build())
    assert again.glyphs == font.glyphs and again.cmap == font.cmap


@needs_rom
@pytest.mark.parametrize("path,ink", latin.FONTS.items())
def test_english_glyphs_reach_the_font(image, path, ink):
    old = latin.load(image.files[path])
    font = nftr.Font.parse(latin.patch_font(latin.load(image.files[path]), ink).build())
    for char in [chr(c) for c in range(0x20, 0x7F)] + list(latin.CODES):
        raw = latin.to_sjis(char).encode("cp932")
        assert font.width(int.from_bytes(raw, "big")) == latin.width(char), char
    kanji = int.from_bytes("風".encode("cp932"), "big")
    assert font.glyphs[font.cmap[kanji]] == old.glyphs[old.cmap[kanji]]


@needs_rom
def test_hook_block_is_the_third_autoload(image):
    code = hooks.Arm9(image.arm9)
    where = code.string(hooks.RAM + 0x6B25C, b"No data")
    out = code.finish()
    start, end = struct.unpack_from("<II", out, hooks.PARAMS)
    assert end - start == 36 and end == hooks.RAM + len(out)
    base, size, bss = struct.unpack_from("<3I", out, end - 12 - hooks.RAM)
    assert (base, bss) == (hooks.BASE, 0)
    block = out[start - hooks.RAM - size:start - hooks.RAM]
    assert block[where - base:].startswith(b"No data\0")
    assert struct.unpack_from("<I", out, hooks.ARENA_LO)[0] == base + size


def lines_of(text):
    return [latin.text_width(insert.CODE.sub("", part)) for part in insert.re.split(r"\[(?:n|w|np|p|e)\]", text)]


def test_wrap_keeps_every_word_and_the_box():
    text = " ".join(["Kazami-san reads every file in the basement archive."] * 12) + "[p]"
    out = insert.wrap_message(text)
    assert max(lines_of(out)) <= insert.LINE
    assert out.replace("[np]", " ").replace("[n]", " ") == text
    assert all(page.count("[n]") < insert.page_lines(230) for page in out.split("[np]"))
    assert all(insert.entries(page) <= insert.ENTRIES for page in out.split("[np]"))


def test_a_full_page_ends_after_a_sentence():
    first = "Times changed, and the ways people communicate changed dramatically with them."
    second = ("Now nearly everyone carries a cell phone, and we live in an age of making ourselves understood by mail, "
              "or so Dr. Kirisaki says.")
    out = insert.wrap_message(f"{first} [pause:00000000]{second}[p]")
    pages = [insert.CODE.sub(" ", page).split() for page in out.split("[np]")]
    assert pages == [first.split(), second.split()]
    assert "[pause:" not in out  # the page turn waits already: an empty box would wait again
    long = "a rumor of rumors " * 9 + "and so on, " + "said a friend of a friend " * 4 + "then."
    pages = insert.wrap_message(long + "[p]").split("[np]")
    assert len(pages) == 2 and pages[0].endswith("and so on,")  # one sentence: after its last comma


def test_stored_lines_keep_a_last_word_company():
    rows = insert.wrap_lines("Originally an Indian deity by the name of Hariti.[n]Next.", insert.BODY).split("[n]")
    assert rows == ["Originally an Indian deity by the name", "of Hariti.", "Next."]


def test_added_pages_carry_their_number():
    """The log and the read flags tell a message's pages apart by it (asm/log.s); the last page has none."""
    head = textfmt.command(3, bytes(8))
    raw = textfmt.encode_message("One.[np]Two.[np]Three.", head)
    ends = [i for i in range(0, len(raw), 4) if raw[i] == 0xFF and raw[i + 2:i + 4] == b"\x04\0"]
    assert [raw[i:i + 8] for i in ends] == [bytes([0xFF, 8, 4, 0, n, 0, 0, 0]) for n in (1, 2)]
    assert all(raw[i + 8:].startswith(head) for i in ends)


def test_added_pages_of_a_scene_without_buttons_turn_alone():
    button, alone = bytes([0xFF, 6, 0xCC, 0, 1, 3]), bytes([0xFF, 6, 0xCC, 0, 0, 3])
    assert button in textfmt.encode_message("One.[np]Two.[p]", b"").split(b"\xff\x08\x04\x00")[0]
    page = textfmt.encode_message("One.[np]Two.[wait:180][e]", b"").split(b"\xff\x08\x04\x00")[0]
    assert button not in page and alone in page


def test_no_word_stands_alone_on_the_last_line():
    line = "Kazami-san reads every file in the basement"
    assert latin.text_width(line) <= insert.LINE < latin.text_width(line + " archives.")
    assert insert.wrap_message(line + " archives.[p]") == "Kazami-san reads every file in the[n]basement archives.[p]"
    assert insert.wrap_message("Yes, I[n]am.[p]") == "Yes, I[n]am.[p]"  # the translator's own break


def region(*choices):
    return "[c:0066]" + "".join(f"[c:00d6:2800][choice:0000]{text}[/choice]" for text in choices) + "[c:0067]"


def test_choices_have_their_own_box():
    ask = "Ask her about the painting in the gallery and wait"
    out = insert.wrap_message("One.[n]Two.[n]Three.[n]I wonder.[n]" + region(ask, ask + " here", "Go") + "[e]")
    head, choices = out.split("[c:0066]")
    assert "[np]" not in out and head.count("[n]") == 4
    assert choices.count("[n][c:00d6:0800]") == 2  # a second line starts where the first does: 0x28 - 32 px
    with pytest.raises(insert.Fit):
        insert.wrap_message("Hm.[n]" + region(*(f"{ask} {i}" for i in range(4))) + "[e]")


def test_no_word_stands_alone_on_a_choices_last_line():
    wrapped = 0
    for n in range(4, 20):
        out = insert.wrap_message("I--[n]" + region(" ".join(["wait"] * n), "go") + "[e]")
        lines = out.split("[choice:0000]")[1].split("[/choice]")[0].split("[n]")
        wrapped += len(lines) > 1
        assert len(lines) == 1 or " " in lines[-1]
    assert wrapped > 4


def test_keyword_brackets_have_no_blank_half(image):
    for path in latin.FONTS:
        font = latin.patch_font(latin.load(image.files[path]), latin.FONTS[path])
        for char in latin.KEYWORD:
            left, ink, advance, _ = font.glyphs[font.cmap[int.from_bytes(char.encode("cp932"), "big")]]
            assert (left, ink + 1, advance) == (0, latin.BRACKET, latin.width(char))


def test_conditional_copies_of_a_choice_count_once():
    ask = "Ask her about the painting in the gallery and wait"
    insert.wrap_message("Hm.[n]" + region(ask, ask, ask + " here", ask + " here", "Go") + "[e]")


def test_a_break_after_the_last_line_opens_no_empty_page():
    full = "One.[n]Two.[n]Three.[n]Four."
    assert insert.wrap_message(full + "[n][p]") == full + "[p]"
    assert insert.wrap_message(full + "[n][wait:80][c:00d8:80][e]") == full + "[wait:80][c:00d8:80][e]"
    assert insert.wrap_message(full + "[w]") == full + "[w]"
    assert insert.wrap_message(full + "[n][name:8][p]") == full + "[np][name:8][p]"
    assert insert.wrap_message("One.[n][p]") == "One.[n][p]"


def test_leading_spaces_stay():
    assert insert.wrap_message("   A friend of a friend[n]  told me[p]") == "   A friend of a friend[n]  told me[p]"


@needs_rom
def test_page_height_comes_from_the_message(sources):
    heads = {e.id: insert.start_y(source.head(e)) for name, source in sources.items()
             if name in textfmt.SCRIPTS.values() for e in source.entries if e.id in ("op:6f0", "op:24e8", "ep0:7820")}
    assert {i: insert.page_lines(y) for i, y in heads.items()} == {"op:6f0": 9, "op:24e8": 4, "ep0:7820": 3}


def test_one_line_boxes_refuse_what_does_not_fit():
    assert insert.fit("button", "Yes", "はい") == "Yes"
    with pytest.raises(insert.Fit):
        insert.fit("button", "Affirmative", "はい")
    with pytest.raises(insert.Fit):  # the player's names go in front
        insert.fit("prompt", "Is this name correct?", "[n]でよろしいですか？")
    with pytest.raises(insert.Fit):
        insert.fit("name", "Kazamiiii", "風海")


def test_file_banner_starts_past_its_edge():
    assert insert.fit("logic_slot", "[Police HQ] added", "【警視庁】登録").startswith(" ")


def test_name_entry_letters_page_keeps_its_size():
    page = hooks.letters()
    assert len(page) == 8 * 10 * 3
    keys = [page[i:i + 3].rstrip(b"\0").decode("cp932") for i in range(0, len(page), 3)]
    assert "".join(k for k in keys if len(k.encode("cp932")) == 1)[:52] == \
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


@needs_rom
def test_copied_strings_are_written_in_place(sources):
    limits = {e.id: e.max for e in sources["arm9"].entries}
    assert {f"arm9:{at:x}": size for at, size in textfmt.COPIED.items()}.items() <= limits.items()


@needs_rom
def test_moved_messages_are_found(image):
    script = textfmt.Script(image.files["dat/opening.dat"], "op")
    entry = next(e for e in script.entries if e.jp.endswith("[p]"))
    offset = int(entry.id.split(":")[1], 16)
    new = script.build({entry.id: "One[np]Two[np]Three[p]"})
    pages = script.moved[offset]
    assert len(pages) == 3
    assert all(new[p:p + 12] == script.head(entry) for p in pages)
