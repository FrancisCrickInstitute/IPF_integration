---
name: sc-cell-cell-communication-liana
description: "Self-contained, transferable recipe for cell-cell communication (CCC) changes between two conditions in single-cell RNA-seq with LIANA+ (liana-py 1.10 on Python 3.10) and Tensor-cell2cell: (1) consensus ligand-receptor ranking per condition (rank_aggregate), (2) DE-based differential interactions from pseudobulk DE statistics (df_to_lr, stat = sign(logFC)*sqrt(F)), (3) per-sample scores decomposed with Tensor-cell2cell, rank by a robust elbow, factor loadings tested between conditions adjusting for study. Bundles a python script, parameter template, pinned requirements and known API pitfalls; works in any pipeline."
---

# sc- module: cell-cell communication with LIANA+ and Tensor-cell2cell

References: sc-best-practices, *Cell-cell communication* (https://www.sc-best-practices.org/mechanisms/cell_cell_communication.html);
Dimitrov et al. 2022 (LIANA, Nat Commun) and 2024 (LIANA+, Nat Cell Biol); Armingol et al. 2022 (Tensor-cell2cell, Nat Commun).
Inferred interactions are **expression-based hypotheses**, not proof of signalling.

| file | content |
|---|---|
| `requirements.md` | tested versions (liana 1.10.0, cell2cell 0.9.0, ...), install, compute |
| `params.yaml` | parameters (section `ccc`) |
| `scripts/ccc_liana.py` | all steps as functions (consensus, comparison, DE-based CCC, tensor, rank selection, factor tests, geosketch switch) |

## 1. Input contract
- AnnData with a **log-normalised** expression layer (`layer`, or `X` if `layer: null`) and gene symbols as `var_names`
  matching the LIANA resource (human: `consensus`; mouse: `mouseconsensus`).
- `obs[groupby]` cell types, `obs[sample_key]` replicates, `obs[condition]` with the two levels in `conditions`
  ([reference, test]), optional `obs[tensor_covariate]` (study/batch).
- For step 2 only: a per-cell-type DE table (columns `gene, logFC, padj, f_statistic, <cell-type column>`), e.g. the
  long table of module `sc-pseudobulk-dge-glmgampoi` restricted to the condition contrasts, with the cell type parsed
  from the contrast. Any pseudobulk DE with a signed statistic works (replace `stat` accordingly).

## 2. Workflow (`import ccc_liana as cc`)
1. **Consensus per condition** - `lr = cc.consensus_by_condition(adata, P)`: subset per condition, groupby made categorical
   without unused levels, `li.mt.rank_aggregate(resource, expr_prop, min_cells, use_raw=False, layer, n_perms)`.
   Report: `cc.count_matrices()` heatmaps (sender x receiver, per condition and test minus reference); `li.pl.dotplot`
   (colour `magnitude_rank`, size `specificity_rank`, both inverted, `top_n=25`, labels from `cc.focus_labels(d, focus)`);
   `cc.condition_comparison()` table. Pooled rankings are descriptive (no replicate model).
2. **DE-based differential CCC** - `dea = cc.dea_from_de_table(...)`; `de_lr = cc.de_based_ccc(adata, dea, P)`
   (`li.multi.df_to_lr`, `complex_col="stat"`; `interaction_stat` = mean of ligand and receptor stat). Class
   **Up in test** = both stats > 0 and min(padj) < `de_padj`; **Down** analogous. Report count heatmaps of Up / Down per
   sender x receiver; `li.pl.tileplot(liana_res=d, fill="expr", label="padj", label_fun=lambda x: "*" if x < 0.05 else np.nan,
   top_n=20, orderby="interaction_stat", source_title="Ligand", target_title="Receptor")`; tables. Inherits replicate-awareness
   from the pseudobulk DE.
3. **Tensor-cell2cell** - `tensor, ctx, tct = cc.tensor_by_sample(adata, P, input_path)` (cell types restricted by
   `cc.tensor_celltypes()` to those with >= `min_cells` cells in >= `tensor_min_sample_frac` of samples - report which are
   excluded; per-sample scores cached in `tensor_by_sample_cache`; `rank_aggregate.by_sample`, `n_perms=None`,
   `return_all_lrs=True`; `to_tensor_c2c(score_key="magnitude_rank", how="outer_cells")`);
   `rank, err, rule = cc.select_rank(tensor, upper_rank)` (plot `err` with the chosen rank);
   `F = cc.factorise(tensor, rank, runs)`; `tests = cc.test_factors(F["samples"], ctx, P)` (Mann-Whitney + OLS with
   covariate, BH). Report: sample loadings by condition (box + points, label lm padj), sample x factor heatmap ordered by
   condition and covariate, per factor top LR pairs / senders / receivers, LR loading table.
4. Geosketch / full switch: `cc.resolve_object_mode(cfg_flag, None, env_var)`; outputs under `<out>/ccc/{geosketch|full}/`.

## 3. Outputs (suggested names)
`liana_consensus_by_condition.csv.gz`, `liana_consensus_condition_comparison.csv.gz`, `liana_de_based_ccc.csv.gz`,
`liana_by_sample.csv.gz` (`adata.uns["liana_res"]` after step 3), `tensor_factors_{samples,lr,sender,receiver}.csv`,
`tensor_factor_tests.csv`.

## 4. Runtime (measured, project 578 geosketch: 50k cells, 79 samples, 38 cell types)
consensus per condition (1,000 perms) 9 min; DE-based 3 min; `by_sample` ~50 min (single-threaded) and a ~600 MB CSV;
rank selection on the full 79 x ~3,000 x 38 x 38 masked tensor did not finish ranks 1-15 within 4 h -> filter cell types
(`tensor_min_sample_frac`), `tensor_upper_rank: 10`, `tensor_runs: 3`, and cache the per-sample scores.

## 5. Smoke test
3,000 cells / 6 samples, `n_perms: 100`, `tensor_upper_rank: 6`, `tensor_runs: 1`: all three steps should finish in ~15 min.
Expect `select_rank` to fall back to maximum curvature on tiny data.

## 6. Pitfalls (seen in practice)
- Masked non-negative CP (`how="outer_cells"` with many rare cell types) scales badly: restrict the tensor cell types.
- `li.pl.dotplot(source_labels/target_labels)` raises `ValueError: [...] not found in liana_res['source']` if a label is
  absent from that condition -> `cc.focus_labels()`.
- `c2c.analysis.run_tensor_cell2cell_pipeline(rank=None)` crashes with `int() argument ... NoneType` when the elbow curve
  has no knee -> use `cc.select_rank()`; it also suppresses cell2cell's misleading "rank at the elbow is: 1" print.
- liana >= 1.11 needs Python >= 3.11; pin 1.10.0 on 3.10.
- Few cells per sample (e.g. a geometric sketch) make per-sample scores noisy; interpret condition effects on full data.
- A factor that tracks the study covariate is batch, not biology - always report the covariate-adjusted test.

## 7. Worked example (project 578, IPF vs Control, 79 samples)
`groupby: clusterName`, `condition: meta_Diagnosis`, `conditions: [Control, IPF]`, `tensor_covariate: meta_Dataset`, DE
table from glmGamPoi (`~ group + dataset`). Reference implementation: `analysis_V2/notebook_sources/02_dge_analysis/06-08_ccc_*.py`
of that project (not needed to use this module).
