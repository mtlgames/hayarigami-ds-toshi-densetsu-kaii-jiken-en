# Graphics text survey

All names are `g2d/<name>.tx2` in NitroFS. `python -X utf8 tools/ndsgfx.py [PREFIX]` renders them to
`work/gfx_survey/`, `tools/gfx_sheets.py` makes contact sheets. Method: static sweep of all 1,080 images (three
read-only reviewers on the sheets, full size where unclear), 2026-12-26. Not yet checked against a marker-build tour,
so which screen loads which image is unproven. Transcriptions are reading aids: re-read the image before redrawing.

Container: six u32 offsets (NCGR, NCLR, NCER, NANR, ...; FFFFFFFF = absent) padded to 0x18; the file may be LZ10,
Huffman or RLE compressed. 16 `g2d/*.NSCR` are screen maps for some UI screens.

## To redraw (D5: all of it)

| Images | Japanese | Kind |
|---|---|---|
| tit003 | はやりがみ / 流行り神 / 都市伝説怪異事件 | title logo (no official English known: D5 keeps it only if so; decide in phase 6) |
| tit001 | 初めから, 続きから, オプション設定, 音物保管室, 序章, シナリオ選択, 戻る | title menu, two states |
| sina000 | 零 一 二 三 四 五 六 七 | numeral sprites (the rest of the sheet is Latin) |
| sina001 | スキップ, メニュー, バックログ, 戻る, 進める, キャンセル, ショートカット, オートプレイ, 選択肢までスキップ, オートスキップ, 済, 結論, セーブ, ロード, データ削除, 分岐ツリー, 推理ロジック, データベース, オプション, 氏名変更, シナリオ選択, タイトル画面 | in-game buttons, help panel, menu |
| option000 | 次の選択肢へ, セーブ, ロード, データ削除, データベース, 推理ロジック, オートスキップ, オートプレイ, バックログ, 分岐ツリー, メッセージパネル, キャンセル, 初期化, 決定, 本体切換 | key-config labels and buttons |
| bg5557, bg5560 | キーコンフィグ設定, 変更したいボタンを押して下さい; オプション設定, サウンド, 音楽/効果音ボリューム, 未読テキストのスキップ 有/無, オートプレイ時の待ち時間 秒, キーコンフィグ | config screens |
| name000 | 中止, 削除, 入力, 決定, 戻る, tabs あ/ア/漢, 苗字を変更します, 名前を変更します | name entry (also needs a Latin keyboard: engine work) |
| save000-004 | chapter names, シナリオ選択, 戻る, システム削除, 全体既読率, DB取得率, 総プレイ時間, セーブ位置, セーブ, ロード, データ削除 | save screens |
| select000-002 | S-D/ー クラス, 戻る, 音物保管室, メニュー, 未読, chapter plates (below), 総合既読率, プレイするシナリオを選択して下さい, 最高評価, 既読率 | scenario select |
| sukima000-002 | 戻る, 未読, 取得数, プレイするシナリオを選択して下さい, 隙間録, 被験者 | side-story screen |
| ofdb000-001 | F.O.A.F.ファイル データベース, 取得率, 戻る, 詳細, ファイルを選択してください | database screen |
| otomono000-002 | 取得数, 音物保管室, 名前, 取得条件, チェック, 一時停止, 戻る, 停止, ALLチェック | sound room |
| logic002, logic003 | 推理ロジック; 戻る, 前へ, 次へ, モード変更, 決定, 縮小, 拡大, 確定, mode banners, キーワード一覧 | logic screen |
| oftx0001-0200 | database term headers, one term each with a kana reading in 【】 (ブルンバン ... 殺生石); match them to `OccultFile.dat` titles | 200 banners |
| end000-021 | staff credits (D3: English; names need their readings), ending theme credit | credits |
| tex0008, tex0010-0017, tex0033-0034 | 総合評価, クラス ranks; chapter-end banners "... 完"; 可 / 否 | result screen |
| tex5100-5800 (first of each set) | 警視庁非公認事件記録 case-file title strips, per-character glyphs | 7 title strips |
| tex5107-5109, 5302-5306, 5402-5410, 5503-5511, 5602, 5703-5710, 5803-5812 | logic topic headings (紙切れの処置, 犯人像推理, ...) | about 40 banners |
| tex5900-5909, tex9995 | 臨兵闘者皆陳列在前; 退魔師 犬童蘭子 | brush lettering (kuji-in: keep or caption, decide in phase 6) |
| tex6100-6808 | character cards with name plates, "unknown" silhouette cards (tex6106, 6312, 6429, 6509, 6808), keyword chips (tex6117, 6330-6334, 6420-6421, 6521, 6617-6618, 6720) | logic cards, about 70 images |

Chapter titles: 第零話 チェーンメール / 第一話 コックリさん / 第二話 鬼 / 最終話 名前の無い駅 / 霧崎編 さとるくん /
人見編 カシマレイコ / ゆうか編 神隠し / 退魔師 犬童蘭子 / 隙間録.

## Text inside scene art (in scope under D5; redraw where the player is meant to read it)

| Images | What |
|---|---|
| tex3113, tex4109 | chain mail body, handwritten chain letter |
| tex1328, tex3313, bg1328, bg1329 | kokkuri-san board (the kana grid matters to the story: phase 5/6 decides) |
| tex3511, tex4439 | newspaper headlines |
| tex4303-4304, tex4905 | charm papers (犬, 狐) |
| tex4416, tex4438, tex4505, tex4612, tex4710-4712 | clinic sign, handwritten note, school floor plan, stone inscription, file labels, sketch note |
| tex4801-4802, tex4808-4809, tex4904, tex5918-5921 | 手術中 lamp, graffiti, book cover, door plate, haiku |
| bg0901, bg1005, bg1310-1313, bg1320, bg1343, bg1500-1501, bg1702, bg1712, bg4312 | hospital, school, bus stop, funeral and door signs |
| bg1304-1305, bg1332-1333, bg1806 | library shelf tag 歴史, gate of 須未乃大学, dark corridor 2病棟: missed at first, found by the playtesters and a look at all 246 backgrounds; group `signs` (`tools/gfx_signs.py`) |
| bg1711 | board 子どもの森 at the park's edge: missed twice, the contact sheets shrank the 54 backgrounds that are larger than the screen; all 54 looked at in full size since; group `signs` |
| bg3410-3415, bg3418, bg3421-3423 | brush lettering (殺ス, 鬼, 呪ウ), name card, calligraphy, letter to おねえちゃん, form |

Unreadable background signage and small print: keep (bg0910-0911, bg1108-1113, bg1335, bg1341, bg1511, bg1605,
bg1607, bg1708, bg1809, bg3401, bg4330, tex2700-2910 name badges, tex3804, tex4113-4115, tex4331-4402, tex4619-4707,
tex4797-4798, tex4906-4910, billboards of tex4000). The 47 `tex` pictures larger than the screen that are not redrawn were looked at in full size too.

## Unused PSP leftovers (no script command `ff08 9101 <number>` loads them, arm9 holds no constant for them)

bg5558, bg5564, bg5567, bg7000, bg7001, bg8000.

## Latin only or company logos (leave)

nowloading, bg5561 (GAME OVER), face000, tex3000-3002, tex4806-4807, tex5000, tex6507-6508, tex6619, end050-053.
Looked at and left, no words in them (lines and arrows of the logic boards): tex6151, 6370, 6398, 6399, 6450, 6531,
6621, 6721. Left by ruling: tit003 (D16), bg3411 and bg3414 (D18).

## State (2026-12-26)

Everything above is redrawn: 437 pictures in `gfx/out/<group>/`, drawn by `tools/gfx_*.py`, put in by the build
(`gfx.apply`). `gfx.py check` proves they fit. `gfx/src/` holds pictures of the sequel whose lettering
`tools/gfx_screens.py` reuses on this game's background.

Many labels are put together from word sprites that several cells share. Five tables at the top of `tools/gfx.py` change
the sprites themselves: `SLID` (first line of the case-file cards moved to the middle), `FEWER` (cells 47 and 57 of sina001 borrowed from "Delete Data"), `WITHOUT` (the shortcut panel
borrowed "Skip"), `PLACED` (the board's mode names), `CLOSER` (company names of the staff roll, checked by
`tools/debug/credit_centres.py`).
