# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phase 1 recon passed 2026-12-26, `tools/recon_check.py`). Last build: none yet.
- **Done:** phase 0: hooks, check, DeSmuME QA fork, boot route (cold boot -> title -> New Game, first prologue screen).
  Phase 1: `docs/re/` (script, other text, arm9 ranges, compression, fonts, free space, graphics survey).
- **Next:** phase 2. Adapt the sequel's `docs/re/debug.md` and `tools/debug/` (warp, string viewer, save layout):
  the engine family matches, but every address there is for the other ROM. For phase 4, adapt its `tools/textfmt.py`
  and keep the two script rules in `docs/re/script.md` "Unlike the sequel".
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the machine in an unattended run. Input
  through the headless runner works.
