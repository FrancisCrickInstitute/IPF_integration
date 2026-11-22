---
name: sc-biologic-viewer-shinyapp
description: "Self-contained, transferable recipe to build (or replace) a BioLOGIC single-cell viewer - the biologicViewerSC shiny app with MySQL back end - from an AnnData / scanpy project: asks full dataset vs geosketch (default 50,000 cells), the default panel split and its level order, and the project id; converts AnnData -> Seurat (anndata2ri), cleans metadata, writes all UMAP/tSNE/PC coordinates as metadata, sets colours, default split and panel order, backs up an existing app, uploads the expression tables and writes the iframe gateway page (FeatureView). Bundles python + R scripts, parameter template, requirements and pitfalls."
---

# sc- module: BioLOGIC single-cell viewer (biologicViewerSC shiny app)

Templates: `option_A_biologicViewer.ipynb` (BABS jupyter rpy2 template) and project 690 module `11_biologic_viewer`
(notebooks 01-02). The app is a golem/shiny app (`biologicViewerSC::seuratObjectToViewer`) whose data live in MySQL
(`<project_id>_geneID_tb`, `<project_id>_gene_expr_tb`) and whose menus come from parameter files in the app folder.

| file | content |
|---|---|
| `params.yaml` | all parameters (section `viewer`); `ASK` = must be answered by the analyst |
| `requirements.md` | container, R / python packages, compute |
| `scripts/viewer_prepare.py` | `load_object` (full / geosketch), `viewer_anndata`, `to_seurat_rds`, `suggest_project_id` |
| `scripts/viewer_build.R` | `prepare_viewer_object`, `viewer_params` (colours, default split, panel order), `backup_app`, `build_viewer`, `write_gateway` |

## 0. Ask first (do not start before these are answered)
1. **Project id** - confirm the BioLOGIC project id. If an earlier viewer / website exists, reuse its id (look in the old
   design file, e.g. `project_id` in `sc.design.file.csv`, or the old app folder `<id>_app`). If none is given, suggest one
   from the project folder name (`suggest_project_id()`, 10 characters or fewer, letters/digits/underscore).
2. **Full dataset or geosketch?** Default: **geosketch with 50,000 cells** (fast app, balanced rare cell types). Full
   data shows true cell densities but makes the app and the upload slow for > 200k cells.
3. **Default panel split** - which metadata column splits the plots when the app opens, and the **panel order**
   (left -> right). Example: `meta_Diagnosis` with `Control | IPF`. Offer the condition column as default.
4. Default gene (optional; default = most widely expressed gene), MySQL schema of the lab (`data_db`).
5. If `<project_id>_app` exists: replace it? (it is moved to `<project_id>_app_bak_<stamp>`, never deleted).

## 1. Input contract
AnnData with counts (`layers[counts_layer]`, integer or ambient-corrected), `obs` with `sampleName`, `sampleColor`,
`clusterName`, `clusterColor` (house conventions; other names work but lose the fixed colours), the split column, and the
embeddings in `obsm` (`X_umap` = default UMAP, optional further UMAPs, `X_tsne`, `X_pca` - required: kept as the app's reduction).

## 2. Workflow
1. `a = vp.load_object(P)` -> `va = vp.viewer_anndata(a, P)` -> `vp.to_seurat_rds(va, "viewer_input.rds")`.
   The default embedding must be called `UMAP` (`umaps: {UMAP: X_umap, ...}`) - the app opens on `UMAP_1`/`UMAP_2`.
2. R: `OsC <- prepare_viewer_object("viewer_input.rds", save_to = "viewer_seurat.rds")` (label cleaning: spaces -> `_`,
   `+` -> `pos`, `-` -> `neg`, other characters -> `_`; numeric NA -> 0; reductions > 50 dims removed,
   PCA kept; NormalizeData 1e4).
3. `params <- viewer_params(OsC, split, levels)`: colours from `clusterColor` / `sampleColor` / any one-to-one hex
   colour column; **default split = first entry of `params$splitPlotsBy`**, **panel order = order of the split column's
   entries in `params$catColorList`** (both set by the function; `seuratObjectToViewer(defaultSplitOption=)` is passed too).
4. `backup_app(P)`; `build_viewer(OsC, params, P)` (prints the default split and panel order read back from
   `parameters/menuParameters.txt` and `colorParameters.txt`); `write_gateway(P)`.
5. Check the app URL `<shiny_url><project_id>_app/` (HTTP 200) and open it once: plots split by the chosen column in the
   chosen order.
6. Record R packages: `renv::snapshot(project = getwd(), library = .libPaths()[1], packages = pk, prompt = FALSE)`.

## 3. Outputs
App folder `<shiny_base_path>/<project_id>_app/` (golem app, `parameters/*.txt`, `data/connect/db.txt` with the read
credentials - keep the folder non-public on disk), MySQL tables `<project_id>_geneID_tb`, `<project_id>_gene_expr_tb`
(replaced), gateway page `FeatureView.html` (on a BioLOGIC website every top-level `.html` is a tab - see skill
`sc-create-biologic-website`).

## 4. Pitfalls (seen in practice)
- rpy2 `%%R -i` does not convert python dicts or `pathlib.Path`: pass strings / scalars; pass lists as a comma-joined
  string and `strsplit` in R.
- `seuratObjectToViewer` fails with `attempt to select less than one element in get1index` when the object has no
  reduction (it loops over `1:length(reductions)`): keep the PCA (<= 50 dims) as a reduction; plot coordinates are
  metadata columns.
- The app's x/y default is the literal column `UMAP_1`/`UMAP_2`; without them it falls back to the 2nd/3rd axis option.
- Split options are character columns with fewer than `NmaxSplit` (42) levels; numeric-looking labels become numeric in
  the cleaning step and disappear from the split menu - prefix them (e.g. `C1`).
- Labels are cleaned (`-` -> `neg`), so give `split_levels` as in the object; `viewer_params()` cleans them the same way.
- `seuratObjectToViewer` re-uses an existing app folder: move the old one away first (`backup_app`) so no stale
  parameter files remain.
- Never print the database password; it is read from the house password file inside R.

## 5. Worked example (project 578, IPF integration)
project id `IPF` (from the original analysis), geosketch 50k of 279,738 cells, counts `decontX_counts`, default split
`meta_Diagnosis` = `Control | IPF`, UMAP = scANVI, schema `sc_data`, gene `SFTPC`. Reference implementation:
`scripts/IPF_integration/analysis_V2/notebook_sources/03_biologic/01_biologic_viewer.py` of that project.
