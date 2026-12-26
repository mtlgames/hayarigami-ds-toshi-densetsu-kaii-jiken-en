# Bugs

Ticked = fixed (what changed) or ruled (why it stays). Reports: `work/qa/review/playtest/p*/report.md`, all on `build/rc.nds` (commit 7552364).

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
- [x] kirisaki:a780, cadc, 19460 ("disappearance" against "missing, or stolen"), 114b4, logic:f0d6 (p5); hitomi:3650, 6cc4, c8ac, 1252c, 12708, 18c24, 1a72c, 1cf2c, 21b2c, 2351c, 1bcf8, 24628 ("Dr. Takada" in the choices), 236d8 and 23884 ("sickroom") (p5). "Miku...-chan...?" stays: a name breaking off is written so in the whole script ("...-kun").
- [x] yuka:47b8, 9bec, e6b4, 682c, b91c, 11cc0, 19d5c (p6).
- [x] ranko:634c "Like unto Shishio", 6a60, 8650, 8e18 (p7).
- [x] Second reading of Episode 2, from the attack on Satoko Anzai to the restaurant (s2_ep2_32701): 20 lines, three of them sentences cut by a page end.
- [x] Second reading of Episode 1 from Tuesday morning to the last board (s2_ep1_21101): 22 lines; the diary's 5/22 is one page again (a page holds 212 letters); "A blood ritual?" centred (blanks between Japanese letters are 12 px too).
- [x] Second reading of Episode 1's first half (s2_ep1_20001) and of Episode 2 from the park to the attack (s2_ep2_31301): 74 lines, among them the narrator's "my brother" (five "Nii-san").
- [x] ep2:2758c: the page the build added lay under the "Added:" banner; shortened to one page (the only such page in the script).
- [x] ep2:41484: Kogure's line was wiped at once, the wait of its two twins is missing in the original too; mended by the build (`insert.MENDED`).
- [x] Blanks and breaks before a page end (46), narration on the line of the quotation before it (Episode 2), breaks between "Dr." and the name.
- [x] Signs still in Japanese (both): gate of Sumino University, shelf tag "History", Ward 2 in the dark (`tools/gfx_signs.py`).

- [x] Second halves of the side stories (p5, p6), so far: bg1711 board "Children's Woods" redrawn; kirisaki:21b98, 22698; yuka:174e8, 17d4c, 21274, 2d9f4 and ep2:83680 (space after dots); ten Yuka lines with long rows of dots.
- [x] kirisaki:2757c; hitomi:27624, 2779c, 27ba4, 29fb0, 2d910, 32e90, 3633c, 36394, 37fe4, 3803c (one speech, one pair of quotes), 367b0, 36838, 36a38, 38f0c, 3a264, 3a400; yuka:1fbc4, 1e400; logic:10f6e; arm9:6b3c8, 6b3d8 (p5, p6).
- [x] kirisaki:294d8, 2c294, 2ce18 (two speakers on one line), 3233c; logic:f2ee, f8a6 ("contact list"); yuka:3309c, 3ae9c, 3f448, 3fa58, 44fd8, 3e4c0, 49358, 4fc1c, 58398, 55b50, 59a5c, 5d6e8, 60bdc, 60c38; logic:124a6, 12812, 12a8a, 12bae ("sister and brother", as the keyword) (p5, p6).
- [x] Visual QA of the final build: second line of the new-scenario notice 9 px off centre (arm9:6b3d8, reworded); floor plan tex4505 said "Art Room" for 技術室, now "Crafts Room".
- [x] ranko:ea00-1001c, the closing history: runs to its end without a button (hands-off run).

### Ruled, no change
- 42 sentences too long for one page (s2): they turn at a comma or clause.
- "gardening circle" (s2): glossary. ep1:40e4 white letters over the Kokkuri-san board (s2): the original writes over its board there too, by its own commands.
- Six quotations with the narration on their line (ep2:ae48, ec68, 21b7c, 84adc, 885cc, a3648): a break would cost a page.
- "Private Hanamine High School" in eight lines (s2): exactly those where the Japanese says 私立.
- `<Choices>` in ep1:8f0c4 (s2): a marker of the original in a part that is never drawn.
- White letters across Yamano's pale face, ep1:672e8 on (s2): readable, the letters are outlined; the build changes no picture or band command there. Not compared with the original on screen.
- "Deduction 2" stands only on the first page of a split message (p1): the engine's log shows pages one by one, the heading belongs to the message.
- The Deduction Logic tutorial says twice how to change modes (p1): so does the Japanese.
- yuka:16e58 choices start with a capital (p6): every choice does (D27).
- ep2:90f18 the last answer jumps back to the left (p3): the original's position.
- Wide lettering of "All Co., Ltd.", "team Poligon" in the staff roll (p7): Latin in the original pictures (`docs/re/graphics.md`).
- White letters over Takada's white coat, hitomi:2cba8 (p5): outlined; the build changes no band command there. Not compared with the original on screen.
- "Haguros forced absolute obedience on Tataras" without articles, logic:1256a (p6): the field holds 45 letters.
- Five "Added:" banners shorter than the title of their entry, such as "Police Headquarters" (visual QA of the final build): chosen short forms, see the glossary.
- Rating and arrows of the scenario select are blank for a moment after the menu (p7); black bars at the Fox Mound (p2); white text on the diary pictures (p2): the original's.
- `work/states/play/ep0_17001.dsv` hangs on loading (p2): an edited save; it hangs the original ROM too.
