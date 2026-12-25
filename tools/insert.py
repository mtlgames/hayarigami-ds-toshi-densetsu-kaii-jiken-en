#!/usr/bin/env python3
"""English text -> what each box stores: wrapping, paging, character codes. Used by build.py and marker.py.

A message is written as running text. The build breaks its lines at LINE pixels and starts a new page when the
message's box is full ([np]: the engine's page break, then a new message). Codes stay where the translator put them;
[n] forces a line break. Notes: docs/re/text-engine.md."""
import hashlib
import json
import re
import struct

import extract
import hooks
import latin
import textfmt

LINE = 232  # px of a message line: 240 draw, but the page icon needs the end of the last one
PITCH, BOTTOM = 20, 196  # px from line to line; a line must start above this y
CHOICE, CHOICES = 216, 6  # px from the left edge a choice line may reach; lines in the choice box
ICON = 16  # px of a [c:00d9:...] mark
ENTRIES = 212  # characters, spaces and line breaks on a page, choices included: the engine keeps 220
NAME, CELLS = 48, 8  # px of a name on the save and confirmation screens; letters of the name entry
WIDEST = 64  # px the wrap reserves for a [name:N]: eight of the widest letters, whatever the player types
BODY = 214  # px of an encyclopedia line
PROFILE = 200  # px of a logic-diagram profile line
STRING = 63  # letters on one line of a menu string: the engine copies 64 bytes
# px and lines of every other box; [n] and, in logic topics, # break the line. Shots: docs/boxes.tsv
BOX = {"logic_topic": (228, 2), "logic_slot": (167, 1), "keyword": (144, 1),
       "occult_title": (236, 1), "chapter_title": (156, 1), "db_label": (156, 1),
       "sound_title": (52, 1), "sound_locked": (52, 1), "sound_condition": (132, 1),
       "sukima_title": (152, 1), "sukima_chapter": (56, 1), "sukima_name": (100, 1), "save_label": (100, 1),
       "chapter_label": (72, 1), "prompt": (184, 3), "button": (40, 1), "button_pair": (100, 1),
       "menu_help": (184, 1), "name_title": (100, 1), "name_prompt": (180, 1), "name": (NAME, 1),
       "name_default": (NAME, 1),
       "notice": (184, 1), "notice_top": (134, 1), "notice_bottom": (164, 1)}
# commands changed in a script file, {file: [(old, new)]}. The haiku's first column (tex5918, 32x128) was drawn 96 px
# high: 01F9 and 01F8 give the rectangle of picture 1 as x, y, width, height
COMMANDS = {"ranko": [(bytes.fromhex(f"{op} 2000 6000 {frames} 0100"), bytes.fromhex(f"{op} 2000 8000 {frames} 0100"))
                      for op in ("ff10f901 0000 0000", "ff0cf801")
                      for frames in ("0000", "6400")]}  # set up at once, then uncovered in 100 frames
# A slip of the original: this copy of Kogure's line lacks the wait for a button its two twins have, so the next message
# wipes it at once.
MENDED = {"ep2:41484": ("[n][wait:20]", "[wait:20][w]")}
CODE = re.compile(r"(\[[^\]]*\])")
GAP = re.compile(r"((?<!\bDr\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bMrs\.) )")  # where a line may break: not between title and name
BREAKS = ("[n]", "[w]", "[p]", "[np]", "[e]")
REGION = re.compile(r"^(.*?)((?:\[n\])?(?:\[[^\]]*\])*\[c:0066\])(.*)(\[c:0067\].*)$", re.S)
PICK = re.compile(r"(\[choice:[^\]]*\])(.*?)(\[/choice\])", re.S)
PLACE = re.compile(r"\[c:(00d2|00d6):([0-9a-f]{4})\]")  # start the text at this pixel
LINES = re.compile(r"(\[(?:n|w|p|np|e)\])")
RUBY = re.compile(r"\[/?rb[^\]]*\]")
SHOWN = re.compile(r"\[(?:name|var):|\[c:00d9:|(?:^|\])[^\[\]]*[^\s\[\]]")  # what a piece draws: a name, an icon, letters
SENTENCE = re.compile(r"(?:[.!?]|--(?=[\"'>]))[\"'>)]*$")  # letters that end one, quotes included
ABBREVIATION = re.compile(r"(?:^|[^A-Za-z])(?:Mr|Mrs|Ms|Dr|St|No|vs|[A-Z])\.$")
CLAUSE = re.compile(r"(?:[,;:]|--|\.\.\.)[\"'>)]*$")
# a wait for a button in front of a page's first letters: after a page turn, which waits too, it shows an empty box
PAUSE = re.compile(r"^((?:\[(?!pause:)[^\]]*\])*)\[pause:[^\]]*\]")
# one word alone on the last line (after the wrap's own break): the word before it goes down with it
ALONE = re.compile(r"(?<=[^ \]\n]) ((?:(?!\[(?:n|w|p|np|e)\])[^ \n])+)\n((?:(?!\[(?:n|w|p|np|e)\])[^ \n])+)"
                   r"(?=\[(?:n|w|p|np|e)\]|$)")
MIDDLE = 124  # px from the left edge of the text to the middle of the screen, as the Japanese centres its lines


class Fit(ValueError):
    """The English does not fit its box."""


def number(code):
    """The s16 argument of a [c:op:hhhh] code."""
    return struct.unpack("<h", bytes.fromhex(code[8:12]))[0]


def code_width(code, words):
    if code.startswith("[name:"):
        return WIDEST
    if code.startswith("[var:"):  # draws keyword XXXX (little-endian id) between two brackets
        return 2 * latin.BRACKET + latin.text_width(words.get(int.from_bytes(bytes.fromhex(code[5:-1]), "little"), "        "))
    if code.startswith("[c:00d9:"):
        return ICON
    if code.startswith("[c:00d6:"):  # pixels to skip
        return number(code)
    return 0


def atoms(text, words):
    """Split at spaces: (pixels, text) of each unbreakable piece, a space, or (None, code) for a break or a code that
    places the text."""
    out, piece, size = [], "", 0
    for part in CODE.split(text):
        if part in BREAKS or part.startswith(("[c:00d2:", "[c:00d4:")):
            if piece:
                out.append((size, piece))
            out.append((None, part))
            piece, size = "", 0
        elif part.startswith("[") and part.endswith("]"):
            piece += part
            size += code_width(part, words)
        else:
            for word in GAP.split(part):
                if word == " ":
                    if piece:
                        out.append((size, piece))
                    out.append((0, " "))
                    piece, size = "", 0
                else:
                    piece += word
                    size += latin.text_width(word)
    if piece:
        out.append((size, piece))
    return out


def page_lines(y):
    """Lines that fit under a message's start command, whose second value is y."""
    return max(1, (BOTTOM - max(0, y - 122) - 8) // PITCH)


def start_y(head):
    return int.from_bytes(head[-6:-4], "little")


def flow(text, words, line, lines):
    """Break running text into lines and pages. A page that fills up ends after its last whole sentence, or else after
    a comma or dash, so that no sentence is cut where the box happens to be full."""
    pieces, early = atoms(text, words), set()
    while True:
        out, cut = lay(pieces, line, lines, early)
        if cut is None:
            return ALONE.sub("[n]\\1 \\2", out).replace("\n", "[n]")
        early.add(cut)


def shown(piece):
    return CODE.sub("", piece)


def lay(pieces, line, lines, early):
    """(text, None), or (None, index of the gap where the page that overflowed should end). early: such gaps so far.
    Spaces that open a line the translator broke stay (they centre it)."""
    out, left, x, row, gap = [], 0, 0, 1, 0
    fresh = False  # nothing drawn yet on a page the build added
    placed = {}  # the last margin and height codes: a page the build adds starts with them again
    said, sentence, clause = "", None, None  # last letters on this page; its last gaps after a sentence, a clause

    def rest(at):
        """Pixels from this gap to the end of its sentence."""
        total = 0
        for i in range(at + 1, len(pieces)):
            size, piece = pieces[i]
            if size is None and piece in ("[p]", "[np]", "[e]"):
                break
            total += latin.SPACE if piece == " " else size or 0
            if SENTENCE.search(shown(piece)) and not ABBREVIATION.search(shown(piece)):
                break
        return total

    def newline(code):
        nonlocal x, row, gap, fresh
        x, gap = left, 0
        if code in ("[n]", "[w]") and row >= lines:
            code = "[np]"
        out.append(code)
        fresh = code == "[np]"
        if fresh:
            out.extend(placed.values())
        row = 1 if code in ("[np]", "[p]", "[e]") else row + 1

    last = max((i for i, (size, piece) in enumerate(pieces) if size is not None and SHOWN.search(piece)), default=-1)
    for i, (size, piece) in enumerate(pieces):
        if i in early:
            newline("[np]")
            said, sentence, clause = "", None, None
            continue
        if piece in (" ", "[n]", "[w]") and i < last:
            after = next((shown(p) for size_, p in pieces[i + 1:] if size_ is not None and shown(p).strip()), "")
            if SENTENCE.search(said) and not ABBREVIATION.search(said) and not after[:1].islower():
                sentence, clause = i, None
            elif CLAUSE.search(said) and row > 1:
                clause = i
        elif piece in ("[p]", "[np]", "[e]") or piece.startswith("[c:00d4:"):
            said, sentence, clause = "", None, None
        if size is None:
            if i > last and row >= lines and piece in ("[n]", "[w]"):  # a new page would be an empty box
                if piece == "[w]":
                    out.append(piece)
            elif piece.startswith("[c:00d2:"):
                out.append(piece)
                left = x = number(piece)
                placed["margin"] = piece
            elif piece.startswith("[c:00d4:"):
                out.append(piece)
                lines, row, x = page_lines(number(piece)), 1, left
                placed["height"] = piece
            else:
                newline(piece)
        elif piece == " ":
            gap += latin.SPACE
        else:
            if left + size > line:
                raise Fit(f"{size} px word in a {line - left} px line: {piece}")
            if x > left and x + gap + size > line:
                if row >= lines:
                    full = 0.9 * lines * (line - left)  # what a page holds, less the ragged line ends
                    for cut in (sentence, clause):
                        if cut is not None and rest(cut) <= full:
                            return None, cut
                    said, sentence, clause = "", None, None
                newline("[n]")
                if out[-1] == "[n]":
                    out[-1] = "\n"  # the wrap's own line break, for ALONE
            out.append(" " * (gap // latin.SPACE))
            x, gap = x + gap + size, 0
            if fresh:
                piece = PAUSE.sub("\\1", piece)
                fresh = not SHOWN.search(piece)
            out.append(piece)
            said = shown(piece).strip() or said
    return "".join(out), None


def wrap_choices(region, words):
    """Every [choice] of a region in its own lines on the bottom screen, 0066 to 0067. What stands between the
    choices only places them: the text of a choice starts where the last 00D6 and 00D9 codes before it left off, and
    a line the build adds must be moved there again. Returns the region and its number of lines."""
    out, pos, seen, used = [], 0, set(), 0
    for m in PICK.finditer(region):
        between = region[pos:m.start()]
        out.append(between)
        pos = m.end()
        x, first = 0, True
        for code in re.findall(r"\[c:00d[69]:[0-9a-f]*\]", between):
            x += code_width(code, words) - (32 if first and "00d6" in code else 0)  # the first one counts from -32
            first = False
        room = CHOICE - x
        lines, current, size, gap = [], "", 0, 0
        wrapped = False  # the last break is the wrap's own
        for width, piece in atoms(re.sub(r"\[n\]\[c:00d6:[0-9a-f]{4}\]", "[n]", m[2]), words):
            if piece == "[n]":
                lines.append(current)
                current, size, gap, wrapped = "", 0, 0, False
            elif width is None:
                raise Fit(f"{piece} inside a choice")
            elif piece == " ":
                gap += latin.SPACE
            elif width > room:
                raise Fit(f"{width} px word in a {room} px choice: {piece}")
            else:
                if size and size + gap + width > room:
                    lines.append(current)
                    current, size, gap, wrapped = "", 0, 0, True
                current += " " * (gap // latin.SPACE) + piece
                size, gap = size + gap + width, 0
        lines.append(current)
        if wrapped and " " not in current and lines[-2].count(" ") > 1:  # no word alone on the last line
            lines[-2], word = lines[-2].rsplit(" ", 1)
            lines[-1] = f"{word} {current}"
            if sum(width or 0 for width, piece in atoms(lines[-1], words)) > room:
                raise Fit(f"choice line too wide: {lines[-1]}")
        indent = f"[n][c:00d6:{struct.pack('<h', x).hex()}]" if x else "[n]"
        out += [m[1], indent.join(lines), m[3]]
        plain = CODE.sub("", m[2])
        if plain not in seen:  # a condition shows one of two copies of the same choice
            seen.add(plain)
            used += len(lines)
    out.append(region[pos:])
    if used > CHOICES:
        raise Fit(f"{used} lines of choices, the box holds {CHOICES}")
    return "".join(out)


def drawn(text, words, cell=None):
    """(pixels before the first letter, pixels of the letters) of one line; cell: a Japanese font's half cell."""
    start = size = 0
    seen = False
    for part in CODE.split(text):
        if part.startswith("[") and part.endswith("]"):
            width = number(part) if part.startswith("[c:00d2:") else code_width(part, words)
        elif cell:
            width = sum(cell if " " < c < "\x7f" else 2 * cell for c in part)  # a blank is a whole cell in either form
        else:
            width = latin.text_width(part)
        letters = part and not part.startswith("[") or part.startswith(("[name:", "[var:"))
        if letters and not seen:
            blank = len(part) - len(part.lstrip(" 　")) if cell and not part.startswith("[") else 0
            lead = 2 * (cell or 0) * blank
            start, width = start + lead, width - lead
            seen = width > 0
        if seen:
            size += width
        elif not letters:
            start += width
    return start, size


def centre(jp, words):
    """The pixel a message's Japanese lines are centred on; None when they are not all placed around the middle."""
    if "[c:0066]" in jp or not PLACE.search(jp):
        return None
    source = [line for line in LINES.split(RUBY.sub("", jp))[::2] if drawn(line, words, 6)[1]]
    spots = [(PLACE.search(line), *drawn(line, words, 6)) for line in source]
    middles = sorted(start + size / 2 for _, start, size in spots)
    middle = middles[len(middles) // 2]
    centred = all(code for code, _, _ in spots) and any(start for _, start, _ in spots) and \
        abs(middle - MIDDLE) <= 16 and middles[-1] - middles[0] <= 18
    return middle if centred else None


def place(text, jp, words):
    """Lines the Japanese puts at a fixed pixel ([c:00d2:x] or [c:00d6:x]). When all of them are centred, the English
    ones are centred on the same spot, whatever breaks the translator chose; otherwise a line that would run out of
    the box starts further left. A placing code in the middle of an English line is dropped."""
    if "[c:0066]" in jp or not PLACE.search(jp):
        return text
    middle = centre(jp, words)
    parts = LINES.split(text)
    sizes = [drawn(line, words) for line in parts[::2]]
    kind = PLACE.search(jp)[1]
    left = {}  # pixel the Japanese starts at -> pixel the English starts at: lines of one column move together
    for line, (_, size) in zip(parts[::2], sizes):
        for code in PLACE.findall(line)[:1]:
            at = number(f"[c:{code[0]}:{code[1]}]")
            left[code] = min(left.get(code, at), max(0, LINE - size))
    out = []
    for line, (_, size), stop in zip(parts[::2], sizes, parts[1::2] + [""]):
        if middle is not None:
            line = PLACE.sub("", line)
            if size > LINE:
                raise Fit(f"{size} px in a centred line, break it with [n] ({LINE} px at most): {CODE.sub('', line)}")
            if size:
                spot = struct.pack("<h", max(0, round(middle - size / 2))).hex()
                line = f"[c:{kind}:{spot}]" + line.lstrip(" ")
        elif size and len(PLACE.findall(line)) == 1 and "[c:00d9:" not in line:
            code = PLACE.search(line)
            before = drawn(line[:code.start()], words)[1]
            line = line[:code.start()] + ("" if before else
                                          f"[c:{code[1]}:{struct.pack('<h', left[code.groups()]).hex()}]") + \
                line[code.end():]
        out += [line, stop]
    return "".join(out)


def wrap_message(text, words=None, y=230, line=LINE, fewer=0):
    """Break a message's lines and pages; its choices have their own box on the bottom screen."""
    words = words or {}
    region = REGION.match(text)
    lead, tail = text, ""
    if region:
        lead = region[1]
        tail = region[2] + wrap_choices(region[3], words) + region[4]
    lines = page_lines(y)
    wrapped = flow(lead, words, line, max(1, lines - fewer)) + tail
    if any(entries(page) > ENTRIES for page in re.split(r"\[np\]|\[p\]", wrapped)):
        # shorter pages; above choices that leaves fewer of the message's lines on the screen with them
        if fewer >= lines - 1 or "[c:00d4:" in lead:
            raise Fit(f"more than {ENTRIES} characters on one page")
        return wrap_message(text, words, y, line, fewer + 1)
    return wrapped


def entries(page):
    """What a page puts in the engine's character array. A name or keyword counts as 12 letters."""
    region = REGION.match(page)
    seen = set()
    if region:
        # between choices nothing is drawn, and a condition shows one of two copies of the same choice
        seen = {CODE.sub("", m[2]) for m in PICK.finditer(region[3])}
        page = region[1] + region[4]
    text = CODE.sub("", page) + "".join(seen)
    return len(text) + 12 * len(re.findall(r"\[(?:name|var):", page)) + page.count("[n]") + page.count("[w]") + \
        2 * len(seen)


def wrap_lines(text, line):
    """[n]-separated lines of a box that draws stored lines. No word stands alone on a paragraph's last line."""
    def fits(words):
        return latin.text_width(" ".join(words)) <= line and len(" ".join(words)) <= STRING

    out = []
    for paragraph in text.split("[n]"):
        rows = [[]]
        for word in paragraph.split(" "):
            if latin.text_width(word) > line:
                raise Fit(f"{latin.text_width(word)} px word in a {line} px line: {word}")
            if rows[-1] and not fits(rows[-1] + [word]):
                rows.append([])
            rows[-1].append(word)
        if len(rows) > 1 and len(rows[-1]) == 1 and len(rows[-2]) > 2 and fits(rows[-2][-1:] + rows[-1]):
            rows[-1].insert(0, rows[-2].pop())
        out += [" ".join(row) for row in rows]
    return "[n]".join(out)


def profile(text, jp):
    """A logic profile keeps its record's line count: short ones are filled with empty lines."""
    lines = wrap_lines(text, PROFILE).split("[n]")
    count = jp.count("[n]") + 1
    if len(lines) > count:
        raise Fit(f"{len(lines)} lines, the box holds {count}")
    return "[n]".join(lines + [""] * (count - len(lines)))


def fit(box, text, jp, words=None, y=230):
    """The stored form of one English string. y: of a message's start command."""
    if box == "msg":
        text = wrap_message(place(text, jp, words or {}), words, y)
    elif box == "occult_body":
        text = wrap_lines(text, BODY)
    elif box == "logic_profile":
        text = profile(text, jp)
    else:
        room, rows = BOX[box]
        if jp.startswith("[n]") and not text.startswith("[n]"):  # the game puts the player's names before it
            raise Fit("must start with [n], as the Japanese does")
        parts = re.split(r"\[n\]|#" if box == "logic_topic" else r"\[n\]", text)
        if len(parts) > max(rows, jp.count("[n]") + 1):
            raise Fit(f"{len(parts)} lines, the {box} box holds {rows}")
        for part in parts:
            if box in ("name", "name_default") and len(part) > CELLS:
                raise Fit(f"{len(part)} letters, a name holds {CELLS}: {part}")
            if latin.text_width(part) > room:
                raise Fit(f"{latin.text_width(part)} px in the {room} px {box} box: {part}")
            if len(part) > STRING:
                raise Fit(f"{len(part)} letters, a line holds {STRING}: {part}")
        if box == "logic_slot":  # the banner's edge is where the text starts: the Japanese has a bracket's blank there
            text = " " + text
    return latin.to_sjis(text)


def english():
    """{source: {id: English}} from script/*.tsv, with MENDED applied."""
    texts = {path.stem: {r["id"]: r["en"] for r in extract.read(path.stem) if r["en"]}
             for path in sorted(extract.SCRIPT.glob("*.tsv"))}
    left = dict(MENDED)
    for here in texts.values():
        for ident in here.keys() & left.keys():
            old, new = left.pop(ident)
            if here[ident].count(old) != 1:
                raise Fit(f"{ident}: insert.MENDED expects {old} once")
            here[ident] = here[ident].replace(old, new)
    if left:
        raise Fit(f"insert.MENDED: no English for {' '.join(left)}")
    return texts


def apply(image, texts):
    """Put English into a build.Image: fonts, arm9 engine work, every text file. Raises Fit with every misfit.
    Returns {script key: {message id offset: [offset of each page]}} for tools/debug/view.py."""
    sources = textfmt.sources(image)
    row_ids = [row[0] & 0xFFFF for row in sources["keyword"].rows]
    words = {row_ids[int(key.split(":")[1])]: text for key, text in texts.get("keyword", {}).items()
             if key.endswith(":word")}
    errors, stored = [], {}
    for name, source in sources.items():
        repl, here = {}, texts.get(name, {})
        for entry in source.entries:
            if entry.id in here:
                try:
                    y = start_y(source.head(entry)) if entry.box == "msg" else 0
                    repl[entry.id] = fit(entry.box, here[entry.id], entry.jp, words, y)
                    if entry.max and len(textfmt.encode(repl[entry.id])) > entry.max:
                        raise Fit(f"more than the {entry.max} bytes of its field")
                except Fit as error:
                    errors.append(f"{entry.id}: {error}")
        stored[name] = repl
    if errors:
        raise Fit(f"{len(errors)} strings do not fit\n" + "\n".join(errors[:40]))

    for key, name in textfmt.SCRIPTS.items():
        data = sources[name].build(stored[name], drop_strays=True)
        for old, new in COMMANDS.get(name, ()):
            if data.count(old) != 1:
                raise ValueError(f"{name}: {data.count(old)} times {old.hex()}")
            data = data.replace(old, new)
        image.files[f"dat/{name}.dat"] = data
    for name, (path, _) in textfmt.DATA.items():
        image.files[path] = sources[name].build(stored[name])
    for path, ink in latin.FONTS.items():
        font = latin.patch_font(latin.load(image.files[path]), ink).build()
        # font_00 was Huffman-packed: stored plain, a file starts with a word the loader (02002848) reads and drops
        image.files[path] = font if path in image.packed else bytes(4) + font

    code = hooks.Arm9(image.arm9)
    arm9 = sources["arm9"]
    for entry, (offset, _) in zip(arm9.entries, arm9.spans):
        if entry.id not in stored["arm9"]:
            continue
        raw = textfmt.encode(stored["arm9"][entry.id])
        if entry.max:  # a field of a table, read in place
            code.raw[offset:offset + entry.max + 1] = textfmt.field(raw, entry.max + 1)
        else:
            code.string(hooks.RAM + offset, raw)
    image.arm9 = code.finish()
    return {key: sources[name].moved for key, name in textfmt.SCRIPTS.items()}


def write(path, data, moved):
    """Save a ROM and, beside it, where its messages went (tied to the ROM by its SHA-1)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    path.with_suffix(".moved.json").write_text(
        json.dumps({"sha1": hashlib.sha1(data).hexdigest(), "moved": moved}), encoding="utf-8")
