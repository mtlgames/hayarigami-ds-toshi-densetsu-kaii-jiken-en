# Scenario bytecode and text encoding

Files: `dat/{opening,episode0-3,hitomi,kirisaki,ranko,yuka,sukima}.dat` (all LZ10 in NitroFS).
Reader: `tools/scriptdat.py`; dumps: `tools/unpack.py` (-> `work/unpack/`); claims checked by `tools/recon_check.py`.
Same engine family as the sequel (`../hayarigami-2-ds-toshidensetsu-kaii-jiken-en/docs/re/script.md`), with the
differences under "Unlike the sequel".

## Encoding

- **Verified** (decodes to fluent Japanese in all 10 files): text is Shift-JIS with every byte XORed with 0xFF.
  About 635,000 characters in text runs (ruby and repeated lines included).
- **Verified** (all files walk with no unreadable byte): commands and text runs start on multiples of 4; a text run
  ends at a NUL or at the next command's `FF`.
- **Verified:** command = `FF len opcode_lo opcode_hi args...`, `len` counts the 4 header bytes. 109 opcodes used.

## Pointers

- **Verified** (every label lands on opcode 0001): `u32 start`, `u32 count`, then `count` pairs
  `(u32 label id, u32 file offset)`. Offsets are absolute in the decompressed file, so **every insert that changes a
  length must rewrite this table**.
- **Verified:** jumps (opcode 0065, u32) go by label id of the same file, except 10047 and 50011, one of each per
  file, which are no file's label (guess: engine-defined targets).
- **Guess** (scan: no kana; from the sequel): `dat/*.tre` and `dat/story.did` hold ids and message numbers, no file
  offsets.

## Codes and string commands

Parser and writer: `tools/textfmt.py`; strings: `script/<file>.tsv` (`tools/extract.py`). The bytes are **verified**
by roundtrip (`tests/test_extract.py`: every entry's own string re-encodes to its bytes); what the codes below do on
screen was seen on the marker and torture builds (`text-engine.md`), except `[pause]` and `[kw]` (from the sequel; no
`[kw]` occurs in this game).

| Code | Bytes | Meaning |
|---|---|---|
| `[n] [w] [p] [e]` | 00CC + 2 args | new line, wait, new page, end |
| `[wait:N]` `[pause:hex]` | 00C9, 00CA | timed waits |
| `[rb:kana]…[/rb]` | 00D0, 00D1 | ruby |
| `[name:8]` `[name:9]` | 00D5 | the player's surname, given name |
| `[var:hex]` | 07D1 | the keyword with that little-endian id, in brackets |
| `[choice:hex]…[/choice]` | 0068, 0069 | choice, between `[c:0066]` and `[c:0067]` |
| `[c:00d2:s16]` `[c:00d4:s16]` | 00D2, 00D4 | left margin, y |
| `[c:00d6:s16]` `[c:00d9:hex]` | 00D6, 00D9 | skip pixels, 16 px icon |
| `[kw:N]word[/kw]`, `[kw:N=word]` | 07DD | keyword registration (N = id) |
| `[slot:head]` | 0579 | the F.O.A.F. file banner, raised from inside a message; its text is the `logic_slot` entry at that command |
| `[\|]` | - | two text runs follow each other: keep it |
| `[c:op:args]` | any other | keep as is |

Strings in command arguments, one entry each (`box`): 0579 `logic_slot` (4 header bytes), 0323 `name_default` (1
header byte: slot 8 surname 風海, slot 9 given name 純也), 03E9 `name_prompt` (8). Text runs outside every message
(e.g. メッセージウィンドウ) are authoring-tool leftovers: no entries, and an English build drops them
(`Script.strays`). A translation must keep every code, in order.

## Unlike the sequel (**verified** by the roundtrip)

- **0579 length:** text, then one or two NULs to an even length; `len` counts them but not the padding to 4.
- **0579 sits inside messages** (232 of 271): a message writes its `[slot:…]` lines itself.
- **Two text runs can follow each other** (e.g. two-space runs each NUL-padded): `[|]`. When the first run of an
  English pair ends on a multiple of 4 the writer adds 4 NULs to keep the boundary; the engine takes them
  (seen: `ep0:18c28` in `torture.py`).
- **0323 holds text**; 051E (the sequel's confirm question) yields no entry here.
