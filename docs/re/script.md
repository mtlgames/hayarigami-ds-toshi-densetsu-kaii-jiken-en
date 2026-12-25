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

Opcodes and `[...]` codes as in the sequel's table (00CC line/page, 00C9 wait, 00D0/00D1 ruby, 00D5 name, 07DD
keyword, 0074/0075 choice, 0579 logic slot, 03E9 name prompt, 0003/0004 message start/end). **Guess** here until the
phase-4 roundtrip and the phase-5 marker build: the sequel's parser reads 16,375 messages and 269 logic slots from
this ROM with no unmapped byte pair. Opcode 051E (the sequel's confirm question) does not yield any entry here.

## Unlike the sequel (verified: the sequel's `Script.build({})` does not give the original bytes)

Run over all 10 files on 2026-12-26 it mismatched 207 entries of 16,646, from at least two rules phase 4 must keep:

- **0579 keeps an unpadded length** (`len % 4 == 2` in 165 of 269): don't pad `len`; the bytes after it are still
  NUL-padded to 4.
- **Two text runs can follow each other** (45 places, e.g. two-space runs each NUL-padded): the codec must keep the
  run boundary (a code), not merge them.
