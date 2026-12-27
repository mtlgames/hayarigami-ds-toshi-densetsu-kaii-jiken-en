# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-26 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Owner's standing answer. |
| D2 | 2026-12-26 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. Owner's standing answer. |
| D3 | 2026-12-26 | Credits | stay Japanese, translate | English. Owner's standing answer. |
| D4 | 2026-12-26 | Abbreviations | engine work first (default), abbreviate | Skill default (not asked): full names and terms, engine work before shortening. |
| D5 | 2026-12-26 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. Owner's standing answer. |
| D6 | 2026-12-26 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-26 | Existing saves or savestates | - | None provided; build the debug tool as usual. |
| D8 | 2026-12-26 | Review agent | claude, codex, opencode, antigravity | `antigravity:gemini-4-neon-high` through the skill's `review_agent.py` (harness setting). |
| D9 | 2026-12-26 | Publishing | - | Push commits to `main`; never create a GitHub release or change the repo's visibility. The run ends at a built, verified release zip. 2026-12-27: the user asked to publish v1.0 and clean up; later releases still need their word. |
| D10 | 2026-12-26 | Slow commands | - | Run every check as often as before, but split independent slow work and run it in parallel; measuring scripts should take about a minute unless a reliable answer needs longer. Never overload the machine or weaken a result for speed. |
| D11 | 2026-12-26 | Temple 鬼哭寺 (not asked) | Kikokuji (the sequel), Oninakidera (this game's furigana) | Kikokuji Temple: names both games share stay the same in both patches. |
| D12 | 2026-12-26 | Long vowels (not asked) | always drop, exceptions | Hepburn without macrons, with the sequel's two exceptions: Indou (犬童) and Yuuka (ゆうか), which also keeps her apart from 由佳 Yuka in episode 1. |
| D13 | 2026-12-26 | Second-episode title 鬼 (not asked) | Demon, Oni | "Oni": the hornless character, the oni woman and the hidden root 隠 are the plot; "demon" only in set phrases. |
| D14 | 2026-12-26 | Text shared with the sequel (not asked) | translate anew, reuse | Reuse the sequel's English for identical strings (`tools/from_sequel.py`, 227 strings) so both patches read alike. |
| D15 | 2026-12-26 | Empty keyword brackets, `[var:f500]` (not asked) | patch in a word, leave | Leave: the original draws them empty too; the English is worded as a dramatic blank. |
| D16 | 2026-12-26 | Title logo under D5 (not asked) | redraw, keep | Kept in Japanese, as in the sequel: no official English version of the game exists. Everything else on the title screen is English. |
| D17 | 2026-12-26 | Kokkuri-san board (not asked) | keep the kana grid, A to Z | English board (A-Z, 0-9, Yes/No, Man/Woman): the script never spells a kana on it. |
| D18 | 2026-12-26 | Written spells: kuji-in 臨兵闘者皆陳列在前, the charms 犬 and 狐, the hornless 鬼 (not asked) | redraw, keep | Kept: the characters themselves are the spell or the clue; the dialogue explains them. |
| D19 | 2026-12-26 | Slips of the original in the database (not asked) | keep, put right | A plain slip (a wrong year, a miswritten title or name) is put right; an odd claim or opinion stays. Changed: occult 2, 13, 17, 38, 64, 90, 120, 200. |
| D20 | 2026-12-26 | Readings of names seen only in pictures (not asked) | leave Japanese, best guess | Best guess, Hepburn: staff names not in the sequel's table (`tools/gfx_credits.py`) and the bus stop 子彦山 "Mount Kohiko". Unconfirmed. |
| D21 | 2026-12-26 | Signs too small for their full text (not asked) | abbreviate, shorten in full words | Full words: hospital sign of bg0901 "University / Hospital", funeral cards 親族一同 "Kin", zoom buttons "Zoom-" / "Zoom+", shortcut panel "Next Choice" (to the next choice). |
| D22 | 2026-12-26 | システム削除 on the delete screen (not asked) | Delete All (sequel), Delete System | "Delete System": the button clears the system data only, and the game then asks "Delete the system data?". |
| D23 | 2026-12-26 | Kana and kanji tabs of the name entry (not asked) | redraw, keep | Kept: they name the Japanese letter pages, which still work; the screen opens on the letters. |
| D24 | 2026-12-26 | Name of the last chapter 最終話 (not asked) | Final Episode, Finale | "Finale" everywhere (chapter card, end card, save list, scenario select, Sound Archive): one name, and it fits every plate. |
| D25 | 2026-12-26 | Ratings ランク (not asked) | Rank, Class | "Class" (S Class, Class B+), as the redrawn rating screen says. |
| D26 | 2026-12-26 | Pages the English adds to scenes that play by themselves (not asked) | wait for a button, turn alone | They turn alone after 180 frames (3 seconds), as the rest of such a scene does. |
| D27 | 2026-12-26 | Choices that end the hero's sentence (not asked) | lower case, capital | Capital, as every other choice and most of the sequel's: two playtesters stumbled over the mixture. 54 messages changed. |
| D28 | 2026-12-27 | Title in the DS menu (owner: put it in English and release v1.1) | full title, "Hayarigami DS" alone as in the original | "Hayarigami DS / Toshi Densetsu Kaii Jiken / NIPPON ICHI SOFTWARE" in all six language slots: the title the project uses everywhere, and the original's publisher line (`MENU_TITLE` in `tools/build.py`). The logo inside the game stays Japanese (D16). |
| D29 | 2026-12-27 | Release v1.1 before `textqa.py --check` could finish (its record was deleted by the cleanup after v1.0; the machine was busy) | wait for all pages, release without that gate | Release without it. It covers only that gate and only v1.1: `tools/release.py` keeps the gate, and the next release must pass it. |
