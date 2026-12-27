# Hayarigami DS: Toshi Densetsu Kaii Jiken - English translation v{VERSION}

An unofficial English fan translation of 流行り神DS 都市伝説怪異事件 (Nintendo DS, Nippon Ichi Software, 2009). The whole
story, every menu, the database, the logic boards and the text drawn as pictures are in English. What stays in Japanese:
the title logo, a few brush-painted characters that are themselves a spell or a clue (the dialogue explains them), and
background signs too small to read.

## How to play

1. Dump your own copy of the Japanese cartridge (game code C4IJ). The dump must be exactly this file:

{BASE}

2. Apply `Hayarigami_DS_EN_v{VERSION}.xdelta` to it with an xdelta3 tool such as Delta Patcher or xdelta UI, or from the
   command line: `xdelta3 -d -s original.nds Hayarigami_DS_EN_v{VERSION}.xdelta hayarigami_en.nds`

3. The result is:

{PATCHED}

Start from a new save. The patch was tested in the DeSmuME emulator; it has not been tried on a real DS yet.

## Changes

- v1.1: the title shown in the DS menu is in English. Nothing else in the game changed.
- v1.0: first release.

This zip holds only a patch. Please don't ask for the game itself.

## Controls

A: next page, confirm. B: back. X: menu. Y: shortcut. R: read earlier messages.

## Something wrong?

Report untranslated text, typos, text that leaves its box, or crashes at
https://github.com/mtlgames/hayarigami-ds-toshi-densetsu-kaii-jiken-en/issues - a savestate or save file helps most.

This is a fan project, not affiliated with Nippon Ichi Software. The game and its characters are theirs.
