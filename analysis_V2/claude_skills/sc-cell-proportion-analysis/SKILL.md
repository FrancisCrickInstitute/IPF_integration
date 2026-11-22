---
name: sc-cell-proportion-analysis
description: "Self-contained, transferable recipe for differential cell-type proportion (composition) analysis between two conditions in single-cell / single-nuclei RNA-seq: cells per sample x cell type tested with sccomp (primary; Bayesian beta-binomial, composition + variability, outlier removal; CmdStan with instantiate patch), propeller (speckle; logit + limma with covariate design) and scCODA (pertpy 0.10 coda extra with statsmodels shim), method concordance, stacked bar / strip / forest / volcano / MA figures. Bundles python + R scripts, parameter template, pinned requirements incl. CmdStan set-up; works in any pipeline."
---

# sc- module: differential cell-type proportions (sccomp, propeller, scCODA)

References: sc-best-practices, *Compositional analysis* (https://www.sc-best-practices.org/conditions/compositional.html);
Mangiola et al. 2023 PNAS (sccomp); Phipson et al. 2022 Bioinformatics (propeller); Büttner et al. 2021 Nat Commun (scCODA).
Proportions are compositional (one population expanding shrinks all others) and the sample is the unit.

| file | content |
|---|---|
| `requirements.md` | R + python versions, CmdStan installation, env vars, compute |
| `params.yaml` | parameters (section `da_proportions`) |
| `scripts/proportions.py` | count tables, scCODA, combination/concordance, pertpy shim, geosketch switch |
| `scripts/proportions.R` | sccomp (with instantiate patch) and propeller with covariates |
| `scripts/coalesce_streams.py` | merge rpy2 stream fragments in executed notebooks (needed before Quarto rendering) |

## 1. Input contract
Only `obs` of an AnnData (read backed): `obs[sample]`, `obs[celltype]`, `obs[factor]` with `numerator` / `denominator`,
optional covariates constant within a sample (study/batch). Cell counts must reflect the real composition - **do not use
a geometric sketch for interpretation** (it over-samples rare states; run on the full object).

## 2. Workflow
1. `smp, counts, props, long_csv = pr.count_tables(pr.read_obs(h5ad), P, out_dir)`.
2. Overview figures: stacked proportions per sample with sample / group / covariate colour strips; per-cell-type strip
   plot of sample proportions (log scale, group means).
3. **sccomp** (R): `run_sccomp(long_csv, out_dir, num, den, covariates, cores, seed, logit_fc)`:
   `formula_composition = ~ group + covariates`, `formula_variability = ~ group`, `bimodal_mean_variability_association = TRUE`,
   `sccomp_remove_outliers()` (falls back to the first fit on error), `sccomp_test(test_composition_above_logit_fold_change)`;
   keeps parameter `group<numerator>`. `c_*` composition, `v_*` variability (positive = more variable in numerator).
4. **propeller** (R): `run_propeller(long_csv, out_dir, num, den, covariates)` - logit proportions, design
   `~ 0 + group + covariates` (numerator first), contrast `c(1, -1, 0, ...)`, robust eBayes.
5. **scCODA** (python): `eff, ref = pr.run_sccoda(counts, smp, P, out_dir)` - automatic reference cell type (report it),
   credible = Final Parameter != 0.
6. `t = pr.combine(out_dir, counts, props, smp, P)` -> Up / Down / NS per method and concordance; check
   `t.attrs["propeller_sign_agreement"]` (sign of t vs ratio of group means, expect > 0.8).
7. Figures: sccomp forest (composition + variability, 95% CI, coloured if FDR < fdr), sccomp volcano + MA, scCODA log2FC
   bars (reference hatched / excluded), method x cell-type effect heatmap (scaled per method, `*` significant).
8. Geosketch / full switch via `pr.resolve_object_mode()`; outputs in `<out>/da_proportions/{geosketch|full}/`.

In Jupyter (rpy2): `%%R -i long_csv -i out_dir -i NUM -i DEN` then `source(".../proportions.R"); run_sccomp(...)`;
pass covariates as a comma-joined string and `strsplit()` in R.

## 3. Outputs
`counts_long.csv`, `sccomp_results.csv` (+ `sccomp_draws/`, large - keep out of git), `propeller_results.csv`,
`sccoda_results.csv`, `da_proportions_results.csv`.

## 4. Smoke test
3,000 cells / 6 samples, `sccoda_samples: 2000`, `sccoda_warmup: 500`: ~6 min including the first CmdStan compilation.

## 5. Pitfalls (seen in practice)
- In Jupyter + rpy2 (`%%R`) every printed R fragment becomes its own stream output; sccomp / CmdStan produced ~19,000
  in one cell, and Quarto/pandoc then hung for hours on that page. Run `python scripts/coalesce_streams.py <nb.ipynb>`
  after executing the notebook (merges consecutive stream outputs and keeps only the final state of carriage-return
  progress bars - scCODA's numpyro sampler wrote 19,000 progress lines, which alone made pandoc hang).
- `ImportError: cannot import name 'multipletests' from 'statsmodels.sandbox.stats.multicomp'` (pertpy 0.10 + statsmodels
  0.15): call `patch_pertpy_statsmodels()` before importing pertpy.
- `AttributeError: type object 'Placeholder' has no attribute 'prepare'`: install `pertpy[coda]`.
- instantiate / cmdstanr argument mismatch breaks model compilation -> `patch_instantiate()` (inside `run_sccomp`).
- CmdStan path must be visible inside containers (`SINGULARITYENV_CMDSTAN`, `SINGULARITYENV_SCCOMP_CACHE`).
- Install with pip constraints of the current freeze so scanpy / numpy / torch are not up- or downgraded.
- scCODA effects are relative to its reference cell type; sccomp needs no reference - compare directions, not magnitudes.

## 6. Worked example (project 578, IPF vs Control, 79 samples, 3 studies)
`celltype: clusterName`, `covariates: [meta_Dataset]`; sccomp parameters `(Intercept), groupIPF, datasetGSE135893,
datasetGSE136831`. Reference implementation: `analysis_V2/notebook_sources/02_dge_analysis/09_da_proportions.py` of that project.
