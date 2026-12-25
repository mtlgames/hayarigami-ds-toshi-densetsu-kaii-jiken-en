# Text outside the scenario, fonts, code and ROM layout

## Text files (**verified**: `tools/textfmt.py` rebuilds each byte for byte, `tests/test_extract.py`)

| Source | Encoding | Holds |
|---|---|---|
| `dat/logic.dat` (77,688 B unpacked) | XOR 0xFF SJIS | logic diagrams: profiles (2-5 lines) and topic options (671 strings) |
| `dat/OccultFile.dat` (246,864 B) | XOR 0xFF SJIS | urban-legend database (200 entries: title + body) |
| `dat/Selecter.dat` (716 B) | XOR 0xFF SJIS | chapter titles on the scenario select (18) |
| `dat/keyword.dat` (10,066 B) | **plain** SJIS | keywords (227 strings) and name readings (not extracted) |
| `arm9.bin` | **plain** SJIS, NUL-terminated | system prompts, menus, sound-room titles (115 strings, below); rewritten in place |
| `dat/logic_dispos.pak`, `dat/*.tre`, `dat/story.did` | - | layout/flow data: no kana, plain or XORed (scan) |
| `arm7.bin`, `sound/sound_data.sdat` | - | no text (guess: not scanned in depth) |

Layouts: the class docstrings in `tools/textfmt.py`. The `box` column of `script/*.tsv` is guessed from the text;
which box draws each string is phase 5's. `dat/Selecter.dat`: whether any code draws these titles is unchecked (in
the sequel none does, and the scenario select here has chapter plates as graphics).

## arm9 text ranges (offsets in the BLZ-decompressed arm9, 446,168 B; verified by decode, use guessed)

- **Pointer-reached strings:** 0x65B14-0x6C6A0 (32-bit pointers to 0x02000000 + offset), extracted. Each must fit
  its slot (its length rounded up to 4) until phase 5 adds relocation; whether any is copied by a fixed-length
  loop, as some are in the sequel, is unchecked.
- **Name-entry grid:** single-character strings in 0x66B88-0x6AC40: keyboard data, not text, not extracted (English
  name entry is engine work).
- **Sound-room titles:** 18 records of 40 bytes from 0x60738, title at +8 (32 bytes), no pointers. The sequel has a
  second table (BGM); none seen here with kana.

## Compression

- **Verified:** NitroFS `.dat/.tre/.did/.pak` and most `g2d` files are LZ10. `tools/lz10.py` reproduces all 957
  LZ10 blobs byte for byte.
- **Verified** (all 1,080 `.tx2` decompress and render): `g2d` also uses BIOS Huffman (0x24/0x28, 19 images, the 16
  `.NSCR`, `font_00`) and RLE (0x30, 131 images).
- **Verified:** `arm9.bin` is BLZ (`ndspy.codeCompression`), 286,812 -> 446,168 B; ndspy's recompression has the
  same size and differs in one byte, and unpacks the same. No overlays. Module-params footer (`2106C0DE`) points at
  arm9 offset 0xBA0; a changed arm9 needs `compressed_static_end` (0xBB4) updated (guess, from the sequel).

## Fonts (`g2d/font_*.NFTR`; **verified** by parsing with `tools/nftr.py`, which screen uses which is a guess)

| Font | Cell | Glyphs | ASCII present | Guess at use |
|---|---|---|---|---|
| font_00 (Huffman) | 12x12, 3bpp | 3,559 | space, some punctuation, digits, a-z, **no A-Z** | dialogue |
| font_01 (LZ10) | 12x12, 1bpp | 7,111 | full 0x20-0x7E | menus |
| font_ruby (LZ10) | 6x6, 1bpp | 174 | space `* -` | ruby |

Fullwidth Latin exists in font_00 and font_01. Whether the renderer honours advance widths is phase 5's question.

## ROM layout and free space

- **Verified:** image 67,108,864 B (header capacity 64 MB), used size 0x33BA520: **12,868,320 B free**, 0xFF
  padding. No size pressure.
- **Verified:** `ndsrom.py` (the skill's) identity check passes on this dump.
- Growing the **unpacked** arm9 is unsolved in the sequel too; text that outgrows its arm9 slot needs another home
  (phase 5).

## Earlier work

No earlier patch or tool in the repo; one web search (2026-12-26) found no English patch. Names: share the sequel's
glossary for recurring people and terms, else Hepburn (D2).
