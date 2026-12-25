# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started (phase 4 extract passed 2026-12-26,
  `tests/test_extract.py`). Last build: 2026-12-26, identical to the dump (no edits yet), smoke ok.
- **Done:** phase 0: hooks, check, DeSmuME QA fork, boot route (cold boot -> title -> New Game, first prologue screen).
  Phase 1: `docs/re/` (script, other text, arm9 ranges, compression, fonts, free space, graphics survey).
  Phase 2: `docs/re/debug.md`, `tools/debug/` (warp to any chapter, menu, logic board or the staff roll; unlock-all;
  save editor; string viewer). `regen.py` takes about 5 minutes with 8 emulators.
  Phase 3: `tools/build.py` (`Image`: unpacked NitroFS files and arm9, edit then `pack()`; saved through
  `tools/ndsrom.py`). `--recompress` rebuilds every LZ10 blob byte for byte; arm9 then differs in one byte.
  Phase 4: `tools/extract.py` -> `script/*.tsv` (18,123 strings, 764k characters; id, box,
  jp, en, max); parsers and writers in `tools/textfmt.py`; codes in `docs/re/script.md`.
- **Next:** phase 5. Build step that applies `script/` through `textfmt` (`Source.build({id: text})` into
  `build.Image.files` / `arm9`, `ROM.moved.json` from `Script.moved` for `view.py`); marker build; font and VWF
  decision (`font_00` has no A-Z); whether a message takes extra pages (`[np]` is ready in the writer); a width
  measurement and shot per box group (`box` column, names guessed) in `docs/boxes.tsv`; arm9 relocation for strings
  that outgrow their slot, and check for fixed-length copies; English name entry and the 0323 default names; byte
  limits of fixed fields (chapter titles 31/15, sound-room titles 31, logic topics 45, encyclopedia titles 69); the
  4-NUL run boundary (`docs/re/script.md`). The sequel's phase-5 tools (`marker.py`, `insert.py`, `boxes_check.py`,
  `asm/`, `fonts/`) are the start.
- **Carry into later phases:** a warped logic board shows only what its label revealed (node flags unmapped), so
  logic-diagram node text needs them or the string's own screen; the viewer draws in whatever box the chapter left up.
  `tools/batches.py` (skill asset) needs its ADAPTER fitted to the codes; `[rb:…]` is dropped in English.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the machine in an unattended run. Input
  through the headless runner works.
