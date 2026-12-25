# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `emulator-qa.md` §DeSmuME: `emu.py --selfcheck --frames 1300 --mash-key down` passes on Hayarigami DS; the settings came from Hayarigami 2 DS, whose title ignores Start and ignores all input at the default frame 900.
- `emulator-qa.md` §Debug tool: `scene_states.py` passes a menu scene that landed on the wrong screen (the flag only says the route finished). Look at the proof shots; here six title routes started New Game instead.
- `emulator-qa.md` §Debug tool: a scratch helper named `dis.py` breaks `import capstone` (it shadows stdlib `dis`).
- `platform-nds.md` §Fonts: an NFTR stored plain in place of a Huffman-packed one gave a black screen: this engine drops the first word of a file whose first byte isn't a BIOS compression type. Put four bytes in front.
- `platform-nds.md` §Engine patching: porting hooks between two games of one engine: check whether a struct (here `NNSG2dFont`) is held by value or by pointer. The code assembles and every expected word matches either way; the game hangs on the first text.
- `platform-nds.md` §Engine patching: a routine that returns without writing its output buffer (unknown id) is harmless until the hooks change what the stack holds; then old text shows up. Look for "not found" paths in every getter whose result is drawn.
- `pipeline.md` §Marker: a message can hold nothing but a variable or keyword: the marker must add its id even where there is no text to replace.
