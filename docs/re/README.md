# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| script.md | scenario bytecode, text encoding, label table, codes | bytes verified by roundtrip; code meanings guessed |
| text-sources.md | other text files, arm9 ranges, compression, fonts, free space, earlier work | layouts verified by roundtrip; usage guessed |
| text-engine.md | VWF and wrap patches, extra arm9 block, name entry, logic diagram, what is not text | seen on marker, measuring and torture builds |
| graphics.md | every image with Japanese lettering | static sweep of all 1,080 g2d images |
| debug.md | warp, string viewer, save layout | verified by `tools/debug/regen.py` |
