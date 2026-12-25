# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started (phase 5 engine spike and marker build passed 2026-12-26,
  `tools/boxes_check.py`). Last build: 2026-12-26, English engine with the two default names, smoke ok.
- **Done:** phase 0: hooks, check, DeSmuME QA fork, boot route (cold boot -> title -> New Game, first prologue screen).
  Phase 1: `docs/re/` (script, other text, arm9 ranges, compression, fonts, free space, graphics survey).
  Phase 2: `docs/re/debug.md`, `tools/debug/` (warp to any chapter, menu, logic board or the staff roll; unlock-all;
  save editor; string viewer). `regen.py` takes about 5 minutes with 8 emulators.
  Phase 3: `tools/build.py` (`Image`: unpacked NitroFS files and arm9, edit then `pack()`; saved through
  `tools/ndsrom.py`). `--recompress` rebuilds every LZ10 blob byte for byte; arm9 then differs in one byte.
  Phase 4: `tools/extract.py` -> `script/*.tsv` (18,133 strings; id, box, jp, en, max); parsers and writers in
  `tools/textfmt.py`; codes in `docs/re/script.md`.
  Phase 5: VWF, relocated system strings, English name entry (`asm/vwf.s`, `tools/hooks.py`), wrapping and limits
  (`tools/insert.py`), marker and torture builds, 29 measured boxes (`docs/boxes.tsv`). Notes:
  `docs/re/text-engine.md`.
- **Next:** phase 6. `tools/batches.py` (skill asset) needs its ADAPTER fitted to the codes; briefs, style guide and
  the glossary from the sequel's (`../hayarigami-2-…/glossary.md`: same people and terms); then the script batches,
  with the graphics redraws from `docs/re/graphics.md` beside them. For the brief: wrapping and pages are automatic
  (translators don't count pixels in `msg`, `occult_body`, `logic_profile`); every other box has the width in
  `docs/boxes.tsv` and `build.py` refuses what is too wide; `[rb:…]` is dropped in English; both copies of a
  conditional choice get the same text; a line centred with `[c:00d6:…]` must be broken by the translator; track names
  are 11 letters at most (52 px).
- **Carry into later phases:** the string viewer draws in whatever box the chapter left up. Ten messages name the
  missing keyword 245 (`[var:f500]`) and show empty brackets in the original too: word the English around it.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the machine in an unattended run. Input
  through the headless runner works.
