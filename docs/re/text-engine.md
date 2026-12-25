# Text engine and the English patches

Code: `asm/vwf.s` (routines), `tools/hooks.py` (patch table, extra block, string relocation), `tools/insert.py`
(wrapping and limits), `tools/latin.py` + `fonts/latin.txt` (glyphs). Everything here was seen in the emulator on a
marker or measuring build unless it says "static" (read from the disassembly only).

## Extra code block

`hooks.py` adds a third autoload entry at 0x02134320, the end of .bss and the start of the main arena. crt0 copies
the block there at boot, and the arena start (literal at file offset 0x4F0B4) moves up by its size. It holds the hook
code, then every relocated system string. Nothing already in arm9 moves, so the warp's addresses (`debug.md`) stay
valid.

## Fonts

- Text object 0x02084B80: font slot n is 12 bytes at +4 + 12n: the file, then the SDK's `NNSG2dFont` **by value**
  (two words). Routines take the address of that struct, not a pointer stored in it.
- `font_00` was Huffman-packed and is stored plain. The loader (0x02002848) looks at the first byte's high half (1 LZ,
  2 Huffman, 3 RLE, else plain) and drops the first word of a plain file, so four zero bytes go in front.
- Full-width glyphs keep their 12 px, so Japanese looks as before on every screen.

## Message box

- Text starts at x 8, 20 px a line, down to y 196. The start command `0003` holds y in its second-to-last word: 230
  gives 4 lines, smaller values more (up to 9). `insert.page_lines`. The word before it is a left margin, 0 in all but
  three messages (`ep0:a368` 42, `ep0:12718` 30, `ep1:56dc` 96), which the wrap does not know: keep their lines short.
- A line holds 232 px; the page icon needs about 12 px after the last one, and still fits.
- `[c:00d2]` left margin, `[c:00d4]` y, `[c:00d6]` pixels to skip, `[c:00d9]` a 16 px icon. A line the build adds
  starts at the margin, so skips that centre a line only hold for lines the translator broke.
- Choices are the part between `[c:0066]` and `[c:0067]`, drawn on the bottom screen: 6 lines in all, 216 px less the
  skips and icons in front. The first skip counts from -32. `[c:006c:…]` conditions show one of two copies of a choice:
  translate both the same.
- The message array (0x020C05D4) takes 220 characters; the wrap starts a new page before 212. 500 glyph records a
  frame (both static).
- The game advances every character by the font's cell width; `char_width` returns the glyph's own width.

**Pages the build adds** (`insert.flow`): a full page ends after its last whole sentence, else after a comma or dash
(`tools/debug/overflow.py` lists those). Every page starts with a copy of the message's `0003`, so all share its number,
and the game knows a message only by (label, number): the read flags, and the log (labels u32 at 0x020AC4BC, numbers u8
at 0x020BC4BC, 0x4000 entries; written by 0x02015374 at each `0004`, looked up by 0x02014550). So an added page end is
`ff 08 04 00 <page>`, and `asm/log.s` keeps the page in the top byte of the logged label and marks a message as read only
after its last page. A game loaded in the middle of such a message starts it again at page 1.

**Save list preview** (0x02015AD0): the first 36 letters of the message at the save's label, read from the script each
time the list opens; `asm/preview.s` ends it after a whole word.

Two ASCII letters in a row are read as one 16-bit unit (NITRO SDK). `next_unit` gives the same split everywhere.

## Menu strings

The string-width and string-draw routines (0x020023DC, 0x02001DDC) are replaced whole; both read at most 64 bytes, as
before. Places that took "6 px a byte" to centre a string or size its canvas get `six_pixels` in place of their
`strlen`; it returns the true width in 6 px units.

Names print given name first in the save slot, the side-story subject and the name confirmation (decision D1). In the
script it is up to the translation: `[name:8]` is the surname, `[name:9]` the given name.

## Strings that are not passed by pointer

- `arm9:6c69c` is copied into the save by a 14-byte loop, so it is written in place and limited to 14 bytes
  (`textfmt.COPIED`). `tools/debug/inline_reads.py` looks for others and found none.
- The names of a new game were built byte by byte at 0x02015E5C; that code now copies `arm9:6b100` and `6b114`. Each
  script file sets the names again with 0323 (`name_default`), so all of them must be spelled the same.
- Track names (0x60550, 12-byte fields) and side-story titles (0x60740) are fixed tables, written in place.

## Keywords

`[var:XXXX]` draws the keyword with that little-endian id between two full-width brackets, with its reading above.
Their 4 px of ink stood in 12 px cells and left gaps in English: `latin.patch_font` cuts both glyphs to 5 px.
Ten messages ask for id 245 (`[var:f500]`, "the woman's name is …"), which `keyword.dat` lacks: the original shows
empty brackets too. The getters (0x0201E448, 0x0201E564, 0x0201E5D0) left the caller's stack buffer as it was for an
unknown id, which drew old text as a reading; they now start with an empty string.

## Name entry

RAM block 0x0212ABDC: +6 cells, +8 the cells (u16 each), +0xB0 cursor. The build sets 8 cells of 11 px (were 18 px
apart), also behind the three confirmation pop-ups, opens on the letters page and replaces that page's full-width
letters with ASCII. A name is 8 letters at most, and the wrap reserves 64 px for one (eight of the widest). Typing, delete, "default", both
confirmations and a save were run on the English build. In a route, tap a key (it only selects)
and press A to enter it.

## Logic diagram

`07DC` clears, `07D8 n` picks a file's diagram, `07D7 1/0` turns the menu's logic entry on and off. Parts appear when
their story flag is set: the warp's `NODES` shows all of them. Y cycles the modes: free cursor, keyword slots (A opens
the keyword list, with the topic bar below), notes (profiles). Topics are 45 bytes; `#` starts their second line.
Node headings (服部江利沙) and the mode bars are pictures.

`0579` (`logic_slot`) is the F.O.A.F. file banner at the top right, shown for a few seconds. Its text starts on the
banner's edge, so the build puts a space in front. 167 px hold. Its record (8 of 0x4E bytes at 0x020A2350, raised by
0x0200A3C4, drawn by 0x0200A24C) kept 30 bytes of text, colours right behind: `asm/banner.s` keeps the whole text elsewhere.

## Not text

- Short names in `dat/Selecter.dat`: no code draws them. Its long titles are the chapter line of the database list.
- Text runs outside every message (メッセージウィンドウ): never drawn; an English build drops them.
- `arm9:65b14`: never drawn. `arm9:65d58` ("yes no") is measured, never drawn: the pop-up's smallest width.

## Boxes

`docs/boxes.tsv` lists every group, its width and its shot; `python -X utf8 tools/boxes_check.py` is the gate.
`tools/debug/torture.py` shoots the message box's hard cases: every glyph, full lines, automatic pages, choices,
names, `[|]`.
