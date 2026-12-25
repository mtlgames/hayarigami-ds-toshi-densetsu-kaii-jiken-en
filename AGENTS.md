# Hayarigami DS: Toshi Densetsu Kaii Jiken (NDS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/hayarigami_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Extract:  `python -X utf8 tools/extract.py`      -> script/*.tsv, keeping the English (codes: `docs/re/script.md`)
- Boxes:    `python -X utf8 tools/boxes_check.py`  (width gate: marker build, budgets in `docs/boxes.tsv` = `tools/insert.py`, shots; engine notes: `docs/re/text-engine.md`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayarigami_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayarigami_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 2800 --sheet` (scenes: `tools/debug/scenes.tsv`; all of them: `python -X utf8 tools/debug/regen.py`; any string: `python -X utf8 tools/debug/view.py ep0:243c`; never ask the user to play to a scene)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify, written in phase 9; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Setup check: `python -X utf8 tools/doctor_check.py`

## Paths
- Original ROM: `rom/hayarigami.nds` (game code C4IJ; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA fork in `tools/desmume/` (release `qa-6`, URL in its `SOURCE.txt`; `"$(python tools/skill.py)/scripts/fetch_emu.py" desmume --version qa-6`; gitignored; default settings). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.
- Sequel, same series, further along: `../hayarigami-2-ds-toshidensetsu-kaii-jiken-en` (C42J). Read its `docs/re/`, `docs/skill-gotchas.md` and `tools/` before writing a tool; copy and adapt, never edit that repo from here. Keep shared names and terms the same in both glossaries.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Speed: run independent slow jobs (emulator runs, test groups) side by side, within what the machine can take; never drop a check to save time.
- NDS: ndspy `save()` is not byte-exact; save through the skill's `ndsrom.py`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
