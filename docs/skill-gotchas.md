# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `emulator-qa.md` §DeSmuME: `emu.py --selfcheck --frames 1300 --mash-key down` passes on Hayarigami DS; the settings came from Hayarigami 2 DS, whose title ignores Start and ignores all input at the default frame 900.
- `emulator-qa.md` §Debug tool: `scene_states.py` passes a menu scene that landed on the wrong screen (the flag only says the route finished). Look at the proof shots; here six title routes started New Game instead.
- `emulator-qa.md` §Debug tool: a scratch helper named `dis.py` breaks `import capstone` (it shadows stdlib `dis`).
