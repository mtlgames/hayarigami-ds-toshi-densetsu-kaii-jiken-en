#!/usr/bin/env python3
"""Text formats of every text source: parse the unpacked bytes to strings and rebuild the bytes from strings.

Each parser takes the ORIGINAL unpacked bytes and returns an object with
    entries   [Entry]: the translatable strings, in file order
    build(repl)  the file with {entry id: new string} applied; an entry not named is re-encoded from its own string,
                 so build({}) == the original is the roundtrip test of decoder and encoder
    spans     [(start, end)] byte ranges of the original that hold extracted text (the coverage test)

Strings hold `[...]` codes (docs/re/script.md has the list); layouts are in docs/re/text-sources.md."""
import bisect
import dataclasses
import re
import struct

from scriptdat import labels, walk


@dataclasses.dataclass
class Entry:
    id: str
    box: str  # which box draws it: the unit of the width gate
    jp: str
    max: int = 0  # byte limit of a fixed field, 0 = none


# ---- Shift-JIS with escapes ----

ESCAPE = re.compile(r"\[x:([0-9A-F]{2,4})\]")


def decode(raw):
    """cp932 bytes -> str. A byte pair that would not encode back (or a literal bracket) becomes [x:HHHH]."""
    out, i = [], 0
    while i < len(raw):
        n = 2 if (0x81 <= raw[i] <= 0x9F or 0xE0 <= raw[i] <= 0xFC) and i + 1 < len(raw) else 1
        piece = raw[i:i + n]
        try:
            char = piece.decode("cp932")
            ok = char.encode("cp932") == piece and char not in "[]" and (char >= " " or char == "\n")
        except UnicodeDecodeError:
            ok = False
        out.append(("[n]" if char == "\n" else char) if ok else f"[x:{piece.hex().upper()}]")
        i += n
    return "".join(out)


def encode(text):
    """The inverse of decode. `[n]` is a newline byte (message scripts handle [n] as a command before this)."""
    parts = ESCAPE.split(text.replace("[n]", "\n"))
    return b"".join(bytes.fromhex(p) if i % 2 else p.encode("cp932") for i, p in enumerate(parts))


def xor(data):
    return bytes(b ^ 0xFF for b in data)


def pad(data, n=4):
    return data + bytes(-len(data) % n)


def field(data, size):
    """A NUL-padded fixed field."""
    if len(data) >= size:
        raise ValueError(f"{decode(data)!r}: {len(data)} bytes, the field holds {size - 1}")
    return data + bytes(size - len(data))


def cstr(data, pos):
    return data[pos:data.index(0, pos)]


# ---- scenario bytecode ----

LINE = {"[n]": "0000", "[w]": "0100", "[p]": "0103", "[e]": "0003"}  # opcode 00CC, its two argument bytes
BUTTON = re.compile(r"\[[wp]\]|\[choice|\[pause:|\[c:07db")  # a message without any of these plays by itself
ALONE = 180  # frames a page added to such a message stays before it turns
LINE_BACK = {bytes.fromhex(v): k for k, v in LINE.items()}
MESSAGE_TOKEN = re.compile(
    r"\[(/?)(n|w|p|e|wait|pause|rb|name|var|choice|kw|slot|c|\|)(?::([^\]=]*))?(?:=([^\]]*))?\]")


def command(op, args=b""):
    return pad(struct.pack("<BBH", 0xFF, 4 + len(args), op) + args)


def decode_message(data, start, end):
    """The commands and text runs of one message -> a string with codes."""
    out, last = [], None
    for event in walk(data, start, end):
        previous, last = last, event[0]
        if event[0] == "text":
            if previous == "text":
                out.append("[|]")  # two runs, each NUL-padded: the boundary is kept
            out.append(decode(xor(event[2])))
            continue
        if event[0] != "cmd":
            raise ValueError(f"unreadable bytes at {event[1]:x}")
        op, args = event[2], event[3]
        if op == 0x00CC and args in LINE_BACK:
            out.append(LINE_BACK[args])
        elif op == 0x00C9 and len(args) == 2:
            out.append(f"[wait:{struct.unpack('<H', args)[0]}]")
        elif op == 0x00CA:
            out.append(f"[pause:{args.hex()}]")
        elif op == 0x00D0:
            out.append(f"[rb:{decode(xor(args[1:1 + args[0]]))}]")
        elif op == 0x00D1 and not args:
            out.append("[/rb]")
        elif op == 0x00D5 and len(args) == 2:
            out.append(f"[name:{struct.unpack('<H', args)[0]}]")
        elif op == 0x07D1:
            out.append(f"[var:{args.hex()}]")
        elif op == 0x0579:  # its line is an entry of its own (ARG_TEXT)
            out.append(f"[slot:{args[:ARG_TEXT[op][1]].hex()}]")
        elif op == 0x0068:
            out.append(f"[choice:{args.hex()}]")
        elif op == 0x0069 and not args:
            out.append("[/choice]")
        elif op == 0x07DD:
            ident, size = struct.unpack_from("<HB", args)
            word = decode(xor(args[3:3 + size]))
            # the keyword marks the text just drawn: wrap it there so the translator sees which words it is
            if out and word and not out[-1].endswith("]") and out[-1].endswith(word):
                out[-1] = f"{out[-1][:-len(word)]}[kw:{ident}]{word}[/kw]"
            else:
                out.append(f"[kw:{ident}={word}]")
        else:
            out.append(f"[c:{op:04x}:{args.hex()}]" if args else f"[c:{op:04x}]")
    return "".join(out)


def encode_message(text, head=b"", slots=()):
    """head: the 0003 command that starts this message; `[np]` (build only) ends the page and starts another message
    with the same one, so it keeps the message's position and read flag. The page end it adds holds the page's number
    (1, 2...; the last page ends with the message's own 0004, which has none): the log needs it (asm/log.s).
    slots: the lines of its [slot:…] codes, in order, as (head bytes in hex, line)."""
    slots = iter(slots)
    if "[np]" in text:
        out = b""
        turn = command(0x00CC, bytes.fromhex(LINE["[p]"]))
        if not BUTTON.search(text):
            turn = command(0x00C9, struct.pack("<H", ALONE)) + command(0x00CC, bytes.fromhex(LINE["[e]"]))
        for number, page in enumerate(text.split("[np]")):
            if number:
                out += turn + command(0x0004, struct.pack("<I", number)) + head
            out += encode_message(page, head, slots)
        return out
    out, run, mark, ident = bytearray(), "", None, None

    def flush(boundary=False):
        """boundary: another run follows, so this one needs a NUL after it even when it ends on a multiple of 4."""
        nonlocal run
        if run:
            raw = xor(encode(run))
            out.extend(pad(raw))
            if boundary and len(raw) % 4 == 0:
                out.extend(bytes(4))
            run = ""

    def keyword(number, word):
        raw = xor(encode(word))
        out.extend(command(0x07DD, struct.pack("<HB", int(number), len(raw)) + raw + b"\0"))

    pos = 0
    for m in MESSAGE_TOKEN.finditer(text):
        run += text[pos:m.start()]
        pos = m.end()
        close, name, arg, word = m.groups()
        if name == "kw":
            if close:
                if mark is None:
                    raise ValueError(f"[/kw] without [kw:N]: {text}")
                marked = run[mark:]
                flush()
                keyword(ident, marked)
                mark = None
            elif word is None:
                mark, ident = len(run), arg
            else:
                flush()
                keyword(arg, word)
            continue
        if mark is not None:
            raise ValueError(f"a code inside [kw]...[/kw]: {text}")
        flush(name == "|")
        if name == "|":
            continue
        if name in ("n", "w", "p", "e"):
            out.extend(command(0x00CC, bytes.fromhex(LINE[m[0]])))
        elif name == "wait":
            out.extend(command(0x00C9, struct.pack("<H", int(arg))))
        elif name == "pause":
            out.extend(command(0x00CA, bytes.fromhex(arg)))
        elif name == "rb" and not close:
            raw = xor(encode(arg))
            out.extend(command(0x00D0, bytes([len(raw)]) + raw + b"\0"))
        elif name == "rb":
            out.extend(command(0x00D1))
        elif name == "name":
            out.extend(command(0x00D5, struct.pack("<H", int(arg))))
        elif name == "var":
            out.extend(command(0x07D1, bytes.fromhex(arg)))
        elif name == "choice":
            out.extend(command(0x0069) if close else command(0x0068, bytes.fromhex(arg)))
        elif name == "slot":
            have, line = next(slots, (None, None))
            if have != arg:
                raise ValueError(f"[slot:{arg}]: the message has no such line left: {text}")
            out.extend(encode_arg(0x0579, bytes.fromhex(arg), line))
        else:
            op, _, args = arg.partition(":")
            out.extend(command(int(op, 16), bytes.fromhex(args)))
    run += text[pos:]
    if mark is not None:
        raise ValueError(f"[kw:N] without [/kw]: {text}")
    flush()
    return bytes(out)


# Commands that carry one string in their arguments: opcode -> (box, header bytes before the text)
ARG_TEXT = {0x0323: ("name_default", 1), 0x0579: ("logic_slot", 4), 0x03E9: ("name_prompt", 8)}


def decode_arg(op, args):
    head = ARG_TEXT[op][1]
    return decode(xor(args[head:].split(b"\0")[0]))


def encode_arg(op, args, text):
    """The command rebuilt with another string. The length byte counts the NULs after it but not the padding to 4
    (command() adds that): 0323 and 03E9 have one NUL, 0579 one or two, to an even length."""
    raw = xor(encode(text))
    return command(op, args[:ARG_TEXT[op][1]] + raw + bytes(2 - len(raw) % 2 if op == 0x0579 else 1))


class Script:
    """A scenario file: label table, then commands and XORed text. Ids are `<key>:<offset of the 0003 command>`."""

    def __init__(self, data, key):
        self.data, self.key = data, key
        self.entries, self.spans, self.kind = [], [], {}
        events = list(walk(data))
        message = None  # (offset of 0003, start of its body)

        def close(end):
            offset, start = message
            if start == end:
                return
            text = decode_message(data, start, end)
            if any(e[0] == "text" or e[2] in (0x00D5, 0x07D1) for e in walk(data, start, end)):
                self.add(Entry(f"{key}:{offset:x}", "msg", text), start, end, None)

        for event in events:
            if event[0] == "bad":
                raise ValueError(f"{key}: unreadable bytes at {event[1]:x}")
            if event[0] != "cmd":
                continue
            offset, op, args = event[1], event[2], event[3]
            if op in (0x0003, 0x0004):
                if message:
                    close(offset)
                message = (offset, offset + 4 + len(args)) if op == 0x0003 else None
            elif op in ARG_TEXT:
                end = offset + (4 + len(args) + 3) // 4 * 4
                self.add(Entry(f"{key}:{offset:x}", ARG_TEXT[op][0], decode_arg(op, args)), offset, end, (op, args))

        # text runs outside every message: leftovers of the authoring tool. Not translated; an English build drops them
        self.strays = []
        taken = set()
        for start, end in self.spans:
            taken.update(range(start, end))
        for event in events:
            if event[0] == "text" and event[1] not in taken:
                offset, raw = event[1], event[2]
                if JAPANESE.search(decode(xor(raw))):
                    self.strays.append((offset, offset + (len(raw) + 3) // 4 * 4))
        self.spans += self.strays  # after the entries' own spans, which pair with self.entries

    def add(self, entry, start, end, arg):
        self.entries.append(entry)
        self.spans.append((start, end))
        self.kind[entry.id] = arg

    def head(self, entry):
        """A message's 0003 command: FF, length, opcode, u16 x, u16 y, u32 read-flag number."""
        offset = int(entry.id.split(":")[1], 16)
        return self.data[offset:offset + self.data[offset + 1]]

    def build(self, repl, drop_strays=False):
        """The file with new texts. `moved` then maps each message's id offset to the offsets of its pages' 0003."""
        out, pos, spans = bytearray(), 0, []  # spans: (old start, old end, new start, new end)
        self.moved = {}
        pairs = list(zip(self.entries, self.spans)) + [(None, span) for span in self.strays if drop_strays]
        # by start, the message before a slot that opens it
        ordered = sorted(pairs, key=lambda p: (p[1][0], -p[1][1]))
        for entry, (start, end) in ordered:
            if start < pos:  # a slot inside the message just written
                continue
            if entry is None:
                out += self.data[pos:start]
                spans.append((start, end, len(out), len(out)))
                pos = end
                continue
            text = repl.get(entry.id, entry.jp)
            arg = self.kind[entry.id]
            offset = int(entry.id.split(":")[1], 16)
            if arg is None:
                slots = [(self.kind[e.id][1][:ARG_TEXT[self.kind[e.id][0]][1]].hex(), repl.get(e.id, e.jp))
                         for e, (at, _) in ordered if start <= at < end and e and self.kind[e.id]]
                if len(slots) != text.count("[slot:"):
                    raise ValueError(f"{entry.id}: {len(slots)} [slot:…] codes must stay: {text}")
                new = encode_message(text, self.data[offset:start], slots)
            else:
                new = encode_arg(arg[0], arg[1], text)
            out += self.data[pos:start]
            spans.append((start, end, len(out), len(out) + len(new)))
            if arg is None:
                self.moved[offset] = [len(out) - (start - offset)]
                if "[np]" in text:
                    self.moved[offset] += [len(out) + e[1] for e in walk(new, 0) if e[0] == "cmd" and e[2] == 3]
            out += new
            pos = end
        out += self.data[pos:]
        first = 8 + 8 * struct.unpack_from("<I", self.data, 4)[0]
        ends = [end for _, end, _, _ in spans]
        for i, (label, offset) in enumerate(labels(self.data)):
            if offset < first:  # the placeholder label of episode1 and episode3
                continue
            n = bisect.bisect_right(ends, offset)  # spans wholly before the label
            moved = offset + (spans[n - 1][3] - spans[n - 1][1] if n else 0)
            if n < len(spans) and offset > spans[n][0]:
                # a timed choice: the message runs on across labels, so take the same label command in the new bytes
                start, end, new_start, new_end = spans[n]
                nth = label_commands(self.data, start, end).index(offset)
                moved = label_commands(out, new_start, new_end)[nth]
            struct.pack_into("<I", out, 12 + 8 * i, moved)
        return bytes(out)


def label_commands(data, start, end):
    return [e[1] for e in walk(data, start, end) if e[0] == "cmd" and e[2] == 1]


# ---- dat/Logic.dat: the logic diagrams ----

def section_pairs(data):
    count = struct.unpack_from("<I", data, 0)[0]
    return [struct.unpack_from("<II", data, 4 + 8 * i) for i in range(count)]


class Logic:
    """Sections (one per diagram), each a header holding absolute record offsets, then the records.
    Profile record: u16 id, u16 lines, that many NUL-ended XOR strings. Topic record: u8 id, u8 slots, u16 0,
    then 0x30-byte slots (u16 label id, 46-byte XOR string). Other records hold no text."""

    def __init__(self, data):
        self.data = data
        self.entries, self.spans = [], []
        starts = [offset for _, offset in section_pairs(data)] + [len(data)]
        self.sections = []  # (start, first record, [record offsets], end)
        for start, end in zip(starts, starts[1:]):
            first = struct.unpack_from("<I", data, start + 16)[0]
            words = struct.unpack_from(f"<{(first - start - 16) // 4}I", data, start + 16)
            records = sorted(set(w for w in words if w))
            if records[0] != first or records[-1] >= end:
                raise ValueError(f"Logic.dat: section {start:x} has a header word that is not a record")
            self.sections.append((start, first, records, end))
            for a, b in zip(records, records[1:] + [end]):
                self.read(a, data[a:b])

    @staticmethod
    def kind(record):
        if record[1] and len(record) == 4 + 0x30 * record[1] and record[2:4] == b"\0\0":
            return "topic"
        lines = struct.unpack_from("<H", record, 2)[0]
        if 2 <= lines <= 5 and len(record) >= 36:
            body = record[4:].split(b"\0", lines)
            if len(body) > lines and re.search("[\u3040-\u30ff\u4e00-\u9fff]", xor(body[0]).decode("cp932", "ignore")):
                return "profile"
        return None

    def read(self, offset, record):
        kind = self.kind(record)
        if kind == "profile":
            lines = struct.unpack_from("<H", record, 2)[0]
            parts = record[4:].split(b"\0", lines)[:lines]
            text = "[n]".join(decode(xor(p)) for p in parts)
            self.entries.append(Entry(f"logic:{offset:x}", "logic_profile", text))
            self.spans.append((offset + 4, offset + 4 + sum(len(p) + 1 for p in parts)))
        elif kind == "topic":
            for i in range(record[1]):
                slot = 4 + 0x30 * i + 2
                raw = record[slot:slot + 46].split(b"\0")[0]
                if raw:
                    self.entries.append(Entry(f"logic:{offset + slot:x}", "logic_topic", decode(xor(raw)), 45))
                    self.spans.append((offset + slot, offset + slot + 46))

    def record(self, offset, record, texts):
        kind = self.kind(record)
        if kind == "profile":
            entry = texts.get(f"logic:{offset:x}")
            lines = [xor(encode(line)) for line in entry.split("[n]")]
            count = struct.unpack_from("<H", record, 2)[0]
            if len(lines) != count:
                raise ValueError(f"logic:{offset:x}: {len(lines)} lines, the record has {count}")
            body = record[:4] + b"".join(line + b"\0" for line in lines)
            return body + bytes(4 - len(body) % 4)
        if kind == "topic":
            out = bytearray(record)
            for i in range(record[1]):
                slot = 4 + 0x30 * i + 2
                text = texts.get(f"logic:{offset + slot:x}")
                if text is not None:
                    out[slot:slot + 46] = field(xor(encode(text)), 46)
            return bytes(out)
        return record

    def build(self, repl):
        texts = {e.id: repl.get(e.id, e.jp) for e in self.entries}
        out = bytearray(self.data[:self.sections[0][0]])
        starts = []
        for start, first, records, end in self.sections:
            new_start = len(out)
            starts.append(new_start)
            out += self.data[start:first]
            moved = {}
            for a, b in zip(records, records[1:] + [end]):
                moved[a] = len(out)
                out += self.record(a, self.data[a:b], texts)
            for i in range((first - start - 16) // 4):
                at = new_start + 16 + 4 * i
                word = struct.unpack_from("<I", out, at)[0]
                if word:
                    struct.pack_into("<I", out, at, moved[word])
        for i, start in enumerate(starts):
            struct.pack_into("<I", out, 8 + 8 * i, start)
        return bytes(out)


# ---- dat/OccultFile.dat: the urban-legend encyclopedia ----

class Occult:
    """u32 count, (u32 id, u32 offset) pairs. Record: u16 category, id, 1, body lines; 70-byte XOR title; 14 bytes
    of other data; the body as NUL-ended XOR lines; padded to 4."""

    def __init__(self, data):
        self.data = data
        self.entries, self.spans = [], []
        count = struct.unpack_from("<I", data, 0)[0]
        self.index = [struct.unpack_from("<II", data, 4 + 8 * i) for i in range(count)]
        ends = [offset for _, offset in self.index[1:]] + [len(data)]
        self.records = []
        for (ident, offset), end in zip(self.index, ends):
            lines = struct.unpack_from("<H", data, offset + 6)[0]
            body, pos = [], offset + 92
            for _ in range(lines):
                raw = cstr(data, pos)
                body.append(decode(xor(raw)))
                pos += len(raw) + 1
            if any(data[pos:end]):
                raise ValueError(f"OccultFile.dat: record {ident} has data after its {lines} lines")
            title = data[offset + 8:offset + 78].split(b"\0")[0]
            self.entries.append(Entry(f"occult:{ident}:title", "occult_title", decode(xor(title)), 69))
            self.entries.append(Entry(f"occult:{ident}:body", "occult_body", "[n]".join(body)))
            self.spans += [(offset + 8, offset + 78), (offset + 92, pos)]
            self.records.append((ident, offset))

    def build(self, repl):
        texts = {e.id: repl.get(e.id, e.jp) for e in self.entries}
        head = 4 + 8 * len(self.index)
        out = bytearray(self.data[:head])
        for i, (ident, offset) in enumerate(self.records):
            title = field(xor(encode(texts[f"occult:{ident}:title"])), 70)
            lines = texts[f"occult:{ident}:body"].split("[n]")
            struct.pack_into("<I", out, 8 + 8 * i, len(out))
            record = bytearray(self.data[offset:offset + 8]) + title + self.data[offset + 78:offset + 92]
            struct.pack_into("<H", record, 6, len(lines))
            record += b"".join(xor(encode(line)) + b"\0" for line in lines)
            out += pad(bytes(record))
        return bytes(out)


# ---- dat/keyword.dat: the keyword list ----

class Keywords:
    """u32 count; 7 u32 per keyword: (u16 id, u16 word bytes), word offset, category, (u16, u16 reading bytes),
    reading offset, reading offset, flags. Then plain Shift-JIS strings, each NUL-ended and padded to 2."""

    # the readings are kana printed over a name: not extracted, and dropped when the word is translated
    PARTS = (("word", 1, "keyword"), ("family", 4, None), ("given", 5, None))

    def __init__(self, data):
        self.data = data
        count = struct.unpack_from("<I", data, 0)[0]
        self.rows = [list(struct.unpack_from("<7I", data, 4 + 28 * i)) for i in range(count)]
        # the file goes on past the last string with a stale copy of the pool's last 412 bytes, kept as it is
        last = max(row[column] for row in self.rows for _, column, _ in self.PARTS)
        self.pool_end = last + len(cstr(data, last)) // 2 * 2 + 2
        self.entries, self.spans = [], []
        for i, row in enumerate(self.rows):
            for name, column, box in self.PARTS:
                raw = cstr(data, row[column])
                if raw and raw != "\u3000".encode("cp932"):
                    if box:
                        self.entries.append(Entry(f"keyword:{i}:{name}", box, decode(raw)))
                    self.spans.append((row[column], row[column] + len(raw)))

    def build(self, repl):
        texts = {e.id: repl.get(e.id, e.jp) for e in self.entries}
        head = 4 + 28 * len(self.rows)
        table, pool = bytearray(self.data[:4]), bytearray()
        for i, original in enumerate(self.rows):
            row = list(original)
            sizes = []
            for name, column, box in self.PARTS:
                key = f"keyword:{i}:{name}"
                raw = encode(texts[key]) if key in texts else cstr(self.data, original[column])
                if box is None and f"keyword:{i}:word" in repl:
                    raw = b""
                sizes.append(len(raw))
                row[column] = head + len(pool)
                pool += raw + bytes(2 - len(raw) % 2)
            row[0] = (original[0] & 0xFFFF) | sizes[0] << 16
            if original[3]:
                row[3] = sizes[1] | sizes[2] << 16
            table += struct.pack("<7I", *row)
        return bytes(table + pool) + self.data[self.pool_end:]


# ---- arm9: system messages, menus, names, sound-room titles ----

# (first title, record size, title field, records, box): titles inside a table, found by no pointer: the sound room's
# tracks (one kanji each) and the side stories
TITLE_TABLES = ((0x60550, 16, 12, 25, "sound_title"), (0x60740, 40, 32, 18, "sukima_title"))
# first offset -> the box its strings are drawn in, up to the next row (seen in-game: docs/boxes.tsv)
SYSTEM_BOXES = ((0x65D48, "button"), (0x65D58, "button_pair"), (0x6AC44, "button"), (0x6AC4C, "prompt"),
                (0x6AC80, "chapter_label"), (0x6AD78, "prompt"), (0x6AF28, "save_label"), (0x6AF5C, "menu_help"),
                (0x6B0F4, "name_title"), (0x6B100, "name"), (0x6B108, "name_title"), (0x6B114, "name"),
                (0x6B120, "prompt"), (0x6B25C, "db_label"), (0x6B3C8, "notice_top"), (0x6B3D8, "notice_bottom"),
                (0x6B3F4, "notice"), (0x6B424, "sound_condition"), (0x6B724, "sound_locked"),
                (0x6B744, "sukima_chapter"), (0x6B774, "sukima_name"), (0x6B77C, "sukima_chapter"),
                (0x6B784, "sukima_name"), (0x6B7D8, "sukima_chapter"), (0x6B7E4, "sukima_name"),
                (0x6B880, "sukima_title"), (0x6C69C, "save_label"))
COPIED = {0x6C69C: 14}  # copied by a fixed-length loop (into the save): written in place, at most this many bytes
NOT_DRAWN = {0x65B14}  # "cannot open the file": formatted into a buffer nothing draws
ARM9_TEXT = (0x65000, 0x6D000)  # pointer-reached strings live here
NAME_GRID = (0x66B88, 0x6AC40)  # name-entry kana and kanji pages: data for the Japanese keyboard, not text
JAPANESE = re.compile("[\u3000-\u30ff\u4e00-\u9fff\uff01-\uff60\u337b]")
# digits the code adds a value to (slot, track and file numbers, play time), their separators, blanks and the mask
# star: not text
COUNTER = re.compile("[０-９／－：＊\u3000]+")


def system_box(offset):
    return [box for first, box in SYSTEM_BOXES if first <= offset][-1]


def arm9_pointers(data):
    """{arm9 offset: number of words pointing at it}."""
    found = {}
    for (value,) in struct.iter_unpack("<I", data[:len(data) // 4 * 4]):
        if 0x02000000 <= value < 0x02000000 + len(data):
            found[value - 0x02000000] = found.get(value - 0x02000000, 0) + 1
    return found


class Arm9:
    """The decompressed arm9. Every string is rewritten in place: growing one past its slot needs relocation."""

    def __init__(self, data):
        self.data = data
        self.entries, self.spans, self.slot = [], [], []
        for offset in sorted(arm9_pointers(data)):
            if not ARM9_TEXT[0] <= offset < ARM9_TEXT[1]:
                continue
            if NAME_GRID[0] <= offset < NAME_GRID[1]:
                continue
            raw = cstr(data, offset)
            try:
                text = raw.decode("cp932")
            except UnicodeDecodeError:
                continue
            if JAPANESE.search(text) and not COUNTER.fullmatch(text) and offset not in NOT_DRAWN:
                self.add(offset, raw, system_box(offset), (len(raw) + 4) // 4 * 4, COPIED.get(offset, 0))
        for first, size, width, count, box in TITLE_TABLES:
            for i in range(count):
                offset = first + size * i
                raw = data[offset:offset + width].split(b"\0")[0]
                if JAPANESE.search(raw.decode("cp932")):
                    self.add(offset, raw, box, width, width - 1)
        for offset in sorted(NOT_DRAWN):  # after the entries' own spans, which pair with self.entries
            self.spans.append((offset, offset + len(cstr(data, offset))))

    def add(self, offset, raw, box, slot, limit):
        self.entries.append(Entry(f"arm9:{offset:x}", box, decode(raw), limit))
        self.spans.append((offset, offset + len(raw)))
        self.slot.append(slot)

    def build(self, repl):
        out = bytearray(self.data)
        for entry, (offset, _), slot in zip(self.entries, self.spans, self.slot):
            text = repl.get(entry.id, entry.jp)
            raw = encode(text)
            if text != entry.jp:
                out[offset:offset + slot] = field(raw, slot)
            else:
                out[offset:offset + len(raw)] = raw
        return bytes(out)


# ---- dat/Selecter.dat: the chapter titles ----

class Selecter:
    """u32 count, count u32 offsets. Record (0x48 bytes): XOR title in 32, short name in 16, 24 of other data.
    The encyclopedia heads its entries with the title; nothing draws the short name."""

    def __init__(self, data):
        self.data = data
        self.entries, self.fields = [], []
        count = struct.unpack_from("<I", data, 0)[0]
        records = struct.unpack_from(f"<{count}I", data, 4)
        for i, start in enumerate(records):
            raw = data[start:start + 32].split(b"\xff")[0].split(b"\0")[0]
            self.entries.append(Entry(f"selecter:{i}:title", "chapter_title", decode(xor(raw)), 31))
            self.fields.append((start, 32))
        self.spans = [(start, start + 32) for start in records] + [(start + 32, start + 48) for start in records]

    def build(self, repl):
        out = bytearray(self.data)
        for entry, (start, size) in zip(self.entries, self.fields):
            if entry.id in repl:  # an untouched field keeps the dump's bytes
                out[start:start + size] = field(xor(encode(repl[entry.id])), size)
        return bytes(out)


# ---- every source ----

SCRIPTS = {"op": "opening", "ep0": "episode0", "ep1": "episode1", "ep2": "episode2", "ep3": "episode3",
           "hitomi": "hitomi", "kirisaki": "kirisaki", "ranko": "ranko", "yuka": "yuka", "sukima": "sukima"}
DATA = {"logic": ("dat/logic.dat", Logic), "occult": ("dat/OccultFile.dat", Occult),
        "keyword": ("dat/keyword.dat", Keywords), "selecter": ("dat/Selecter.dat", Selecter)}


def sources(image):
    """{source name: parsed object} for a build.Image of the original dump. The name is the script/<name>.tsv stem."""
    out = {name: Script(image.files[f"dat/{name}.dat"], key) for key, name in SCRIPTS.items()}
    out.update({name: cls(image.files[path]) for name, (path, cls) in DATA.items()})
    out["arm9"] = Arm9(image.arm9)
    return out
