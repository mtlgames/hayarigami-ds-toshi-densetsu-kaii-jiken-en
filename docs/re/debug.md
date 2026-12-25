# Debug tool: warp, string viewer, save editor

All addresses are for the decompressed arm9 of the dump in `rom.sha1`. `tools/debug/listing.py` writes the ARM
listing (`work/re/arm9.s`). `tools/debug/regen.py` is the phase-2 check: every scene, edited saves, the viewer.

## Script interpreter (verified: the warp and viewer work through it)

| What | Address |
|---|---|
| pointer to the loaded script file | 0x020A27F8 |
| script contexts, 0x3C bytes each | 0x020A27FC |
| context: label id / label offset / pc from the label | +0x08 / +0x0C / +0x10 |
| load script file `r0` (0 opening, 1-4 episode0-3, 5 kirisaki, 6 hitomi, 7 yuka, 8 ranko, 9 sukima) | 0x02015EB0 |
| start the main script at label `r0` | 0x0202FE04 |
| file-name pointer table | 0x02060104 |
| New Game handler (loads file 0, starts the prologue label) | 0x020353E4 |

The command being run is at `[0x020A27F8] + ctx[0xC] + ctx[0x10]`.

## Warp (`tools/debug/warp.lua`)

Rewrites New Game code in RAM at frame 100: `0x02035448` becomes `mov r0, #file`; `0x02035458` becomes
`ldr r0, [pc, #4]; b 0x02035468; nop; .word <label>`, so New Game starts the wanted chapter. When the script
arrives it puts those instructions back and writes the file (+1) into bits 11..14 of the state word at 0x020C1A5C (state 0x020C15B4 + 0x4A8), which
saves carry. No exec hooks: DeSmuME's exec hooks don't fire under the headless fork's JIT.

Scenes (`tools/debug/scenes.tsv`, from `scenes.py`): every chapter (label thousands), endings (labels x990+), a
logic diagram per file that has one, the prologue and sukima labels, every menu, and the staff roll. The staff roll
is script-engine mode 0x27 (byte 0 of script context 0, byte 1 = 0; handler 0x02016A20, images `g2d/end*.tx2`): the
`staffroll` scene writes it from inside `ep0_10001`. **Not mapped:** the logic diagram's node flags (a warped board
shows only what the label itself revealed; `NODES=<frame>` makes every flag read as set from then on and shows the
whole board, see `BOARD` in `tools/debug/measure.py`), and which unlock bit is which.

Unlocks (verified): the live system data is at RAM 0x020C1A54 (save offset 0; 0x0212B1A8 is only the read buffer).
Setting its bytes +0x10..+0x894 to 0xFF opens Scenario Select, every database entry and 13/25 sound-room tracks;
menu scenes with `unlock = true` do it at frame 1200. `save.py --unlock` does the same to a save.

Logic diagrams: each chapter loads its own (`07DC` clear, `07D8 n`), so on arrival the warp writes the last such pair
before the target label into the 12 bytes in front of it and runs from there. Without it the boards are black.

## String viewer (`tools/debug/view.py`)

A string id is `<file>:<hex offset of the message's 0003 command>`; page 2 of a message the build split is `id#2`.
Inside the file's first chapter, the viewer writes a page break (`00CC 0103`, `0004`), normal text speed (`00CF`) and
colour (`00D8`) in front of the message in RAM and points context 0 there. The box is whatever the chapter left up.
It reads the context's first word to know what the page does (2 timed wait, 4 typing, 8 choice, 0x100 waiting for A),
presses A at every wait inside the page, stops at the message's end (at the `0072` of a choice, or at the fade that
would hide a title card) and shoots. `LATE` in log.txt: not done after 1500 frames.

`tools/debug/textqa.py` shows every page of the English script this way and compares each shot with the text, glyph by
glyph, at the place the codes give it (17,171 pages, about 50 minutes with 6 emulators). `--again` repeats the pages
that did not match. It reads the ROM for every run: point `--rom` at a copy if you build meanwhile.

## Save layout (8 KB backup; verified: an edited save loads through Continue)

| Offset | Holds |
|---|---|
| 0x0000 | system block, 0x93C bytes; starts `FOAF1 SYSTEMDATA` |
| 0x093C | u32 CRC of the system block |
| 0x0940 + n * 0x6D8 | slot n (0-2): 0x6D4 bytes of game state (RAM 0x020C15B4), then its u32 CRC |

CRC is CRC-16/GENIBUS (poly 0x1021, init 0xFFFF, final XOR 0xFFFF).

| State offset | Holds | State |
|---|---|---|
| +0x4A0 | u32 current label id | verified |
| +0x4A8 | bits 11..14 = script file + 1 | verified |
| +0x4AC | u16 0x00C9 (slot in use) | verified |

`tools/debug/save.py BASE OUT --scene ep2_30001` moves a game-written save to another chapter. BASE is the save the
`menu_saved` scene writes (`work/states/_run/menu_saved/hayarigami.dsv`).
