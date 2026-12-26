# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, not started. Phases 0-8 pass (`docs/status.json`).
- **Done:** all 18,133 strings translated, batch- and story-reviewed; 437 pictures redrawn; the build, `rom_check.py`,
  `check.py` and `boxes_check.py` are green. First visual QA of every picture is done and its faults are fixed.
- **How phase 8 works here:**
  - `tools/debug/textqa.py` shows every page of the script (17,147) in the emulator and compares it glyph by glyph; what
    matched is remembered in `work/qa/text/seen.txt`, `--new` shows only the rest, `--check` is the gate. An hour alone.
  - `tools/debug/tour.py` makes the sheets (`work/qa/tour/`): menus and boards EN|JP, 26 chapter openings, staff roll, every
    redrawn picture EN|JP. 20 minutes. Then `qa_gate.py init work/qa/manifest.tsv work/qa/tour`, `todo --out-dir`, one
    `translate-retro-game:visual-qa` agent per chunk (`docs/visual-qa-brief.md`).
- **Playtests:** agents played every chapter on a release candidate (sessions in `work/playtest/`); every line of their
  reports is fixed or ruled in `docs/bugs.md`. Not played, only shown page by page and read in the
  script: some side branches, the largest being the one in Yuka's story where Mr. Kosugi is confronted.
- **Next:** `regen.py` if it has not run on the final build (no record of it here), then `tools/release.py --version 1.0`.
  The run ends at the verified zip (D9), nothing is published. A text or picture change means a new build, and then
  `boxes_check.py`, `textqa.py --new` and `--check`, the whole tour and its visual QA again (sheets belong to one build).
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the keyboard; the patch has not been tried on
  a real DS.
