# Graphics brief - Hayarigami DS: Toshi Densetsu Kaii Jiken (Nintendo DS)

You redraw Japanese text drawn as graphics (menu labels, banners, credits, signs) in English for a fan patch of a
horror detective visual novel. Work only on the groups named in your dispatch, one at a time in the order given, each
finished before the next. Do all the drawing yourself; do not dispatch subagents.
Read files over ~4 KB in parts (offset/limit, about 60 lines): a whole read may come back cut.

## Read first
1. `work/gfx/<group>.txt`: your images, what they say, the English to use where it is fixed, the font class.
2. `tools/gfxkit.py` (the drawing helpers), `tools/gfx.py` (docstring and `--help`), and the finished generators
   `tools/gfx_terms.py` here and those of the sequel, `../hayarigami-2-ds-toshidensetsu-kaii-jiken-en/tools/gfx_*.py`
   (read only: never write in that repo). Your group file names the one that did the same kind of image: copy it and
   change what differs, so both games look alike.
3. `glossary.md`: names and terms exactly as there. `docs/fonts.md`: only fonts under `fonts/`.

## How it works
- `python -X utf8 tools/gfx.py export NAME ..` writes `work/gfx/jp/NAME.K.png` (cell K of g2d/NAME.tx2, RGBA).
- `gfx/out/sequel/` holds finished English cells taken from the sequel (same pixels in both games): leave them, and don't
  draw a cell twice. Where a shared tile forces you to redraw one of them, say so in your report.
- Write one generator per group, `tools/gfx_<group>.py`, with the file-write tool. It reads the originals through
  `gfxkit.open_cell`, redraws, and saves `gfx/out/<group>/NAME.K.png` (same size) for every cell that has Japanese. A cell
  without Japanese needs no file. Keep the wording in the generator's table, one row per label.
- The build snaps your colours to the palette the image already has (a sprite: 16 colours), so take fill and edge colours
  from the original lettering (`picture.getpixel`), and keep small text crisp.
- **Cells share tiles.** `open_cell` returns the pixels another cell also shows. Two cells may only disagree on their own
  tiles; `gfx.py check` names a clash. Redraw every cell that shows the shared tile the same way, or keep off it.
- Pixels outside every sprite cannot hold ink (the check says so).

## You may write only
`tools/gfx_<group>.py`, `gfx/out/<group>/`, and scratch files in `work/gfx/`. Don't edit other tools, the build,
`glossary.md`, docs or another group's files; don't run the build or an emulator; don't commit. If you need a change to
shared code, describe it in your report.

## Style
| Class | Font | Look |
|---|---|---|
| Buttons, menu entries, small labels | `latin` (8 px capitals); `narrow` (7 px) where the words do not fit | the original's fill and outline colours, one font per row of labels |
| Headings, banners, credits, result cards | `OldStandard-Bold.ttf`, 14 px and up; smaller only if nothing else fits | the original's fill, edge and shadow |
| Blood-splatter lettering (title menu, Save/Load) | `CaveatBrush.ttf`, as large as the splatter holds | the original's fill, edge and splatter |
| Signs, papers, notes inside scene art | whichever of the above is nearest to the original's look | keep the object believable: same slant, ink colour, wear |

- Full words, no abbreviations, no invented text. If a label cannot fit in `narrow`, report the shortest wording that would.
- Same place and alignment as the original; the art behind the letters is inpainted (`erase`), never a flat patch.
- Long documents inside art: translate what a player can read at 1:1; lines that are only texture stay.

## Check every image (offline)
- `python -X utf8 tools/gfx.py check NAME ..` exits 0.
- `python -X utf8 tools/gfx.py show NAME .. --zoom 3 --out work/gfx/<group>_show.png`, then look at the picture with the
  Read tool: every letter readable, nothing left of the Japanese, no smudge or halo, nothing cut at an edge. Fix and look
  again until it is right. Show a few images at a time (the sheet is 1500 px wide; keep it under about 1500 px high).

## Report (your final message, only this)
Per group: cells done; cells not done and why; English you had to choose yourself (`image: JP -> EN`); shared-code
changes you need.
