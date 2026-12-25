# Bugs

Ticked = fixed (what changed) or ruled (why it stays). Reports: `work/playtest/p*/report.md`, all on `build/rc.nds` (commit 7552364).

## Agent playtest of 2026-12-26

### Engine and layout
- [x] Wide gaps around green keywords, "Inspector  (Ranko Indou) ." (every tester): both brackets cut to their ink in `tools/latin.py`.
- [x] F.O.A.F. File banner cuts names it has room for (p1, p7): the engine kept 30 letters; `asm/banner.s` keeps all, 167 px. Names wider than that still end in "..." at a word (glossary), e.g. "Lakes of Wine...".
- [x] Ranko's closing history waits for A on added pages (p7): added pages of messages without a button turn alone after 180 frames (`textfmt.ALONE`); seen with `warp.lua HANDS_OFF`. Also Episodes 1, 2 and 3 (`tools/debug/autopages.py`).
- [x] A placed keyword touches its frame, "bullying" (p2): `frame_bytes` in `asm/vwf.s` gives it 3 px more.
- [x] Last word of a choice alone on a second line (p1): `wrap_choices` takes a word along.
- [x] Page-turn icon alone on an empty line (p3): 187 trailing `[n]` before `[p]` dropped in all chapters.
- [x] Text over the mother and son (p3, ep2:8d0d0): broken to stay left of the picture.
- [x] Closing narration of Episode 2 not centred (p3, ep2:9a310): `insert.drawn` took a Japanese blank for 6 px, it is 12. 23 more pages gain by it, most of them the diary of Episode 1.
- [x] Lost line breaks after a dash (p3): ep2:8fee0 and 12 more. ep2:8fe18 stays on one line ("red--" alone is a stub).
- [x] The same before a dash that opens a sentence and around lone dots (p4): ep3:2c7b4, 2e41c, 2dd34; also ep2:92808, 92864, afe10.

### Wording
- [x] Opening "mail" -> "e-mail"; "talking to to be"; "no less than 74,900 or so"; "navigation"; "Phantom" sentence (p1).
- [x] Commas and full stops inside closing single quotes, everywhere (p1, p3).
- [x] No space before a dash (p1, p2). ep3:145cc, 154fc, 15764 keep it: an engraved plate.
- [x] Choices with and without a capital (p1, s2): every choice starts with one, 54 messages (D27).
- [x] ep0:3da64 (p1, p2); ep1:8208c "But..." (p2).
- [x] "Class", not "Rank", in the Sound Archive and the Bad End notes (p1, p7).
- [x] "A Friend of a Friend" as a title card in the prologue too (p1).
- [x] ep2: cdfc, a9dc, b7a8, 190a0, 711f4, 7cc30, 8e83c, 701d0, 90f18, "asked back", keyword "thorough investigation" (p3); 97a5c, 989e0, 998c4 "clinic"; 921c8; logic:7408, 982e (p3).
- [x] ep3:d744 doubled "had" (p4).
- [x] The last chapter is "Finale" everywhere, not "Final Episode" in half the places (p4): save list, scenario select, Sound Archive.
- [x] Notches in the line under the rating's big S (p4): glow cut at row 29 (`tools/gfx_banners.py`).
- [x] kirisaki:a780, cadc (p5). "Miku...-chan...?" stays: a name breaking off is written so in the whole script ("...-kun").
- [x] yuka:47b8, 9bec, e6b4, 682c, b91c, 11cc0, 19d5c (p6).
- [x] ranko:634c "Like unto Shishio", 6a60, 8650, 8e18 (p7).
- [x] Second reading of Episode 2, from the attack on Satoko Anzai to the restaurant (s2_ep2_32701): 20 lines, three of them sentences cut by a page end.
- [x] Second reading of Episode 1 from Tuesday morning to the last board (s2_ep1_21101): 22 lines; the diary's 5/22 is one page again (a page holds 212 letters); "A blood ritual?" centred (blanks between Japanese letters are 12 px too).

### Ruled, no change
- "Private Hanamine High School" in nine lines (s2): exactly those where the Japanese says 私立.
- `<Choices>` in ep1:8f0c4 (s2): a marker of the original in a part that is never drawn.
- White letters across Yamano's pale face, ep1:672e8 on (s2): the scene's own commands leave the dark band out; the letters are outlined.
- "Deduction 2" stands only on the first page of a split message (p1): the engine's log shows pages one by one, the heading belongs to the message.
- The Deduction Logic tutorial says twice how to change modes (p1): so does the Japanese.
- yuka:16e58 choices start with a capital (p6): every choice does (D27).
- ep2:90f18 the last answer jumps back to the left (p3): the original's position.
- Wide lettering of "All Co., Ltd.", "team Poligon" in the staff roll (p7): Latin in the original pictures (`docs/re/graphics.md`).
- Rating and arrows of the scenario select are blank for a moment after the menu (p7); black bars at the Fox Mound (p2); white text on the diary pictures (p2): the original's.
- `work/states/play/ep0_17001.dsv` hangs on loading (p2): an edited save; it hangs the original ROM too.
