# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `emulator-qa.md` §DeSmuME: `emu.py --selfcheck --frames 1300 --mash-key down` passes on Hayarigami DS; the settings came from Hayarigami 2 DS, whose title ignores Start and ignores all input at the default frame 900.
- `emulator-qa.md` §Debug tool: `scene_states.py` passes a menu scene that landed on the wrong screen (the flag only says the route finished). Look at the proof shots; here six title routes started New Game instead.
- `emulator-qa.md` §Debug tool: a scratch helper named `dis.py` breaks `import capstone` (it shadows stdlib `dis`).
- `platform-nds.md` §Fonts: an NFTR stored plain in place of a Huffman-packed one gave a black screen: this engine drops the first word of a file whose first byte isn't a BIOS compression type. Put four bytes in front.
- `platform-nds.md` §Engine patching: porting hooks between two games of one engine: check whether a struct (here `NNSG2dFont`) is held by value or by pointer. The code assembles and every expected word matches either way; the game hangs on the first text.
- `platform-nds.md` §Engine patching: a routine that returns without writing its output buffer (unknown id) is harmless until the hooks change what the stack holds; then old text shows up. Look for "not found" paths in every getter whose result is drawn.
- `pipeline.md` §Marker: a message can hold nothing but a variable or keyword: the marker must add its id even where there is no text to replace.
- `translation.md` §Review: a finished subagent's `.output` file in the temp folder is emptied; read its last message from the session's `subagents/agent-<id>.jsonl` instead.
- `translation.md` §Review: lessons that kept coming back from the reviewers here: read every line with an inserted keyword with the keyword's English in place, and the line before it (doubled nouns, clashing quantifiers); move a closing highlight code along with the word it closes; はず about something the speaker did is "I'm sure we", not "should have"; when a joke needs a wrong word, the line must hold only the wrong word until the correction comes; an added "she says" must not give a sex the Japanese leaves open.
- `graphics.md` §Edit and re-import: cells that share a word's tiles in Japanese (データ in データ削除 and データベース) have nothing in common in English. Cutting the sprite count of one cell and moving its other sprites frees the tiles without adding any.
- `graphics.md` §Edit and re-import: labels centred in their cells look ragged in a column when the original starts them at the left edge: check the assembled screen, not the cells.
- `pipeline.md` §Checks: compare every string of the built ROM with what the build should have stored, page by page. Here it found 26 pages without text: four full lines followed by a line break opened a new, empty box.
- `emulator-qa.md` §Visual QA: a viewer that reads the script engine's state and shoots each page when it is done, plus a glyph-by-glyph comparison (`tools/debug/textqa.py`), checks a whole script without a model reading images.
- `platform-nds.md`: DS message commands may carry a start x that is 0 nearly everywhere; count the values of every argument before documenting it as constant.
- `emulator-qa.md`: process pools without a worker limit fail with `BrokenProcessPool` or `MemoryError` when other sessions share the machine; cap them.
- `graphics.md` §Edit and re-import: NDS cells share word sprites (オート in two lines of a panel, モード in five labels). A phrase that reads oddly in English often comes from that. Moving, dropping or restacking OAM entries of the cell, and blanking the old pixels under them, frees the wording.
- `graphics.md` §Edit and re-import: measure the ink centre of every credit line against the original from the ROMs, before any code that already moves the sprites; a tool that loads both ROMs through the same fix-up reports nothing.
- `translation.md` §Batches: lint for two speakers on one line where the source breaks between 」 and 「; reviewers of 18,000 lines missed 17.
- `emulator-qa.md` §Stress saves: reserve the widest possible player name in the wrap (8 letters of the widest glyph), not the default name.
- `pipeline.md` §Insert: a message split over added pages keeps one message number, and the game's own log and read flags work by that number: the log showed page 1 twice and never page 2. Open the log (backlog) on a split message in the menu QA; no text check sees it.
- `pipeline.md` §Insert: end an overflowing page after its last sentence, not where the box is full; count pages cut in mid-sentence (694 of 17,000 here), and drop a wait-for-button code that lands at the start of an added page.
- `emulator-qa.md` §Debug tool: a command that works on a layer nobody loaded takes the emulator down in a string viewer; retry the page from a copy whose picture commands are one-frame waits.
- `emulator-qa.md` §Stress saves: open the save list on saves of several scenes. The preview of the saved line is cut by letter count, so in English it stops in the middle of a word.
- `platform-nds.md`: the font's full-width brackets around a variable are half blank (4 px of ink in a 12 px cell), so English gets a gap before and after every keyword. Cut those two glyphs to their ink and count the new width in the wrap.
- `pipeline.md` §Width gate: a short box can have a byte limit beside its pixel limit (a file banner kept 30 letters: 15 kanji, but only two thirds of an English title). Put the longest text that fits the pixels into each box and look.
- `pipeline.md` §Insert: a page added to an overflowing message of a scene that plays by itself must turn by itself too; look for messages whose original has a timed end and no wait-for-button code.
- `translation.md` §Checks: Japanese that centres its lines with leading blanks loses them in translation. Compare the measured middle of every line, with the blank's real width in the original font (12 px here for a one-byte space, not half a cell), and centre the English on the same middle.
- `emulator-qa.md` §Agent playtest: name each tester's own folder for helper scripts in the dispatch; testers sharing one scratchpad overwrote each other's. Tell them to read every page: "reach the end" gets long stretches mashed through.
- `graphics.md` §Survey: list the pictures you looked at, not only those with text. Contact sheets of every background, brightened, took minutes and showed five signs the first survey had missed.
- `pipeline.md` §Marker: a build step that demands exact English text breaks the marker build, whose texts are all replaced. Apply such mends where the script is loaded. And a background chain ending in `echo` exits 0: read each step's own code.
- `emulator-qa.md` §Agent playtest: compare each tester's last step with the end of the chapter's script. Three of five side stories had been handed in without their last third.
- `translation.md` §Review: rewording a playtester's line can give away the plot. Have a second reader check the rewrites against the lines around them.
- `graphics.md` §Survey: show pictures larger than the screen in full size. Thumbnails of scrolling backgrounds hid a readable sign from two surveys.
- `pipeline.md` §Checks (story pass): after a text change run `batches.py chapters`, then `qa_gate.py init`, and only then write the verdicts. The gate keeps the time it first saw a verdict's content, so touching the file does nothing: rewrite it.
- `emulator-qa.md` (`emu.py`, not fixed there yet): `run()` starts the emulator without `stdin=`, so under a harness with an invalid stdin Windows raises WinError 6 before the emulator starts. The `Popen` needs `stdin=subprocess.DEVNULL`; here `tools/smoke.py` and `release.py` pass an empty stdin to `emu.py` instead.
- `pipeline.md` §Release: `release.py` refuses to overwrite a version's files, so a phase 9 `check` that a harness re-runs needs `--force`.
