# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, done: every phase passes (`docs/status.json`). Verified v1.0 zip at
  `release/Hayarigami_DS_EN_v1.0.zip` (gitignored; its `.xdelta` has SHA-1 `dcd41bd141d631e4fc4dc161eb0158b1a7fec27c`), patching to build
  `60912bd4faf2f41e228fdedb164bccbe7f2044ff`, the one visual QA saw. Published 2026-12-27 as release `v1.0`, repo
  public. Then `tools/clean.py` ran: `build/`, most of `work/` and `tools/xdelta3/` are gone (fetch it again with the
  skill's `fetch_emu.py xdelta3`); DeSmuME, savestates, QA records and the playtest reports (`work/qa/review/playtest/`) are kept.
- **Done:** all 18,133 strings translated, batch- and story-reviewed; 437 pictures redrawn; the build, `rom_check.py`,
  `check.py` and `boxes_check.py` are green. First visual QA of every picture is done and its faults are fixed.
- **How phase 8 works here:**
  - `tools/debug/textqa.py` shows every page of the script (17,147) in the emulator and compares it glyph by glyph; what
    matched is remembered in `work/qa/text/seen.txt`, `--new` shows only the rest, `--check` is the gate. An hour alone.
  - `tools/debug/tour.py` makes the sheets (`work/qa/tour/`): menus and boards EN|JP, 26 chapter openings, staff roll, every
    redrawn picture EN|JP. 20 minutes. Then `qa_gate.py init work/qa/manifest.tsv work/qa/tour`, `todo --out-dir`, one
    `translate-retro-game:visual-qa` agent per chunk (`docs/visual-qa-brief.md`).
- **Playtests:** agents played every chapter on a release candidate (reports in `work/qa/review/playtest/`); every line of their
  reports is fixed or ruled in `docs/bugs.md`. Not played, only shown page by page and read in the
  script: some side branches, the largest being the one in Yuka's story where Mr. Kosugi is confronted.
- **Next:** watch the GitHub issues for player reports. A text or picture change means a new build, and then
  `boxes_check.py`, `textqa.py --new` and `--check`, the whole tour and its visual QA again (sheets belong to one build),
  `regen.py`, and `tools/release.py` with a new `--version`.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the keyboard; the patch has not been tried on
  a real DS.
