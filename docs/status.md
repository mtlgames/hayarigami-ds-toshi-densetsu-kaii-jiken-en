# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0 setup passed 2026-12-26). Last build: none yet.
- **Done:** phase 0: hooks, check, DeSmuME QA fork, boot route (cold boot -> title -> New Game, first prologue screen).
- **Next:** phase 1. Start from the sequel's notes (`../hayarigami-2-ds-toshidensetsu-kaii-jiken-en/docs/re/`) and
  test each claim on this ROM: file layout, LZ10 blobs, script format and control codes, fonts, graphics readers.
  Its tools (`unpack.py`, `scriptdat.py`, `ndsgfx.py`, `nftr.py`, `lz10.py`, `recon_check.py`) are the ones to try
  first. Whether the two games share the engine is an assumption so far, not tested.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window
  (`tools/desmume/desmume-qa/DeSmuME.exe`) was not tested, since nobody is at the machine in an unattended run. Input
  through the headless runner works.
