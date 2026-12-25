# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started (phase 3 passed 2026-12-26, `tests/test_identity.py` + `tests/test_recompress.py`).
  Last build: 2026-12-26, identical to the dump, smoke ok.
- **Done:** phase 0: hooks, check, DeSmuME QA fork, boot route (cold boot -> title -> New Game, first prologue screen).
  Phase 1: `docs/re/` (script, other text, arm9 ranges, compression, fonts, free space, graphics survey).
  Phase 2: `docs/re/debug.md`, `tools/debug/` (warp to any chapter, menu, logic board or the staff roll; unlock-all;
  save editor; string viewer). `regen.py` takes about 5 minutes with 8 emulators.
  Phase 3: `tools/build.py` (`Image`: unpacked NitroFS files and arm9, edit then `pack()`; saved through
  `tools/ndsrom.py`). `--recompress` rebuilds every LZ10 blob byte for byte; arm9 then differs in one byte.
- **Next:** phase 4, extract: adapt the sequel's `tools/textfmt.py` and `tools/extract.py`, keep the two script rules
  in `docs/re/script.md` "Unlike the sequel", write `script/*.tsv`, and add the roundtrip and coverage tests; then
  point phase 4's check at them.
- **Carry into later phases:** a warped logic board shows only what its label revealed (node flags unmapped), so
  logic-diagram node text needs them or the string's own screen; the viewer draws in whatever box the chapter left up.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the machine in an unattended run. Input
  through the headless runner works.
