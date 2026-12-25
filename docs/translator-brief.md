# Translator brief - Hayarigami DS: Toshi Densetsu Kaii Jiken (Nintendo DS, 2007)

You translate part of the Japanese script into English for a fan patch: a first-person horror detective visual novel about
urban legends, where every case has a scientific and an occult answer.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents. Never edit anything outside `work/tl/`.
Read files over ~4 KB in parts (Read with offset/limit, about 60 lines a part); a whole read may come back cut.

## Read first (once)
1. `docs/style-reference.md` - voices, address forms, example pairs. Match these voices.
2. `docs/synopsis.md` - "Everyone" and the section of your episode (the id says which: `ep1:...`, `yuka:...`). Its **Keep**
   lines are binding: they protect twists. **Fixed** lines are used word for word.
3. `build/terms_<batch>.txt` for each batch - binding names and terms (full table in `glossary.md`).
4. `glossary.md` from the heading "Later terms" to its end: terms and wordings settled since those files were made.

## Input: `work/tl/<batch>.tsv`
`id<TAB>on screen<TAB>label or box<TAB>byte limit<TAB>Japanese`, in script order.
- *On screen* is the portrait on the top screen when the message starts: a hint, often NOT the speaker. The narrator is
  never shown. Decide the speaker from the speech style and the flow.
- *Label* is the script label number. When it changes, the next lines may be another branch, not what happens next.

## Codes (copy each one, in the same order; the check enforces it)
| Code | Meaning |
|---|---|
| `[p]` `[e]` | end of the message: keep at the end |
| `[w]` | waits for a key, then goes on below: a natural pause between two sentences or two speakers |
| `[c1]` `[c2]` | an effect (sound, pause, picture): keep it at the same point of the sentence |
| `[x1]` `[x2]` | places a line on the screen: put it at the start of an English line. See "Placed lines" |
| `[choice1]text[/choice]` | one option the player picks; at most 208 px a line and 6 lines for all options: keep them short. Keep the `[n]` before the first |
| `[name:8]` `[name:9]` | the player's surname / given name (Kazami / Junya). Full name: `[name:9] [name:8]` |
| `[v1=...]` | the game draws this keyword's fixed English there, always in brackets: `[Ranko Indou]`. The terms file lists it as `[v:犬童蘭子] -> Ranko Indou`. Write only `[v1]` and make the sentence fit that word as it stands (its capitals, singular, no article inside) |
| `[v1=nothing]` | draws empty brackets, in the Japanese too: word the English as a dramatic blank ("Her name is... [v1].") |
| `[n]` | a line break that matters (a heading, a list, a letter). Elsewhere never write one: the game wraps the text itself |

Special messages:
- *Placed lines* (`[x1]...[n][x2]...`): mails, poems, dates and places, spoken on a black screen. The build centres or
  aligns them again: write no spaces to position them. A line holds about 38 letters: where a line would be longer, break
  it yourself with `[n]`. Lines may be divided differently from the Japanese as long as every code is there, in order.
- *Dates and places* (土曜日 午前９：２５ / 鴨根大学付属病院): `Saturday, 9:25 AM`, then the place on its own line.
- *Title cards* type themselves out, one code per character: spread the codes evenly through the English words.
- *Two copies of one choice*: an option may stand twice with almost the same text (the game shows one of them). Give both
  the same English.
- *Tutorials*: チュートリアル『推理ロジック』 is `Tutorial: Deduction Logic`. Square brackets are only for codes. A code right
  before マーク draws the badge itself: "marked with a [c1] symbol".
- `【名前】登録` (box `logic_slot`): a banner that a database entry was added: `Added: Mimibukuro`, with the entry's title as in the
  terms file, shortened as the Japanese does (`...`) only when the check says it is too wide.
- `[c1]・・・・・・[c2]`: dots with codes between them stay one `...` with the codes around it, as in the Japanese order.

No length limit for messages: extra pages are added on their own. Boxes with a byte limit (`logic_topic` 45 bytes in at
most two lines, titles, track names of 11 letters) are hard limits: shorten the wording, not the names.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`; also allowed: é ♪ ○ × ■ ㊨.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK. If the check
demands a glossary name that would read badly there, still use the name. Try one line with
`python -X utf8 tools/batches.py fit "text" --id <id>`.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Prose a novel reader would enjoy: vary sentence openings, no stacked "It was... that", no literal 「〜ようだ」 chains
  ("it seemed that it appeared"). 「・・・・・・」 alone is "...".
- Narration is in the past tense; the present only for a jolt or a general truth.
- Keep the speaker audible: register markers become the English devices of the style table. A line any speaker could have
  said is a mistake.
- Read each scene back as English only, once it is done. The usual failures: a dropped subject given to the wrong person
  ("you" for "she", "sir" to a woman), a set phrase taken word by word (そうですね as "None"), three clauses piled up in
  Japanese order, an idiom that means something else.
- Two speakers in one message are divided by `[w]` or by closing and opening quotes: keep each speech in its own quotes.
- A speech that runs over several messages opens with a quote in the first and closes in the last, as in the Japanese.
- Clues are exact: times, numbers, left and right, who said what, colors, smells. Vague Japanese stays vague: 犯人, 人物,
  あの人, 相手 get no gender ("the culprit", "the figure", "they") unless the text has given one.
- Clock times are 12-hour everywhere: "2 PM", "1:25 to 1:45 PM", "a little after 11 at night". Ages, counts under ten and
  floors in words, larger in digits.
- Fix obvious typos of the Japanese silently and report them as `UNSURE`.
- Quotes: 「」 is "...", 『』 is '...', speech over the phone and quoted letters too, 《》 is <<...>>. ！？ and ？！ are both "!?".
- Repeated lines (letters, mails, catchphrases in the synopsis) use the fixed wording. Before you word a letter, mail,
  message on a wall or a line quoted from an earlier scene, grep `script/` and `work/tl/*.out.tsv` for its Japanese.
- Phone メール is "mail" ("I got a mail"), never "text". Dashes are always "--", never longer.
- Calques the reviewers keep finding: 口を開いた "spoke up" (not "opened his mouth"), 微妙な顔 "an awkward look", 人が悪い
  "that's mean of you", 〜のことが……？ asks about feelings.
- Kogure's であります lines keep "sir" / "ma'am" even when short, angry or factual; with Yuuka he is gruff and plain. Check
  that a line is his before adding it. A sentence that runs over two messages must read whole when the two are joined.
- An ominous line with no subject or object (もう逃がさない) stays as open in English ("No getting away now").
- Before a short reply (そう, いいえ, 何故そう思う) or a quoted promise, look at who asked what in the line before.
- Never invent words to give a code something to stand on: two codes may stand side by side.
- Lines that lean on each other ("anything of the sort", "like me") are translated as a pair, so the reference still works.
- Showa years: 昭和N年 is 1925 + N (昭和20年代 = 1945-54, 昭和30年前半 = the mid-1950s).
- Indou drawls in short factual lines and case briefings too. No British idiom anywhere ("you're on about", "you lot").
- A guess of the narrator's (例えば, とか, かもしれない) stays a guess: "Say he had...", never a plain fact.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this, no summary of the story)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
