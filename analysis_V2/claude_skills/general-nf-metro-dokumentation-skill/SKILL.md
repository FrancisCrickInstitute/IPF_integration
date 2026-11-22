---
name: general-nf-metro-dokumentation-skill
description: Document a multi-step analysis as an nf-core-style tube map (seqeralabs/nf-metro, version 0.7.2 on python 3.10) and add it as the FIRST chapter of the analysis Quarto report while rendering it LAST. Top-to-bottom orientation; the selected option of every step is a solid line that continues; options tested but not used branch off as dotted spurs that end on the same level as the selected option and do not continue; the single-nuclei line is red (London Central-line red, configurable); long station labels are abbreviated automatically; a decisions table and an abbreviation key are produced. Use when a process map, tube or metro map, pipeline schematic or analysis-history diagram is requested.
---

# nf-metro documentation of a multi-step analysis

Self-contained skill module. Repo copy:
`<project>/scripts/IPF_integration/analysis_V2/claude_skills/general-nf-metro-dokumentation-skill/`.

| file | purpose |
|---|---|
| `scripts/build_process_map.py` | spec -> abbreviated labels -> map (`.mmd/.svg/.png/.pdf`) + `_decisions.csv` + `_labels.csv`; checks spur levels and area overlaps (exit 1 on failure) |
| `scripts/metro_py310.py` | layout/render library on top of nf-metro 0.7.2 (from the nf-metro skill, with three patches marked `[general-nf-metro-dokumentation-skill]`: spur end level = selected option, also across areas; spur spacing from label length; canvas wide enough for title and legend) |
| `scripts/abbreviate.py` | `abbreviate(label, max_len=16)`: phrase and word abbreviations (QC, HVG, DGE, norm., integr., annot. ...), capitalisation kept, truncation only as last resort |
| `scripts/render_map.py`, `render_lr.py`, `install_nf_metro.sh` | original nf-metro skill tools (plain render; left-to-right maps; installer) |
| `templates/process_map_spec_ipf578.py` | project 578 spec (EXAMPLE steps; replace with the steps actually run) |
| `templates/process_map_spec_template.py`, `lr_example.mmd` | full feature template (several lines, bundles, rows) and an LR example |
| `templates/quarto/00_process_map.qmd` | report chapter: builds the map, shows figure + pdf link, decisions table, abbreviation key |
| `templates/quarto/_quarto_snippet.yml` | book set-up: chapter listed first |
| `templates/quarto/render_book.sh` | two-pass render: whole book, then the process-map chapter again (rendered last) |
| `reference/tfl_colours.md` | London line colours |

## 1. Drawing rules

- Source: **nf-metro** (https://github.com/seqeralabs/nf-metro). nf-metro >= 1.0 needs python >= 3.11; in the
  R 4.5 / python 3.10 container use **0.7.2** (`pip install nf-metro==0.7.2 cairosvg`, or `scripts/install_nf_metro.sh`).
- **Orientation top to bottom** (one TB section; each analysis stage is a numbered area box, in processing order).
- **Selected option = solid line** that continues to the next step.
- **Options tested but not used = dotted branch to the right** of the selected path. Its **end point is on the same
  level as the selected option** and the branch **does not continue**. Several options sit side by side. This holds
  also when the selected option is the first station of the next area (alignment follows `LINKS`).
- **Single-nuclei line = red.** The red London line is the **Central line, `#DC241F`**. The **District line is green**
  (`#00782A`). The colour is one setting (`SN_COLOUR` in the spec). Other data types get other London line colours
  (`reference/tfl_colours.md`), and their unused options use the same colour, dotted.
- **Labels:** long process-step labels are abbreviated automatically (> 16 characters). The full names are listed under
  the map (`process_map_labels.csv`). Give clear full labels in the spec. Override an abbreviation by writing the
  short label yourself.
- Input/output document icons (`FILES`) mark data entering (e.g. GEO accessions) and the final object.

## 2. Spec (single source of truth)

Copy `templates/process_map_spec_ipf578.py` to `<book>/process_map/process_map_spec.py` and edit while the analysis
progresses:
- `REGIONS`: one dict per stage: `title`, `line`, `main=[(station, label)]` (selected path, top to bottom),
  `spurs={station_before_choice: [(id, label, "alt"), ...]}` (options tested, not used; key = station from which the
  choice was made, the next selected station is the selected option),
  `decisions=[dict(step, selected, tested, basis)]` (decisions table).
- `LINKS=[(last station of stage, first station of next stage, line)]`.
- `LINES`, `FILES`, `TITLE`, `LAYOUT` as in the nf-metro skill (full feature list in `process_map_spec_template.py`).
Record every decision when it is made (what was selected, what was tested, why). The map and the decisions table are
regenerated from the spec. Never edit the SVG by hand.

## 3. Report chapter: shown first, rendered last

- Copy `templates/quarto/00_process_map.qmd`, `templates/quarto/render_book.sh` and the `scripts/` folder (as
  `process_map/scripts/`) into the book folder.
- `book: chapters`: `index.qmd` (Quarto requires it first), **`00_process_map.qmd` as the first chapter**, then the
  analysis chapters. Add `resources: [_process_map/*]` so the pdf link works (`_quarto_snippet.yml`).
- **Rendered last:** Quarto renders book chapters in display order (`project: render` does not change that), so render
  with **`bash render_book.sh`**. Pass 1 renders the whole book; pass 2 renders `00_process_map.qmd` again after every other
  chapter. The chapter has `freeze: false`, so pass 2 always rebuilds it. Quarto websites (sidebar instead of chapters) use the same two passes.
- The chapter shows the map (png, with a pdf link opening in a new tab), the decisions table and the abbreviation key.
  Map files go to `_process_map/` next to the chapter; keep that folder out of git.
- Python for the chapter: the project venv/kernel with nf-metro 0.7.2, cairosvg, pandas, tabulate.

## 4. Build and check

`python process_map/scripts/build_process_map.py process_map/process_map_spec.py _process_map process_map`
prints `OK` only if no areas overlap and **every spur ends on the level of its selected option**. Then **look at the PNG**:
labels must not touch, and the title and legend must not be clipped.

## 5. Checklist

- [ ] Top to bottom; selected path solid and continuous; unused options dotted, ending level with the selected option.
- [ ] Single-nuclei line `SN_COLOUR` (Central red `#DC241F` unless the user wants District green).
- [ ] Long labels abbreviated; abbreviation key shown.
- [ ] Decisions recorded in the spec; decisions table in the chapter.
- [ ] Chapter first in the book, rendered last (`render_book.sh`); pdf link works.
- [ ] `build_process_map.py` OK and PNG inspected.
