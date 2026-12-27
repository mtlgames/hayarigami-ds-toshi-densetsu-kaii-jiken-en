# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, done: every phase passes (`docs/status.json`). v1.1 (2026-12-27) puts the title in the DS menu in
  English; `release/Hayarigami_DS_EN_v1.1.xdelta` (SHA-1 `ce2101b09e8a59721884560579107e1139dbf124`) patches to build
  `d04eff0bae851cf9ae63a2f529e431bbfb612808`. That ROM differs from v1.0's (`60912bd4faf2f41e228fdedb164bccbe7f2044ff`)
  only in the banner's six titles and their checksum (byte compare).
- **Skipped for v1.1, by the owner's ruling (D29):** the gate `textqa.py --check`, and only that one. The cleanup after v1.0 had
  deleted its record, and showing all 17,123 pages again would have taken many more hours on a busy machine. 9,569 pages
  were shown and match (3 only on a second look; `ep0:f330` fails when it is the first page of a run, on v1.0 too).
  `tools/release.py` still has the gate, so before the next release run
  `textqa.py --new` for the rest: what was saved is in `work/qa/text/seen.txt` (Yuka's 2,201 matched pages were not saved).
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
