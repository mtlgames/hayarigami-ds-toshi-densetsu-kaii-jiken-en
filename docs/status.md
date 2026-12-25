# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started (phase 2 passed 2026-12-26, `tools/debug/regen.py`). Last build: none yet.
- **Done:** phase 0: hooks, check, DeSmuME QA fork, boot route (cold boot -> title -> New Game, first prologue screen).
  Phase 1: `docs/re/` (script, other text, arm9 ranges, compression, fonts, free space, graphics survey).
  Phase 2: `docs/re/debug.md`, `tools/debug/` (warp to any chapter, menu, logic board or the staff roll; unlock-all;
  save editor; string viewer). `regen.py` takes about 5 minutes with 8 emulators.
- **Next:** phase 3, identity build: `tools/build.py` that unpacks and repacks to a byte-identical ROM, saved through
  the skill's `ndsrom.py` and `tools/lz10.py`, with a test; then point its check at that test. For phase 4, adapt the
  sequel's `tools/textfmt.py` and keep the two script rules in `docs/re/script.md` "Unlike the sequel".
- **Carry into later phases:** a warped logic board shows only what its label revealed (node flags unmapped), so
  logic-diagram node text needs them or the string's own screen; the viewer draws in whatever box the chapter left up.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the machine in an unattended run. Input
  through the headless runner works.
