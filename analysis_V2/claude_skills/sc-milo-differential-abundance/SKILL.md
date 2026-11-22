---
name: sc-milo-differential-abundance
description: "Self-contained, transferable recipe for Milo neighbourhood differential abundance (miloR) between two conditions in single-cell RNA-seq from an AnnData: kNN graph on a batch-corrected embedding, refined neighbourhoods, edgeR QL testNhoods with study covariate (automatic rank check) and graph-overlap spatial FDR, majority cell-type annotation with a Mixed label, groupNhoods with fallback, python plots (neighbourhood graph on UMAP, beeswarm, volcano, MA). Bundles python + R scripts, parameter template, pinned requirements and pitfalls; works in any pipeline."
---

# sc- module: Milo neighbourhood differential abundance

References: Dann et al. 2022, Nat Biotechnol 40:245 (Milo); https://github.com/MarioniLab/miloR; sc-best-practices,
*Compositional analysis* (https://www.sc-best-practices.org/conditions/compositional/). Milo tests abundance in
overlapping kNN neighbourhoods, so it finds shifts **within** cell types without cluster boundaries.

| file | content |
|---|---|
| `requirements.md` | R / python versions, renv note, compute |
| `params.yaml` | parameters (section `milo`) |
| `scripts/milo_io.py` | input export, result import, plots, per-cell-type summary, geosketch switch |
| `scripts/milo_da.R` | `run_milo()`: graph, neighbourhoods, counts, design choice, testNhoods, annotation, grouping, exports |

## 1. Input contract
AnnData with `obsm[embedding]` (batch-corrected latent space, e.g. scVI/scANVI/Harmony; the same one the UMAP is built
from), `obsm[umap]`, `obs[sample]`, `obs[celltype]`, `obs[factor]` (two levels), optional covariates constant per sample.
**Use the full object for interpretation** - a geometric sketch distorts cell density (fine as a smoke test).

## 2. Workflow
1. `d = mi.write_inputs(adata, P, out_dir)` (fails early if the embedding is missing).
2. R: `source("scripts/milo_da.R"); run_milo(out_dir, k, d, prop, numerator, denominator, covariates, alpha = spatial_fdr,
   mixed = mixed_frac, max_lfc_delta, n_cpu)`. Design = first full-rank of `~ 0 + group + covariates`, `~ 0 + group`;
   contrast `group<num> - group<den>`; `fdr.weighting = "graph-overlap"`; DA = up / down at SpatialFDR < alpha.
3. `da, edges = mi.read_results(out_dir, adata, P)`; `figs = mi.plots(da, edges, P, celltype_colors)`; `mi.per_celltype(da)`.
   Report: parameters table, neighbourhood size histogram (guide: mean size > 5 x number of samples), neighbourhood graph by
   cell type and by DA logFC, beeswarm per cell type, volcano / MA / P-value histogram, tables.
4. Geosketch / full switch via `mi.resolve_object_mode()`; outputs in `<out>/milo/{geosketch|full}/`.

## 3. Outputs
`milo_input_*.csv`, `milo_da_results.csv`, `milo_nhood_graph_edges.csv`, `milo_parameters.csv` (+ per-cell-type table).

## 4. Smoke test
3,000 cells / 6 samples, `k: 30`: ~2 min. Expect few or no DA neighbourhoods.

## 5. Pitfalls (seen in practice)
- Barcodes containing `|` (e.g. `Sample|BARCODE`): reading the inputs without an explicit separator made
  `identical(rownames(emb), barcodes)` fail (most likely `data.table::fread` separator auto-detection picking `|`).
  `run_milo()` reads with `sep = ","` and character barcodes, which fixed it.
- miloR must be installed where the active R library is (renv projects ignore user libraries).
- A 1-row dummy assay keeps the SingleCellExperiment small - Milo only needs the embedding and the metadata.
- Large neighbourhood graphs: draw edges with one `LineCollection` (a per-edge plot loop is very slow).

## 6. Worked example (project 578, IPF vs Control)
`embedding` = rep chosen by the integration benchmark (scANVI, 30 dims), `covariates: [meta_Dataset]`, `k: 50`, `prop: 0.05`.
Reference implementation: `analysis_V2/notebook_sources/02_dge_analysis/10_da_milo.py` of that project.
