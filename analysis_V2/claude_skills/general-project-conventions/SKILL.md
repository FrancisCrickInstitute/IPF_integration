---
name: general-project-conventions
description: "House rules and project skill for project 578 scRNA-seq IPF integration (578_scRNAseq_IPF_integration_GSE136831_GSE136831_GSE128033). Load at the START of EVERY conversation in this project, before any planning or code. Always plan before running complex analyses and confirm the plan with the analyst. Contains the single-cell base approach (scanpy first, Seurat one way with CSV results back, latest project_full.h5ad and project_geosketch.h5ad, geosketch-first iteration, X_umap default, sampleName/sampleColor/clusterName/clusterColor and cta_ columns, YAML design file) and lists the skill modules to load and follow."
---

# Project 578 scRNA-seq IPF integration: house rules

Project folder: `/nemo/stp/babs/working/boeings/projects/yunemvam/brintha.selvarajah/578_scRNAseq_IPF_integration_GSE136831_GSE136831_GSE128033`
Git repo: `scripts/IPF_integration/` (GitHub `FrancisCrickInstitute/IPF_integration`); new analysis under `analysis_V2/`.
Repo copy of this skill: `scripts/IPF_integration/analysis_V2/claude_skills/general-project-conventions/` (canonical; edit
there, commit, republish). It is identical in content to `sc-rnaseq-base-skill` plus the project rules below.

## Start of every conversation

1. Load this skill, then the skill modules listed in section 0, and follow them for the whole conversation.
2. **Always plan before running any complex analysis** (several steps, long compute, new analysis module, anything
   writing the project objects). The plan names the inputs (geosketch or full object), the steps and methods (with the
   sc-best-practices reference where relevant), the parameters, the outputs and their locations, and the expected run time / HPC use.
3. **Always confirm the plan with the analyst before executing it.** Do not start a complex analysis on an unconfirmed
   plan. If the plan changes materially while working, stop and confirm again.
4. Specific tasks come in separate conversations; loading this skill alone is not a reason to start work.

# Single-cell / single-nuclei RNA-seq: base approach (rules shared with sc-rnaseq-base-skill)

Repo copy: `<project>/scripts/IPF_integration/analysis_V2/claude_skills/sc-rnaseq-base-skill/`
(`<project>` = `/nemo/stp/babs/working/boeings/projects/yunemvam/brintha.selvarajah/578_scRNAseq_IPF_integration_GSE136831_GSE136831_GSE128033`).
Helpers: `scripts/sc_base.py`, `scripts/sc_base.R`, `scripts/design_csv_to_yaml.py`. Templates: `templates/`.

## 0. Skill modules to load and respect throughout every single-cell analysis

Load all of them at the start (`skill("<name>")`; repo copies under `analysis_V2/claude_skills/`):

| module | repo path | governs |
|---|---|---|
| `general-html-report-style` | `analysis_V2/claude_skills/general-html-report-style/` | HTML report design, `.html`/`.htm`, numbered legends with downloads, dynamic tables, JavaScript-free drop-downs, folded code, post-render check |
| `general-setup-folder-structure-and-project-directory` | `analysis_V2/claude_skills/general-setup-folder-structure-and-project-directory/` | project folder, `envs/ workdir/ html_local/ data/ scripts/`, no large files in `scripts/` |
| `general-reproducible-analysis-environment` | `analysis_V2/claude_skills/general-reproducible-analysis-environment/` | R 4.5 / python 3.10 container, Jupyter + rpy2 notebooks, renv per sub-analysis, venv, Quarto book, `envs/` record, nbstripout |
| `general-hpc-connection-skill` | `analysis_V2/claude_skills/general-hpc-connection-skill/` | Slurm jobs on the Crick HPC |
| `general-figure-and-sample-styles-skill` | `analysis_V2/claude_skills/general-figure-and-sample-styles-skill/` | figure style, Crick palette, sample shades + colour sheet, heatmaps, volcano + MA |
| `general-nf-metro-dokumentation-skill` | `analysis_V2/claude_skills/general-nf-metro-dokumentation-skill/` | process map (first report chapter, rendered last) |

Precedence: explicit instructions from the analyst > this skill > the modules. Where modules disagree (e.g. two Quarto
book layouts, heatmap colours), follow `general-html-report-style` for reports and `general-figure-and-sample-styles-skill` for figures,
and say so.

## 1. Method choice

- **Reference:** when unsure how to do a step, look first at the single-cell best-practices guide
  https://www.sc-best-practices.org/ and follow its recommendation (cite the chapter in the report).
- **Default: scanpy** (python; scverse tools such as scvi-tools, decoupler, celltypist, milopy/pertpy).
  **Pivot to Seurat (R)** only when the method needed exists only in R or is clearly better there.

## 2. scanpy -> Seurat: one way only

- Convert **AnnData -> Seurat** (`anndata_to_seurat_rds()`: anndata2ri + SingleCellExperiment -> `as.Seurat`, the
  route of the project's notebook template). **Never convert a Seurat object back to AnnData.**
- Run the R package on the Seurat object. **Export its results from `meta.data`** (`export_seurat_results()` in
  `sc_base.R`; embeddings: `export_seurat_reduction()`) to a **CSV keyed by cell id**, then **import them into the
  project AnnData** (`import_r_results()` / `import_r_embedding()`). The AnnData object stays the single source of truth.
- Keep the R results CSV next to the analysis outputs (`workdir/<section>/`), with the R package version in the report.

## 3. Objects: always the latest under fixed names

- Two objects per project, in `<project>/data/anndata/` (design `objects.dir`):
  - **`<project_id>_full.h5ad`** (all cells),
  - **`<project_id>_geosketch.h5ad`** (geometric sketch, **50,000 cells** by default; python `geosketch` on `X_pca`).
- Both always hold the **latest, most advanced state**. Every save overwrites the file under the same name (atomic write),
  writes `<file>.md5`, and appends a row to `h5ad_md5_manifest.tsv` (date, md5, cells, genes, notebook, full/sketch).
  `uns['last_written_by']` and `uns['sections_run']` record which section produced the state.
- The sketch is a subset of the full object: all `obsm` embeddings, layers and obs columns are kept unchanged, and nothing is
  recomputed on the sketch. `obs['in_geosketch']` marks the sketch cells in the full object. After a full run the sketch is
  refreshed from the full object with the same cells (`sketch_from_full()`).

## 4. Default reduction

The selected best embedding (e.g. `X_umap_harmony`) is **copied to `obsm['X_umap']`** (`set_default_reduction()`),
with its source in `uns['default_reduction']` and a dated history. Plots and downstream tools use `X_umap` unless told
otherwise, so the best option is always obvious.

## 5. obs conventions

| column | content |
|---|---|
| `sampleName` | sample name (as in the sample sheet) |
| `sampleColor` | HEX colour per sample (from `scripts/<repo>/design/sample.name.and.group.colors.csv`, `general-figure-and-sample-styles-skill`) |
| `sample_group` (+ `groupColor`) | sample group and its base colour |
| `clusterName` | default cluster names |
| `clusterColor` | HEX colour per cluster (also written to `uns['clusterName_colors']` for scanpy) |
| `cta_*` | further cluster / cell-type annotations, e.g. `cta_celltypist_L2`, `cta_ref_transfer` |

`check_conventions()` must pass before every save. Carry these columns through every subset and the Seurat conversion.

## 6. Iteration: geosketch first, full dataset after review

For **every new analysis section / chapter and every new analysis module**:
1. Each section has the switch **`USE_GEOSKETCH = True`** (template `templates/analysis_section.qmd.template`;
   default from design `objects.use_geosketch`).
2. Run the **whole module on the geosketch** first. Review rounds update **only** `<project_id>_geosketch.h5ad`; no extra
   intermediate files.
3. The analyst reviews and suggests changes. Iterate on the sketch.
4. **Only after the analyst approves**, set `USE_GEOSKETCH = False` and render the module on the **full** object. This
   updates `<project_id>_full.h5ad` and refreshes the sketch from it. Large full runs go to the HPC (`general-hpc-connection-skill`).
Report which object a figure was made from ("geosketch, 50,000 cells" in the legend).

## 7. Design file (create before the analysis starts)

- Location: `scripts/<repo>/design/<project_id>.design.yaml` + `<project_id>.samples.csv` (one row per sample), both in git.
  Template: `templates/design.yaml.template`, `templates/samples.csv.template`.
- Format: derived from the legacy CSV design file (`scripts/IPF_integration/design/sc.design.file.csv`, wide and transposed
  with section headers). `scripts/design_csv_to_yaml.py legacy.csv out_prefix` converts it (`examples/IPF_legacy.*`).
  Sections:
  - `project`: id, name, lab, LIMS id, experiment type, species, Ensembl release, GSE ids, analyst;
  - `documentation`: title, subtitle, abstract;
  - `objects`: dir, fixed names, sketch settings, `use_geosketch`;
  - `conventions`: column names and the colour sheet;
  - `analysis`: QC cut-offs, n_top_genes, n_pcs, regression variables, integration method/batch key, resolution, primary reduction;
  - `reference_gene_sets`, `cell_signatures`, `database`, `app_display` where used.
  The sample sheet has `sampleName`, `sample_group`, `limsID`, `meta_*` attributes, input `type`/`path`/`gene.column`, and optional per-sample QC overrides.
- Fill in what can be found (GEO, existing sample sheets, data folders). **Ask the analyst for anything missing**:
  `load_design()` lists every value still marked `ASK`.
- Improve the design file as the analysis goes on (new fields, decisions). Every analysis section records the parameters it actually used.
- Legacy example note: the sample `path` entries of the old IPF design point to another project (565 colitis cellranger
  outputs) and must be corrected. The old file also lists GSE135893 in addition to GSE136831 / GSE128033.

## 8. Checklist (every section)

- [ ] Plan written and confirmed by the analyst before any complex analysis.
- [ ] Modules of section 0 loaded and followed.
- [ ] Method checked against sc-best-practices when in doubt; scanpy unless R is needed.
- [ ] R only via AnnData -> Seurat; results back as CSV; no Seurat -> AnnData conversion.
- [ ] `USE_GEOSKETCH` switch present; geosketch first; full run only after approval.
- [ ] Latest objects saved as `<project_id>_full.h5ad` / `<project_id>_geosketch.h5ad` with md5 + manifest row.
- [ ] `X_umap` = selected default embedding; `sampleName/sampleColor/clusterName/clusterColor` (+ `cta_*`) checked.
- [ ] Design yaml + sample sheet current; parameters used recorded in the report.
