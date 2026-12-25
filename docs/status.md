# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, running since 2026-12-26. Last build: 2026-12-26, English menus, keywords and database titles,
  smoke ok.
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
  Phase 6 so far: glossary, `docs/synopsis.md`, `docs/style-reference.md`, the three briefs; `tools/batches.py` with
  `tlform.py` (translator's form of the codes), `stage.py` (who is on screen), `review_fixes.py`, `from_sequel.py`;
  placed and centred lines are centred again by the build (`insert.place`); menus, keywords and database titles.
- **Next:** script batches. `batches.py split`, then waves of `translate-retro-game:translator` agents ("Read
  docs/translator-brief.md and follow it for batches ..."), `check`, `merge`, `pairs ... --out work/review/rNN.txt`,
  a reviewer on each pairs file, `review_fixes.py` -> `work/tl/fix_rNN.tsv` -> `batches.py fix`; Minors go to
  `docs/polish.md`, new terms to the glossary between waves. Never `merge --overwrite` a reviewed batch. Beside them the
  graphics redraws of `docs/re/graphics.md` (`tools/gfx.py`, to be adapted from the sequel), then the story pass.
- **Carry into later phases:** the string viewer draws in whatever box the chapter left up. Ten messages name the
  missing keyword 245 (`[var:f500]`) and show empty brackets in the original too: word the English around it.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the machine in an unattended run. Input
  through the headless runner works.
