# Visual-QA reviewer brief - Hayarigami DS: Toshi Densetsu Kaii Jiken

`$SKILL` is what `python tools/skill.py` prints.

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- the title logo in Japanese (ruled: no official English title) and its copyright line;
- the "F.O.A.F. File" banner sliding in or out at the top right, cut by the screen edge while it moves;
- looked into and accepted: kana and kanji tabs of the name entry (D23) and its "SELSCT" (the original's); "Intro" on the
  small save cell; the single brush kanji cards of Ranko's story (D18); title banners without a colon; company names in
  the credits a few px off centre; the two-line board plate "Fox / Mound" 1 px high and "Miyuki Kawahara", "Kyoko Yukimura", "Sachiko
  Sagami", "Etsuko Konoike", "Science Teacher" 2-6 px left (they share tiles with other names); a page that ends at a comma or dash because its sentence is longer than a page; "Best Rating" and "Read"
  without a value while the scenario select fades (the original does the same); the four marks under "Kohiko";
  "Surname change" and "Given name change" of `name000` (one set of tiles for both; no screen was found that draws them);
- in `play_*` sheets: a page still typing, the same page twice, a box without text between two pages, touch rings;
- `board_*`: the board's own look (grid, empty slots, a node cut by the screen edge); compare with the JP beside it;
- `picture_*`: a cell is a part of a screen, its flat blue-grey ground is only see-through area. Judge the words
  against the Japanese beside it: right meaning, spelled as in `glossary.md`, whole, no Japanese strokes left over.

## Sheets
Made by `tools/debug/tour.py`. `menu_*` and `picture_*` show pairs: `EN` (this build) left, `JP` (the original) right,
same input, so there is no `tour_jp/`. `play_*` and `staffroll_*` are English only. The wrapping and letters of the
dialogue were checked glyph by glyph by `tools/debug/textqa.py`; look at everything else on those sheets.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
