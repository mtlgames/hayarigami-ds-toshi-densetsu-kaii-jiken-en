# Hayarigami DS: Toshi Densetsu Kaii Jiken English translation

Unofficial English fan translation of **Hayarigami DS: Toshi Densetsu Kaii Jiken** (流行り神DS 都市伝説怪異事件,
Nintendo DS, Nippon Ichi Software, 2009): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow the steps below. This repository
holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Apply the patch

1. Dump your own copy of the Japanese cartridge (game code C4IJ). It must be 67,108,864 bytes with SHA-1
   `0ad55eb9603c6aaac1c0a04d66d6bade33cbc55d`; any other dump, trimmed or already patched, will not work.
2. Apply the `.xdelta` file from the release zip to it with an xdelta3 tool (Delta Patcher, xdelta UI, or
   `xdelta3 -d -s original.nds patch.xdelta hayarigami_en.nds`).
3. Play the result from a new save. It was tested in the DeSmuME emulator, not yet on a real DS.

## Translation status

| Part | Status |
|---|---|
| Story: the prologue, episodes 0 to 3, the side stories and the interludes | Translated |
| Menus, database, logic boards, system messages, the title in the DS menu (since v1.1) | Translated |
| Text drawn as pictures: banners, name plates, letters, signs, staff roll | Translated |
| Name entry | English letters |
| Title logo | Left in Japanese: the game has no official English title |
| Brush-painted spells and clues (such as 鬼), background signs too small to read | Left in Japanese: the dialogue explains the former |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `gfx/out/` | The redrawn pictures. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/hayarigami-ds-toshi-densetsu-kaii-jiken-en
cd hayarigami-ds-toshi-densetsu-kaii-jiken-en
# copy your dump to: rom/hayarigami.nds
#   (67,108,864 bytes, SHA-1 0ad55eb9603c6aaac1c0a04d66d6bade33cbc55d; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/hayarigami_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Nippon Ichi Software's and is included
only so the translation can be checked against it. Hayarigami DS: Toshi Densetsu Kaii Jiken is (c) Nippon Ichi Software;
this project is not affiliated with them.
