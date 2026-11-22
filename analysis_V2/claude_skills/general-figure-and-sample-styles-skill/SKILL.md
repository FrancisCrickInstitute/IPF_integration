---
name: general-figure-and-sample-styles-skill
description: Figure and sample-colour preferences for every python and R figure of an analysis (project 578 IPF integration and similar) - ggplot2 (R) / plotnine or seaborn (python) in the theme_bw house style of the project-690 reports, colours chosen from the Crick PowerPoint template palette, samples coloured as shades of their sample-group colour with sampleName/sampleColor stored in scripts/[repo]/design/sample.name.and.group.colors.csv, heatmaps with ComplexHeatmap (R) or seaborn (python), and differential expression always shown as volcano AND MA plots. Use whenever a figure, palette, sample colour, heatmap or DE plot is made.
---

# Figure and sample styles

Self-contained skill module. Helpers: `scripts/figure_style.R` and `scripts/figure_style.py` (same functions, same
colours; paste into a notebook setup cell, or `source()` / import them). Style references: `reference/` (project 690
figures). Rendered examples of the helpers: `examples/`.
Repo copy: `<project>/scripts/IPF_integration/analysis_V2/claude_skills/general-figure-and-sample-styles-skill/`.

## 1. Plotting libraries

| figure | R segments (`%%R`) | python segments |
|---|---|---|
| all standard plots (scatter, bar, box/violin, dot, line, UMAP...) | **ggplot2** (+ ggrepel for labels) | **plotnine** (ggplot grammar) or **seaborn** |
| heatmaps | **ComplexHeatmap** (+ circlize) | **seaborn** (`clustermap` / `heatmap`) |
| differential expression | **volcano plot AND MA plot**, always both (`plot_volcano_ma`) | same (`volcano_ma`) |

Use base matplotlib/scanpy plotting only when there is no reasonable ggplot/plotnine/seaborn route (for example
scanpy-specific embeddings). Then apply `set_mpl_style()` so the look matches.

## 2. House style (from the project 690 reports, `reference/`)

`theme_crick()` (R: ggplot2 theme; python: plotnine theme; `set_mpl_style()` for seaborn/matplotlib):
- `theme_bw` base: **white panel with a thin dark-grey frame** (#333333) on all four sides;
- **light-grey major grid** (#EBEBEB), **no minor grid**;
- axis text dark grey (#4D4D4D), axis titles black;
- **title left-aligned, plain (not bold), slightly larger; a one-line subtitle** with the key parameters (n, model, thresholds);
- legend on the right, **no legend title for class legends**, no key boxes/background;
- facet strips light grey (#F2F2F2) with the same frame.
Points not in focus ("n.s.", "Rest", background cells) are **light grey `#BEBEBE`**. Thresholds are **dashed** grey lines (fold change) and a
**dotted** line (p value). Labels are repelled with thin leader lines (ggrepel / adjustText).
Save every figure as **png (300 dpi for reports) and pdf**.

## 3. Colours: Crick PowerPoint template palette

Theme **"Francis Crick Institute Theme"** of the Crick PowerPoint template (`Crick PowerPoint Template.potx`):

| name | hex | template slot |
|---|---|---|
| Crick blue | `#3264B9` | dk2 |
| purple | `#C669FF` | accent3 |
| green | `#B9E66E` | accent1 |
| light blue | `#7DD2FF` | lt2 |
| yellow | `#FAE618` | accent2 |
| black | `#000000` | dk1 |
| tints | `#99B2DC`, `#BEE8FF`, `#DDF2B6` | accent4-6 (backgrounds, light fills only) |

- **New colours for sample groups, categories, dots or bars** come from `GROUP_BASE` in this order:
  `#3264B9, #C669FF, #B9E66E, #7DD2FF, #FAE618, #000000`. More than 6 categories: `group_palette(n)` adds darker, then
  lighter variants of the same hues. For many categories (for example > 12 clusters) a larger qualitative palette may be
  used. Say so in the figure legend or notebook.
- **DE direction: standard red and blue**: up in the numerator group **red `#B2182B`**, up in the reference group **blue `#2166AC`** (ColorBrewer RdBu ends), n.s. grey `#BEBEBE`. Not from the template, by choice.
- **Heatmap scale (row z):** blue-white-red `#3264B9 / #FFFFFF / #C0392B`. Red is not in the template; it is kept for
  readability of diverging scales.
- Explicit colour instructions from the user, and existing fixed colours (`sampleColor`, `clusterColor`), always win.

## 4. Sample groups and samples: shades of one base colour

Whenever the data have a sample-group column (`sample_group`, `sample.group`, `sampleGroup`, `group`, `condition`) and a
sample column (`sampleName`, `sample.name`, `sample_name`, `sampleID`, `sample_id`, `sample`):
- each **sample group** gets one **base colour** (`groupColor`) from the palette;
- every **sample** of that group gets a **shade of the base colour** (`sampleColor`: same hue and saturation, lightness
  spread around the base by about 0.15 per extra sample, at most 0.45 wide, kept between 0.22 and 0.78, so no shade is
  near-black or near-white). Samples of one group therefore always look related;
- the table is stored as **`<project>/scripts/<github repo>/design/sample.name.and.group.colors.csv`** with columns
  `sample_group, sampleName, groupColor, sampleColor` (hex). Project 578: `scripts/IPF_integration/design/sample.name.and.group.colors.csv`.
- `sample_colors(meta, csv = <that path>)` (R and python) creates or extends the file. **Colours already in the file are
  kept.** A new group gets the next free base colour. A new sample in an existing group re-shades only that group. Order =
  first appearance (stored file first, then the metadata), so R and python give identical colours.
- Use these colours for every sample-level figure. Keep `sampleName` / `sampleColor` (and `sample_group` /
  `groupColor`) as columns in AnnData `.obs` and Seurat `meta.data`, so they survive subsetting and conversion.
- If the user prescribes group colours, pass them (`group_colors = c(IPF = "#...")` / `{"IPF": "#..."}`); samples are still
  shaded from them.

## 5. Differential expression: volcano AND MA, always

`plot_volcano_ma(res, ...)` (R, returns `list(volcano, ma)`) / `volcano_ma(df, ...)` (python, returns `(volcano, ma)`):
- input columns: gene, `log2FoldChange`, `padj`, `baseMean` (change the argument names for other tools, e.g. `avg_log2FC`,
  `p_val_adj`; use mean expression for the MA x-axis);
- significance: `padj < p_cut` and `|log2FC| > lfc_cut` (defaults 0.05 / 1; state them in the subtitle);
- volcano: x = log2FC, y = -log10(padj), dashed |FC| lines, dotted padj line;
  MA: x = log10(mean normalised counts + 1), y = log2FC, solid 0 line, dashed |FC| lines;
- the top `n_labels` genes per direction (by |log2FC| x -log10 padj) are labelled;
- name the directions in plain words (`up_label = "Up in IPF"`, `down_label = "Up in Control"`) and the contrast in the title.

## 6. Heatmaps

- R: `heatmap_samples(mat, cols)` wraps **ComplexHeatmap**. It shows row z-scores, a `group` + `sample` annotation from the
  colour sheet, columns split by sample group, a frame around each block and no cell borders. Draw with legends at the bottom:
  `draw(ht, heatmap_legend_side = "bottom", annotation_legend_side = "bottom")`. Add further annotations (sex, batch, a
  score barplot) with `HeatmapAnnotation` / `rowAnnotation`, as in `reference/ref690_heatmap.png`.
- python: `clustermap_samples(mat, col_colors=...)` wraps **seaborn** `clustermap` with the same colour scale. Pass
  `groupColor`/`sampleColor` from the colour sheet as `col_colors`.

## 7. Checklist

- [ ] ggplot2 / plotnine / seaborn used; ComplexHeatmap or seaborn for heatmaps.
- [ ] `theme_crick()` (or `set_mpl_style()`) applied; plain left-aligned title + subtitle; grey n.s. points.
- [ ] New colours from the Crick palette (`GROUP_BASE` / `group_palette`); user and fixed colours respected.
- [ ] Samples shaded within their group; `design/sample.name.and.group.colors.csv` written / extended, not overwritten.
- [ ] Every DE result shown as volcano **and** MA plot, directions named, thresholds in the subtitle.
- [ ] png + pdf saved for every figure.
