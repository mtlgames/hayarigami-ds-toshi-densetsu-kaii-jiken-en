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
by roundtrip (`tests/test_extract.py`: every entry's own string re-encodes to its bytes); what each code does on
screen is a **guess** from the sequel until the phase-5 marker build.

| Code | Bytes | Meaning |
|---|---|---|
| `[n] [w] [p] [e]` | 00CC + 2 args | new line, wait, new page, end |
| `[wait:N]` `[pause:hex]` | 00C9, 00CA | timed waits |
| `[rb:kana]…[/rb]` | 00D0, 00D1 | ruby |
| `[name:N]` `[var:hex]` | 00D5, 07D1 | inserted name or variable |
| `[choice:hex]…[/choice]` | 0074, 0075 | choice |
| `[kw:N]word[/kw]`, `[kw:N=word]` | 07DD | keyword registration (N = id) |
| `[slot:head]` | 0579 | a logic-board line inside a message; its text is the `logic_slot` entry at that command |
| `[\|]` | - | two text runs follow each other: keep it |
| `[c:op:args]` | any other | keep as is |

Strings in command arguments, one entry each (`box`): 0579 `logic_slot` (4 header bytes), 0323 `name_default` (1
header byte: the default names 風海 and 純也; which index does what is unknown), 03E9 `name_prompt` (8). A `stray` entry
is a text run outside every message (4 in the game, e.g. メッセージウィンドウ): authoring-tool leftovers, probably
never drawn (**guess**). A translation must keep every code, in order.

## Unlike the sequel (**verified** by the roundtrip)

- **0579 length:** text, then one or two NULs to an even length; `len` counts them but not the padding to 4.
- **0579 sits inside messages** (232 of 271): a message writes its `[slot:…]` lines itself.
- **Two text runs can follow each other** (e.g. two-space runs each NUL-padded): `[|]`. When the first run of an
  English pair ends on a multiple of 4 the writer adds 4 NULs to keep the boundary (**guess** that the engine takes
  them: check in phase 5).
- **0323 holds text**; 051E (the sequel's confirm question) yields no entry here.
