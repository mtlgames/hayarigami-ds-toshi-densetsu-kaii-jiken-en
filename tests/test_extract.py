"""Phase 4: extraction. Every source decodes to strings and encodes back byte for byte, longer strings rebuild into
files that parse again, and no Japanese lies outside the extracted ranges. Skips when rom/ is absent."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import build
import extract
import textfmt
from scriptdat import labels, walk

pytestmark = pytest.mark.skipif(not build.ROM.exists(), reason="no dump in rom/")

WRITING = re.compile("[\u3041-\u3096\u30a1-\u30fa\u4e00-\u9fff]")
KANA = re.compile("[\u3041-\u3096\u30a1-\u30fa]{3}")
NOT_TEXT_OPS = {0x0193, 0x01F7, 0x0200, 0x0321}  # binary arguments that happen to decode as kanji


@pytest.fixture(scope="module")
def image():
    return build.Image(build.ROM.read_bytes())


@pytest.fixture(scope="module")
def sources(image):
    return textfmt.sources(image)


def test_roundtrip(sources):
    for name, source in sources.items():
        assert source.build({}) == source.data, name
    assert sum(len(s.entries) for s in sources.values()) > 17_000


def test_every_script_message_reencodes(sources):
    """Source.build only re-encodes what has an entry: each entry's own string must give its own bytes."""
    for name in textfmt.SCRIPTS.values():
        source = sources[name]
        assert source.build({e.id: e.jp for e in source.entries}) == source.data, name


def test_only_logic_slots_lie_inside_messages(sources):
    """A string command inside a message is written by the message's [slot:…]; any other overlap would be lost."""
    for name in textfmt.SCRIPTS.values():
        source = sources[name]
        end = 0
        for entry, (start, stop) in sorted(zip(source.entries, source.spans), key=lambda p: (p[1][0], -p[1][1])):
            if start < end:
                assert entry.box == "logic_slot" and stop <= end, entry.id
            else:
                end = stop


@pytest.mark.parametrize("first", ["ab", "abcd"])  # ends inside a word, ends on a multiple of 4
def test_run_boundary_is_kept(first):
    text = f"{first}[|]ef[p]"
    body = textfmt.encode_message(text)
    assert textfmt.decode_message(body, 0, len(body)) == text


def test_ids_are_unique_and_printable(sources):
    ids = [e.id for s in sources.values() for e in s.entries]
    assert len(ids) == len(set(ids))
    for source in sources.values():
        for e in source.entries:
            assert not set("\t\r\n") & set(e.jp), e.id


def grown(entry):
    """A longer English string with the same codes."""
    if entry.box == "logic_profile":
        return "[n]".join("Wider " + line for line in entry.jp.split("[n]"))
    if entry.box == "occult_body":
        return entry.jp + "[n]One more line of English."
    if entry.box == "msg":
        return "Longer " + entry.jp + "[n]text"
    return "English " + entry.jp


@pytest.mark.parametrize("name", [*textfmt.SCRIPTS.values(), "logic", "occult", "keyword"])
def test_longer_strings_rebuild(sources, name):
    source = sources[name]
    repl = {e.id: grown(e) for e in source.entries if not e.max}
    out = source.build(repl)
    assert len(out) > len(source.data)
    again = type(source)(out, source.key) if isinstance(source, textfmt.Script) else type(source)(out)
    assert [e.jp for e in again.entries] == [repl.get(e.id, e.jp) for e in source.entries]
    if isinstance(source, textfmt.Script):
        old, new = dict(labels(source.data)), dict(labels(out))
        assert old.keys() == new.keys()
        first = 8 + 8 * len(old)
        for label, offset in new.items():
            if old[label] >= first:
                assert out[offset:offset + 4] == bytes.fromhex("ff0c0100"), f"label {label:x}"
                assert struct.unpack_from("<I", out, offset + 4)[0] == label


@pytest.mark.parametrize("name", ["selecter", "arm9"])
def test_fixed_slots_take_english(sources, name):
    source = sources[name]
    repl = {e.id: "En" for e in source.entries}
    out = source.build(repl)
    assert len(out) == len(source.data)
    for entry, (start, _) in zip(source.entries, source.spans):
        raw = out[start:start + 2]
        assert (textfmt.xor(raw) if name == "selecter" else raw) == b"En", entry.id
    first = source.entries[0]
    with pytest.raises(ValueError):
        source.build({first.id: "x" * 80})


def test_scripts_hold_no_other_japanese(sources):
    for key, name in textfmt.SCRIPTS.items():
        source = sources[name]
        inside = bytearray(len(source.data))
        for start, end in source.spans:
            inside[start:end] = b"\1" * (end - start)
        for event in walk(source.data):
            if event[0] == "text":
                text = textfmt.xor(event[2]).decode("cp932", "ignore")
                assert inside[event[1]] or not WRITING.search(text), f"{key}:{event[1]:x} {text}"
            elif event[0] == "cmd" and event[2] not in NOT_TEXT_OPS and not inside[event[1]]:
                text = textfmt.xor(event[3]).decode("cp932", "ignore")
                assert len(WRITING.findall(text)) < 2, f"{key}:{event[1]:x} opcode {event[2]:04x} {text}"


@pytest.mark.parametrize("name", list(textfmt.DATA))
def test_data_files_hold_no_other_japanese(sources, name):
    source = sources[name]
    rest = bytearray(source.data)
    for start, end in source.spans:
        rest[start:end] = bytes(end - start)
    if name == "keyword":  # plain Shift-JIS, and past the pool a stale copy of its end
        tail = rest[source.pool_end:]
        assert source.data[source.pool_end - len(tail):source.pool_end] == tail
        rest = rest[:source.pool_end]
    for run in re.split(rb"\x00+", bytes(rest)):
        text = (run if name == "keyword" else textfmt.xor(run)).decode("cp932", "ignore")
        assert not KANA.search(text), f"{name}: {text[:60]}"


def test_arm9_holds_no_other_japanese(sources):
    source = sources["arm9"]
    taken = {start for start, _ in source.spans}
    grid = textfmt.NAME_GRID
    for offset in textfmt.arm9_pointers(source.data):
        if offset < 0x60000 or offset in taken or grid[0] <= offset < grid[1]:
            continue
        try:  # a string, not words of data that happen to decode: valid Shift-JIS with no control bytes
            text = textfmt.cstr(source.data + b"\0", offset).decode("cp932")
        except UnicodeDecodeError:
            continue
        if all(char >= " " or char == "\n" for char in text):
            assert not WRITING.search(text), f"arm9:{offset:x} {text}"
    rest = bytearray(source.data)
    for start, end in [*source.spans, grid]:
        rest[start:end] = bytes(end - start)
    for run in re.finditer(rb"[^\x00]+", bytes(rest[0x60000:])):
        text = run.group().decode("cp932", "ignore")
        assert not KANA.search(text), f"arm9:{0x60000 + run.start():x} {text[:40]}"


def test_other_files_hold_no_japanese(image):
    """NitroFS files no parser reads (graphics, fonts and sound aside), and arm7."""
    parsed = {f"dat/{n}.dat" for n in textfmt.SCRIPTS.values()} | {path for path, _ in textfmt.DATA.values()}
    rest = {p: image.files[p] for p in image.files if p not in parsed and not p.endswith((".tx2", ".NFTR", ".sdat"))}
    for path, data in [*rest.items(), ("arm7", image.rom.arm7)]:
        for text in (data, textfmt.xor(data)):
            assert not re.search("[\u3041-\u3096\u30a1-\u30fa]{4}", text.decode("cp932", "ignore")), path


def test_script_tables_match_the_rom(sources):
    """script/*.tsv holds what the dump holds: same ids in order, same Japanese."""
    for name, source in sources.items():
        rows = extract.read(name)
        assert [(r["id"], r["box"], r["jp"]) for r in rows] == [(e.id, e.box, e.jp) for e in source.entries], name
