---
name: general-html-report-style
description: House style for every HTML report of project 578 (scRNA-seq IPF integration, GSE136831 / GSE128033) - Quarto books, Quarto documents and R Markdown/markdown pages. Crick branding from the Crick PowerPoint template (logo, partner strip, "Francis Crick Institute Theme" colours) with Crick green #B9E66E as the prominent bioLOGIC colour, the bioLOGIC lockup under the Crick logo, .html main page and .htm chapters, continuous bold "Figure N:" / "Table N:" legends with pdf / Excel download links, dynamic (DT / itables) tables, JavaScript-free drop-down menus for groups of figures or tables, and authors/emails on every page. Use whenever an HTML report, Quarto book chapter, figure legend, table or drop-down is created or restyled in this project.
---

# Project 578 IPF integration: HTML report style

Sub-skill 1 of the project skill for
`578_scRNAseq_IPF_integration_GSE136831_GSE136831_GSE128033`.
Canonical copy, assets included, under git:
`<project>/scripts/IPF_integration/analysis_V2/claude_skills/general-html-report-style/`
(`<project>` = the folder with the name above; find it by walking up from the working directory).
Edit the repo copy, then republish. The catalog copy carries the text files only, and the images live in the repo copy's `assets/`.

## 0. First use in a project: ask for the authors

If `analysis_V2/report_authors.yml` (in the repo) does not exist, **ask the user before rendering anything**:
1. Computational Biology author(s): default **Stefan Boeing**;
2. their email address(es): default **stefan.boeing@crick.ac.uk**.

Write the answer to `analysis_V2/report_authors.yml` from `templates/report_authors.yml.template`
(the `author:` list with `name`, `email` and `affiliations`, default affiliation "Bioinformatics and Biostatistics, The
Francis Crick Institute"). Every book reads it via `metadata-files: [../report_authors.yml]`, so names and
emails appear in each page's title block. Also put them in the footer (`@@AUTHOR_FOOTER@@` in the `_quarto.yml`
template, e.g. `Stefan Boeing ([stefan.boeing@crick.ac.uk](mailto:stefan.boeing@crick.ac.uk))`).
Don't ask again once the file exists. Edit it only if the user says so.

## 1. Layout: the existing project reports

The new reports follow the layout of the earlier reports in `<project>/html_local/` (`Main_Analysis.html`,
`DGE_Analysis.html` and their `.htm` chapters):
- Quarto **website** project with a **docked sidebar** grouped into sections (the overview page first);
- table of contents on the **left** (`toc-title: Contents`, `toc-depth: 5`);
- **code folded** (`code-fold: true`), line numbers, copy button, `highlight-style: arrow`;
- `embed-resources: true`: each page is one self-contained file.
The new design replaces the old `minty` theme and Crick-logotype jpg with the files in section 3.

## 1a. Code: always included, folded by default

- Every Quarto book, Quarto document or R Markdown / markdown-based HTML page **includes all code**, **folded** in the
  default view: `code-fold: true`, `code-summary: "Show code"`, `execute: echo: true` (R Markdown:
  `code_folding: hide`).
- Never hide code: no `echo=FALSE`, `include=FALSE` or `#| echo: false` / `#| include: false`. To suppress a chunk's
  *output*, use `results="hide"` / `#| output: false` (code stays visible). `message=FALSE` / `warning=FALSE` are fine.
- Helper code (section 5) is **pasted into a setup chunk** of the book (the first chapter, or each stand-alone document),
  not `source()`d or imported from a file, so that it appears in the report.

## 2. File endings

- The **main page** of a book gets **`.html`** (project `output-ext: html`).
- **Every chapter gets `.htm`**: each chapter header contains
  ```yaml
  format:
    html:
      output-ext: htm
  ```
  The web server lists only `.html` pages as entry points.
- Book folders: `scripts/IPF_integration/analysis_V2/<book>/` (4 levels below the project root);
  output: `html_local/<book>/` (`output-dir: ../../../../html_local/<book>`). Figures go to
  `html_local/<book>/report_figures/` and tables to `html_local/<book>/report_tables/`. Links are always relative.

## 3. Design (Crick main brand, bioLOGIC project brand)

Source: the attached Crick PowerPoint template (`Crick PowerPoint Template.potx`), theme **"Francis Crick
Institute Theme"**. The template itself is not stored. Only the extracted files are:

| asset (`assets/`) | origin | use |
|---|---|---|
| `crick_logo.png` | template `ppt/media/image1.png` | `website: sidebar: logo:` (top of the sidebar) |
| `crick_partners.png` | template `image5.png` (colour, centred) | footer partner strip (data URI in the CSS) |
| `crick_partners_black.png` | template `image4.png` | spare (monochrome) |
| `logo.ico` | bioLOGIC icon (project 690, unchanged) | favicon |
| `biologic_lockup_horizontal.svg` (+ `_1200.png`) | bioLOGIC branding (project 690) | sidebar, **directly under the Crick logo** (data URI) |
| `biologic_lockup_stacked*.svg/png`, `*_reversed.svg`, `project_logo.svg`, `project_logo_512.png` | bioLOGIC branding | square spaces / dark backgrounds / symbol |

bioLOGIC lockup rules: wordmark spelled "bioLOGIC"; never recolour, distort or add effects; horizontal lockup at least
120 px wide (stacked 80 px); `_reversed` versions on dark backgrounds.

**Colours** (template theme):

| role | hex | use |
|---|---|---|
| **green (accent1): prominent bioLOGIC colour** | **`#B9E66E`** | title double rule (under black), h2 side bar, sidebar border, active sidebar item, TOC marker, legend side bar, table headers (black text), drop-down border/selection, footer rule |
| green tint (accent6) | `#DDF2B6` | hover, code side bar |
| pale green | `#F4FAEA` | legend background, striped rows |
| black (dk1) | `#000000` | headings, text on green, header bottom rules |
| Crick blue (dk2) | `#3264B9` | **links** (download "here"), h3, Bootstrap `$primary` |
| light blue / yellow / purple | `#7DD2FF` / `#FAE618` / `#C669FF` | callouts |

`#B9E66E` was chosen as the template colour closest to the historic light green of bioLOGIC.
**Green is never used for text** (contrast too low on white). Text on green is black.
Fonts: Aptos Display / Aptos, with system fallbacks. No web fonts. Square corners.

**Style files** (`style/`):
- `ipf578.report.style.css.tmpl` is the CSS source with placeholders. `build_css.py` embeds the lockup and partner strip as
  data URIs and generates the drop-down rules, writing **`ipf578.report.style.css`**.
- `ipf578.theme.scss` holds the Bootstrap variables.
- `ipf578.plain.style.css.tmpl` holds the plain-page CSS. The build writes `ipf578.plain.style.css` (section 5a).
- `python style/build_css.py --install <book_dir>` copies `ipf578.report.style.css`, `ipf578.theme.scss`,
  `crick_logo.png` and `logo.ico` into a book folder.

## 4. No JavaScript on the web server

Assume **JavaScript does not run** where the pages are shown. JavaScript may work only inside the dynamic tables.
- Never load a `.js` file, CDN or web font. `embed-resources: true` inlines what Quarto needs. Check after rendering:
  `grep -o '<script[^>]*src="[^"]*"' html_local/<book>/*.htm* | grep -v 'src="data:'` must return nothing.
- Never rely on JavaScript for navigation or content: **no `panel-tabset`**, no `<select onchange>`, no plotly/
  htmlwidgets other than the tables. Sidebar sections are fully expanded (`collapse-level: 99`). Code-fold uses `<details>`
  and works without JavaScript.
- **Drop-down menus are pure HTML + CSS** (radio inputs, a `<details>` list and CSS `:checked` rules), written by the helpers.
- Dynamic tables carry a `<noscript>` note pointing to the Excel download, and the legend always has the download link.
- Test with JavaScript **disabled** (Playwright `java_script_enabled=False`): sidebar, legends, drop-downs and footer
  must work, and tables must show the download note.

## 5. Figures and tables: numbering, legends, downloads, drop-downs

- **Continuous numbering** across all chapters of a book, in sidebar order: Figure 1, 2, … and Table 1, 2, ….
  The helpers keep per-chapter counts in `report_numbering.json` next to `_quarto.yml` (commit it). If a chapter's
  number of figures or tables changes, re-render the chapters after it (delete their `_freeze/` entries).
- Legend format (the `.report-legend` class: green side bar, pale-green background):
  **`Figure N:`** in bold, a description of the figure, then *"This figure can be downloaded `here`."*, where
  **here** is a Crick-blue web link to the **pdf** (`target="_blank"`).
  Tables: **`Table N:`** in bold, a description, then *"This table can be downloaded as an Excel file `here`."*, linking the **xlsx**.
- Every figure is saved as **png** (shown, embedded) and **pdf** (download). Every table is saved in full as **xlsx**.
- **Tables are always dynamic**: R **DT** (`DT::datatable`), or **itables** (offline bundle, embedded once per page) in
  python chapters. Show at most the top 200 rows. The xlsx holds the full table. Round only non-integer columns
  to 4 significant digits.
- **Several figures or tables of the same type go in a drop-down menu** (one per sample, contrast, cell type, …).
  **Each item keeps its own number, its own legend and its own unique download link**. The menu shows the selected
  label and highlights it in green.

Helpers in `templates/` (paste their full code into a visible, folded setup chunk; see section 1a):

| R (`report_helpers.R`) | python (`report_helpers.py`) | output |
|---|---|---|
| `rn_init(chapter)` | `rn_init(chapter)` | start numbering for this chapter |
| `rn_save_plot(obj_or_fun, base, w, h)` | `rn_save_fig(fig, base)` | png + pdf in `report_figures/` |
| `rn_figure(base, text)` | `rn_figure(base, text)` | figure + legend (R chunk `results="asis"`; python `output: asis`) |
| `rn_dropdown_figures(id, items)` | `rn_dropdown_figures(id, items)` | JS-free menu; items `(label, base, text)` |
| `rn_table(df, base, text)` | `rn_tables_init()` once, then `rn_table(df, base, text)` | DT / itables + legend + xlsx (R: print the tagList from a normal chunk) |
| `rn_dropdown_tables(id, items)` | `rn_dropdown_tables(id, items)` | JS-free menu of tables; items `(label, df, base, text)` |

Python helpers return raw-HTML blocks (```` ```{=html} ````), so Quarto never re-parses them as markdown.

## 5a. Plain HTML pages (made without Quarto)

Gateway pages, viewer landing pages and other stand-alone pages use the same house style without Quarto:
- python: `style/plain_page.py` with `write_plain_page(title, body_html, out, nav=[(text, href|None)], subtitle=...)`
  (or the CLI `python style/plain_page.py --title ... --body body.html --out html_local/<page>.html`);
- R: `rn_plain_page(title, body_html, out_file, skill_dir, nav = list(c(text, href|NA)), subtitle = ...)` in `report_helpers.R`.
Layout: left column with the **Crick logo and the bioLOGIC lockup directly under it**, a black rule and optional navigation; main
column with a title above the black + green double rule, an author/date block with a green side bar, and the body; footer
with the green rule, authors + emails, the GitHub link, and the partner strip. The CSS (`style/ipf578.plain.style.css`, built
by `build_css.py`) and all images are inlined, so the page is one file with no JavaScript. Legends, drop-downs and tables in the body
use the same helper functions and classes as the books; numbering on a stand-alone page starts at 1. Authors come from
`analysis_V2/report_authors.yml` (section 0).

## 5b. Post-render check (always run before handing back a report)

`python style/check_report.py html_local/<book> --quarto <book_dir>/_quarto.yml` (book) or
`python style/check_report.py <folder>` (plain pages). Exit code 0 = PASSED; 1 = at least one FAIL. Checks:
1. **external loads**: no `<script src>`, `<link href>`, `img/source/embed src`, CSS `url()` / `@import` other than `data:` URIs
   (inline JavaScript inside dynamic tables is allowed);
2. **broken links**: every relative `href` (pdf, xlsx, other pages) exists on disk;
3. **numbering**: `Figure N:` / `Table N:` run 1..n without gaps or duplicates across the book in sidebar order (stand-alone
   pages separately); prefix bold; each legend has a "here" link (figures pdf, tables xlsx/csv); no download link reused;
4. **file endings**: book main page `.html`, chapters `.htm`, every sidebar page rendered; pages outside the sidebar are flagged;
5. **JS-free layout and code**: no `panel-tabset` or `<select onchange>`, no collapsed sidebar sections; all code blocks folded.
Fix every FAIL and re-run the check. Report WARN lines to the user.

## 6. Templates

`templates/_quarto.yml.template` (placeholders `@@BOOK@@`, `@@BOOK_MAIN@@`, `@@BOOK_TITLE@@`, `@@AUTHOR_FOOTER@@`),
`Main_Analysis.qmd.template`, `chapter.qmd.template`, `report_authors.yml.template`, `report_helpers.R`,
`report_helpers.py`, `plain_page.html.template`. Key settings: `theme: [default, ipf578.theme.scss]`, `css: ipf578.report.style.css`,
`embed-resources: true`, `code-fold: true`, `echo: true`, `freeze: auto`, `favicon: logo.ico`, `sidebar: logo: crick_logo.png, style: docked,
collapse-level: 99, search: false`, `search: false`. Footer: authors + GitHub link
(`FrancisCrickInstitute/IPF_integration`) on the left, "The Francis Crick Institute · Project 578 IPF integration · bioLOGIC"
on the right, and the partner strip centred below.

## 7. Checklist for every rendered report

- [ ] `report_authors.yml` present (asked on first use); authors and emails in the title block and footer.
- [ ] All code included and folded (`code-fold: true`, `echo: true`; no hidden chunks; helpers pasted in).
- [ ] Main page `.html`, chapters `.htm`; output in `html_local/<book>/`.
- [ ] Crick logo, then the bioLOGIC lockup under it, in the sidebar; `logo.ico` favicon; partner strip in the footer.
- [ ] Green `#B9E66E` accents; links Crick blue; no green text.
- [ ] Continuous Figure/Table numbers; bold `Figure N:` / `Table N:`; pdf / xlsx "here" links that open in a new tab.
- [ ] Tables dynamic (DT / itables), top 200 rows, full xlsx.
- [ ] Groups of similar figures/tables in a JS-free drop-down; each item has its own legend and link.
- [ ] No external `<script src>`; page checked with JavaScript disabled.
- [ ] Plain (non-Quarto) pages written with `plain_page.py` / `rn_plain_page()`.
- [ ] `style/check_report.py` PASSED (no FAIL); WARN lines reported.
