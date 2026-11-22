# title: Integration benchmark and cell-cycle regression
# %% [markdown]
# # Integration benchmark and cell-cycle regression
#
# Four integration strategies are compared on the geosketch under **three cell-cycle treatments** (batch key
# `sampleName`; the diagnosis is never used as a batch variable, unlike the legacy Harmony run):
#
# | cell-cycle variant | PCA-based methods (unintegrated, Harmony, BBKNN) | scVI / scANVI |
# |---|---|---|
# | `none` | PCA of the log-normalised variable genes | no covariate |
# | `partial` | regress out `S_score - G2M_score` before PCA (keeps the cycling vs non-cycling difference) | `S_score - G2M_score` as continuous covariate |
# | `full` (legacy) | regress out `S_score` and `G2M_score` before PCA | both scores as continuous covariates |
#
# **Scoring** ([best-practices integration chapter](https://www.sc-best-practices.org/cellular_structure/integration.html)):
# scib-metrics bio-conservation and batch-correction metrics on the cells with a harmonised author label (GSE136831,
# GSE135893); graph-based metrics for all methods including BBKNN (which produces a graph, not an embedding); and
# cell-cycle metrics: variance of the latent space explained by the S/G2M scores, separation by phase within cell types
# (phase silhouette), and co-localisation of the GSE135893 proliferating cells with their lineage.
#
# **Selection rules** (analyst decisions 2026-11-21):
#
# 1. *Cell-cycle variant*: a variant is a **clear front-runner** if its best method's scib total score exceeds every other
#    variant's best by at least 0.02 and its bio-conservation score is not lower. Without a clear front-runner the
#    best-practices default is used: **no regression** (scores are computed and shown, not regressed).
# 2. *Integration method* within the chosen variant: highest scib total score among the embedding methods; BBKNN only if
#    it ranks first on the graph-based metrics. scANVI is trained with the same labels that score bio-conservation,
#    which favours it; scVI is its label-free counterpart.

# %% [markdown]
# ::: {.callout-tip title="Best practice"}
# - No integration method is best for every dataset: benchmark candidates with scib metrics that balance batch removal against conservation of biology.
# - Never use the biological condition (here IPF vs Control) as the batch variable - it would remove the signal of interest.
#
# Further reading: [Data integration](https://www.sc-best-practices.org/cellular_structure/integration.html){target="_blank"}
# :::
# %%
USE_GEOSKETCH = True     # review on the geosketch; set False only after approval (full run on the HPC)
design, samples = setup_chapter("06_integration_benchmark.ipynb")
import scanpy as sc, anndata as ad, scipy.sparse as sp, matplotlib.pyplot as plt, seaborn as sns, time, torch
A_ = design["analysis"]; BATCH = A_["integration_batch_key"]; LABEL = A_["integration_bio_label"]; NPC = int(A_["n_pcs"])
NCPU = int(os.environ.get("SLURM_CPUS_PER_TASK", "8")); torch.set_num_threads(NCPU); sc.settings.n_jobs = NCPU
adata, use_gs = load_input(design, ROOT, use_geosketch=USE_GEOSKETCH)
NOTE = object_note(adata, use_gs); timings = {}
adata.obs["CC_difference"] = adata.obs["S_score"] - adata.obs["G2M_score"]
VARIANTS = {"none": [], "partial": ["CC_difference"], "full": ["S_score", "G2M_score"]}
MARGIN = 0.02

# %% [markdown]
# ## PCA per cell-cycle variant

# %%
hvg = adata.var_names[adata.var.highly_variable]
for v, keys in VARIANTS.items():
    t0 = time.time()
    x = ad.AnnData(X=adata[:, hvg].layers["lognorm"].copy(), obs=adata.obs[["S_score", "G2M_score", "CC_difference"]].copy())
    if keys: sc.pp.regress_out(x, keys, n_jobs=NCPU)
    sc.pp.pca(x, n_comps=NPC, random_state=0)
    adata.obsm[f"X_pca_{v}"] = x.obsm["X_pca"]; timings[f"pca_{v}"] = time.time() - t0
del x

# %% [markdown]
# ## Harmony, BBKNN, scVI and scANVI per variant

# %%
import harmonypy, bbknn
hv = adata[:, hvg].copy()
hv.layers["counts_int"] = hv.layers["decontX_counts"].copy(); hv.layers["counts_int"].data = np.round(hv.layers["counts_int"].data)
hv.layers["counts_int"].eliminate_zeros()
max_ep = 20 if DEV else min(400, int(np.round(20000 / hv.n_obs * 400)) + 50)
MODELS = V2WORK / "models" / ("geosketch" if use_gs else "full"); MODELS.mkdir(parents=True, exist_ok=True)
REPS, hist, BB = {}, [], {}
for v, keys in VARIANTS.items():
    pc = f"X_pca_{v}"; REPS[("unintegrated", v)] = pc
    t0 = time.time()
    ho = harmonypy.run_harmony(np.asarray(adata.obsm[pc]), adata.obs, [BATCH], max_iter_harmony=20, random_state=0)
    Z = np.asarray(ho.Z_corr); adata.obsm[f"X_harmony_{v}"] = Z.T if Z.shape[0] == NPC else Z
    REPS[("harmony", v)] = f"X_harmony_{v}"; timings[f"harmony_{v}"] = time.time() - t0
    t0 = time.time()
    bb = ad.AnnData(obs=adata.obs[[BATCH]].copy(), obsm={"X_pca": adata.obsm[pc]})
    bbknn.bbknn(bb, batch_key=BATCH, use_rep="X_pca", n_pcs=NPC, neighbors_within_batch=3)
    sc.tl.umap(bb, random_state=0); adata.obsm[f"X_umap_bbknn_{v}"] = bb.obsm["X_umap"]
    BB[v] = (bb.obsp["connectivities"], bb.obsp["distances"]); timings[f"bbknn_{v}"] = time.time() - t0
    # scVI / scANVI in a clean python process (the rpy2 libR pre-load slows PyTorch ~15x; see lib/train_scvi.py)
    t0 = time.time()
    hvv = hv.copy(); hvv.obs = hvv.obs[[BATCH, "meta_Dataset", LABEL] + keys].copy()
    for k_ in list(hvv.layers):
        if k_ != "counts_int": del hvv.layers[k_]
    hvv.obsm = {}; hvv.varm = {}; hvv.obsp = {}; hvv.uns = {}
    inp = MODELS / f"input_{v}.h5ad"; hvv.write_h5ad(inp); del hvv
    import subprocess
    r = subprocess.run([sys.executable, str(Path.cwd().parent / "lib" / "train_scvi.py"), str(inp), str(MODELS / v), BATCH, LABEL,
                        str(max_ep), str(5 if DEV else 30), ",".join(keys)], capture_output=True, text=True)
    print(r.stdout[-500:]); assert r.returncode == 0 and "TRAIN_OK" in r.stdout, r.stderr[-3000:]
    lat = np.load(MODELS / v / "latent.npz", allow_pickle=True)
    assert (lat["obs_names"] == np.asarray(adata.obs_names)).all()
    adata.obsm[f"X_scVI_{v}"] = lat["X_scVI"]; adata.obsm[f"X_scANVI_{v}"] = lat["X_scANVI"]
    REPS[("scVI", v)] = f"X_scVI_{v}"; REPS[("scANVI", v)] = f"X_scANVI_{v}"
    pr = pd.read_csv(MODELS / v / "scanvi_predictions.csv").set_index("cell_id").reindex(adata.obs_names)
    adata.obs[f"cta_scanvi_{v}"] = pd.Categorical(pr["label"].values); adata.obs[f"cta_scanvi_prob_{v}"] = pr["prob"].values
    tj = json.loads((MODELS / v / "timing.json").read_text()); timings[f"scVI_{v}"] = tj["scVI_s"]; timings[f"scANVI_{v}"] = tj["scANVI_s"]
    hist.append(pd.read_csv(MODELS / v / "history.csv").assign(variant=v))
    inp.unlink()
hist = pd.concat(hist)

# %% [markdown]
# ## UMAPs

# %%
for (m, v), rep in REPS.items():
    sc.pp.neighbors(adata, use_rep=rep, key_added="nn_tmp", random_state=0)
    sc.tl.umap(adata, neighbors_key="nn_tmp", random_state=0); adata.obsm[f"X_umap_{m}_{v}"] = adata.obsm["X_umap"].copy()
del adata.uns["nn_tmp"]; adata.obsp.pop("nn_tmp_connectivities", None); adata.obsp.pop("nn_tmp_distances", None)
COMBOS = [(m, v) for v in VARIANTS for m in ["unintegrated", "harmony", "bbknn", "scVI", "scANVI"]]
cl_pal = dict(zip(adata.obs.clusterName.cat.categories, adata.uns["clusterName_colors"]))
PH = {"G1": "#BEBEBE", "S": "#3264B9", "G2M": "#C669FF"}
items = []
for col, t, pal in (("Phase", "cell-cycle phase", PH), ("cta_author_harmonised", "harmonised author label", cl_pal), ("meta_Dataset", "dataset", None)):
    for m, v in COMBOS:
        fig = embedding_plot(adata, f"X_umap_{m}_{v}", col, f"{m}, cell cycle {v}: {t}", NOTE, palette=pal)
        base = f"umap_{m}_{v}_{safe(col)}"; rn_save_fig(fig, base, dpi=110); plt.close(fig)
        items.append(dict(label=f"{t}: {m} / {v}", base=base, text=f"UMAP after {m} integration with cell-cycle variant '{v}', coloured by {t} ({NOTE})."))
show(rn_dropdown_figures("umap_integration_variants", items, prompt="Colour: method / cell-cycle variant:"))

# %% [markdown]
# ## scib-metrics (embedding methods)

# %%
from scib_metrics.benchmark import Benchmarker
patch_scib_umap()   # umap-learn 0.6 / scib-metrics 0.5.6 compatibility (see lib/ipf578.py)
labd = adata[adata.obs[LABEL] != "Unknown"].copy()
labd.obs[LABEL] = labd.obs[LABEL].astype(str).astype("category")
t0 = time.time()
bm = Benchmarker(labd, batch_key=BATCH, label_key=LABEL, embedding_obsm_keys=list(REPS.values()),
                 pre_integrated_embedding_obsm_key="X_pca_none", n_jobs=NCPU)
bm.benchmark(); res = bm.get_results(min_max_scale=False); timings["scib"] = time.time() - t0
mtype = res.loc["Metric Type"]; scores = res.drop(index="Metric Type").astype(float)
inv = {rep: k for k, rep in REPS.items()}
scores.index = pd.MultiIndex.from_tuples([inv[i] for i in scores.index], names=["method", "variant"])
scores = scores.sort_values("Total", ascending=False); print(scores.round(3).to_string())

# %% [markdown]
# ## Graph-based metrics (all methods including BBKNN)

# %%
from scib_metrics.nearest_neighbors import NeighborsResults
import scib_metrics
from sklearn.neighbors import NearestNeighbors
K = 30
m_lab = (adata.obs[LABEL] != "Unknown").values; keep = np.where(m_lab)[0]
lab_codes = adata.obs[LABEL].astype(str).values[keep]; bat = adata.obs[BATCH].astype(str).values[keep]
def nn_emb(X):
    d, i = NearestNeighbors(n_neighbors=K, n_jobs=NCPU).fit(X).kneighbors(X); return NeighborsResults(indices=i, distances=d.astype(np.float32))
def nn_graph(D):
    D = D.tocsr(); idx = np.zeros((D.shape[0], K), dtype=np.int64); dist = np.zeros((D.shape[0], K), dtype=np.float32)
    for i in range(D.shape[0]):
        s, e = D.indptr[i], D.indptr[i + 1]; c, v_ = D.indices[s:e], D.data[s:e]; o = np.argsort(v_)[: K - 1]
        c = np.concatenate([[i], c[o]]); v_ = np.concatenate([[0.0], v_[o]])
        if len(c) < K: c = np.pad(c, (0, K - len(c)), mode="edge"); v_ = np.pad(v_, (0, K - len(v_)), mode="edge")
        idx[i], dist[i] = c, v_
    return NeighborsResults(indices=idx, distances=dist)
grows = []
for m, v in COMBOS:
    if m == "bbknn":
        Dl = BB[v][1][keep][:, keep]; nl = nn_graph(Dl)
    else:
        nl = nn_emb(np.asarray(adata.obsm[REPS[(m, v)]])[keep])
    def safe_metric(f, *a, **k):     # a metric that fails (e.g. kBET diffusion not converging on a tiny label) is NaN, not fatal
        try: return f(*a, **k)
        except Exception as e: print(f"{m}/{v}: {getattr(f, '__name__', f)} failed: {type(e).__name__}"); return np.nan
    r = dict(method=m, variant=v, iLISI=float(safe_metric(scib_metrics.ilisi_knn, nl, bat)),
             cLISI=float(safe_metric(scib_metrics.clisi_knn, nl, lab_codes)),
             graph_connectivity=float(safe_metric(scib_metrics.graph_connectivity, nl, lab_codes)),
             kBET=float(safe_metric(scib_metrics.kbet_per_label, nl, bat, lab_codes)))
    na = safe_metric(scib_metrics.nmi_ari_cluster_labels_leiden, nl, lab_codes, optimize_resolution=True, n_jobs=NCPU)
    r.update(NMI=float(na["nmi"]) if isinstance(na, dict) else np.nan, ARI=float(na["ari"]) if isinstance(na, dict) else np.nan); grows.append(r)
gm = pd.DataFrame(grows).set_index(["method", "variant"])
gm["bio_graph"] = gm[["cLISI", "NMI", "ARI"]].mean(1, skipna=True); gm["batch_graph"] = gm[["iLISI", "graph_connectivity", "kBET"]].mean(1, skipna=True)
gm["total_graph"] = 0.6 * gm.bio_graph + 0.4 * gm.batch_graph; gm = gm.sort_values("total_graph", ascending=False)

# %% [markdown]
# ## Cell-cycle metrics

# %%
from sklearn.linear_model import LinearRegression
from sklearn.metrics import silhouette_samples
cc = adata.obs[["S_score", "G2M_score"]].values; phase = adata.obs.Phase.astype(str).values
ct = adata.obs[LABEL].astype(str).values
prolif = adata.obs.get("cta_author_GSE135893", pd.Series(index=adata.obs_names, dtype=object)).astype(str)
lineage = {"Proliferating Macrophages": "Myeloid", "Proliferating T Cells": "Lymphoid", "Proliferating Epithelial Cells": "Epithelial"}
# per-cell lineage: GSE136831 author category; GSE135893 "Immune" split into lymphoid / myeloid by author cell type; GSE128033: none
cat = adata.obs.get("cta_author_category", pd.Series(index=adata.obs_names, dtype=object)).astype(str).values.copy()
lymph135 = {"T Cells", "NK Cells", "B Cells", "Plasma Cells", "Proliferating T Cells"}
is135 = (adata.obs.meta_Dataset == "GSE135893").values
cat[is135 & (cat == "Immune")] = np.where(np.isin(prolif.values[is135 & (cat == "Immune")], list(lymph135)), "Lymphoid", "Myeloid")
rng = np.random.default_rng(0)
def cc_metrics(X):
    X = np.asarray(X); var = X.var(0)
    r2 = np.array([LinearRegression().fit(cc, X[:, j]).score(cc, X[:, j]) for j in range(X.shape[1])])
    cc_var = float((r2 * var).sum() / var.sum())
    sils = []
    for c in np.unique(ct[ct != "Unknown"]):
        idx = np.where((ct == c))[0]
        if len(set(phase[idx])) < 2 or len(idx) < 50: continue
        idx = rng.choice(idx, min(len(idx), 2000), replace=False)
        sils.append(silhouette_samples(X[idx], phase[idx]).mean())
    pidx = np.where(prolif.isin(lineage).values)[0]; coloc = np.nan
    if len(pidx) >= 10:
        nn = NearestNeighbors(n_neighbors=16, n_jobs=NCPU).fit(X).kneighbors(X[pidx], return_distance=False)[:, 1:]
        want = prolif.values[pidx]
        known = np.isin(cat, ["Myeloid", "Lymphoid", "Epithelial", "Endothelial", "Stromal", "Mesenchymal"])
        coloc = float(np.nanmean([np.mean(cat[nn[i]][known[nn[i]]] == lineage[want[i]]) if known[nn[i]].any() else np.nan
                                  for i in range(len(pidx))]))
    return dict(cc_variance_explained=cc_var, phase_silhouette_within_celltype=float(np.mean(sils)) if sils else np.nan,
                proliferating_lineage_colocalisation=coloc)
ccm = pd.DataFrame([dict(method=m, variant=v, **cc_metrics(adata.obsm[REPS[(m, v)]] if m != "bbknn" else adata.obsm[f"X_pca_{v}"]))
                    for m, v in COMBOS]).set_index(["method", "variant"])
ccm.loc[ccm.index.get_level_values("method") == "bbknn", ["cc_variance_explained", "phase_silhouette_within_celltype"]] = np.nan
print(ccm.round(3).to_string())

# %% [markdown]
# ## Results

# %%
show(rn_tables_init())
sc_plot = scores.copy(); sc_plot.index = [f"{m} / {v}" for m, v in sc_plot.index]
fig, ax = plt.subplots(figsize=(14, 0.35 * len(sc_plot) + 2))
sns.heatmap(sc_plot, annot=True, fmt=".2f", cmap="Blues", vmin=0, vmax=1, cbar=False, ax=ax, linewidths=0, annot_kws={"fontsize": 7})
ax.set_xticklabels([f"{c}\n({mtype[c]})" for c in sc_plot.columns], rotation=90, fontsize=7); ax.set_ylabel("")
ax.set_title(f"scib-metrics on {labd.n_obs:,} author-labelled cells (batch = {BATCH}, label = {LABEL})", loc="left")
fig_show(fig, "scib_metrics_heatmap", f"scib-metrics (0-1, higher is better) per integration method and cell-cycle variant, ordered by the "
         f"total score (0.6 x bio-conservation + 0.4 x batch correction); author-labelled cells of the {NOTE}.")
table_show(scores.reset_index().round(4), "scib_metrics_table", "scib-metrics scores per method and cell-cycle variant (unscaled).")
table_show(gm.reset_index().round(4), "graph_metrics_table", f"Graph-based metrics on the {K}-nearest-neighbour graph of every method and variant "
           "(BBKNN: its batch-balanced graph); bio_graph = mean(cLISI, NMI, ARI), batch_graph = mean(iLISI, graph connectivity, kBET), "
           "total_graph = 0.6 x bio + 0.4 x batch.")
table_show(ccm.reset_index().round(4), "cell_cycle_metrics_table", "Cell-cycle metrics per method and variant: share of latent variance "
           "explained by the S/G2M scores (lower = less cell-cycle signal), mean phase silhouette within cell types (lower = cells of one type "
           "separate less by phase), and the fraction of the 15 nearest neighbours of GSE135893 proliferating macrophages / T cells / "
           "epithelial cells that belong to their lineage (higher = cycling cells stay with their cell type). BBKNN: graph only, not computed.")
fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
cm = ccm.reset_index()
for ax, col in zip(axes, ccm.columns):
    sns.barplot(data=cm, x="method", y=col, hue="variant", palette={"none": "#BEBEBE", "partial": "#7DD2FF", "full": "#3264B9"}, ax=ax)
    ax.set_title(col.replace("_", " "), loc="left", fontsize=10); ax.set_xlabel(""); ax.tick_params(axis="x", rotation=45); ax.legend(frameon=False, fontsize=7)
fig_show(fig, "cell_cycle_metrics", f"Cell-cycle metrics per integration method and cell-cycle variant ({NOTE}).")

# %% [markdown]
# ## Selection

# %%
best_per_var = scores.reset_index().sort_values("Total", ascending=False).groupby("variant").head(1).set_index("variant")
ranked = best_per_var.sort_values("Total", ascending=False)
top_v, second = ranked.index[0], ranked.iloc[1]
bio_col = [c for c in scores.columns if c.lower().startswith("bio")][0]
clear = (ranked.Total.iloc[0] - second.Total >= MARGIN) and (ranked[bio_col].iloc[0] >= ranked[bio_col].iloc[1:].max())
variant = top_v if clear else "none"
v_rule = (f"clear front-runner: '{top_v}' total {ranked.Total.iloc[0]:.3f} vs next {second.Total:.3f} (margin >= {MARGIN}) with no lower bio-conservation"
          if clear else f"no clear front-runner (best '{top_v}' {ranked.Total.iloc[0]:.3f}, next {second.Total:.3f}; margin < {MARGIN} or lower "
          "bio-conservation): best-practices default, no regression")
sv = scores.xs(variant, level="variant").sort_values("Total", ascending=False); gv = gm.xs(variant, level="variant").sort_values("total_graph", ascending=False)
best_emb = sv.index[0]; method = "bbknn" if gv.index[0] == "bbknn" else best_emb
m_rule = ("BBKNN ranks first on the graph-based metrics" if method == "bbknn" else
          f"{best_emb} has the highest scib total score within variant '{variant}'; BBKNN does not rank first on the graph-based metrics")
rep = f"X_pca_{variant}" if method == "bbknn" else REPS[(method, variant)]
if method == "bbknn":
    adata.obsp["bbknn_connectivities"], adata.obsp["bbknn_distances"] = BB[variant]
adata.obs["cta_scanvi"] = adata.obs[f"cta_scanvi_{variant}"]; adata.obs["cta_scanvi_prob"] = adata.obs[f"cta_scanvi_prob_{variant}"]
choice = dict(method=method, cc_variant=variant, rep=rep, umap=f"X_umap_{method}_{variant}", graph=("bbknn" if method == "bbknn" else None),
              rule=m_rule, cc_rule=v_rule, best_total_per_variant=ranked.Total.round(4).to_dict(),
              scib_total={f"{m}/{v}": round(t, 4) for (m, v), t in scores.Total.items()},
              graph_total={f"{m}/{v}": round(t, 4) for (m, v), t in gm.total_graph.items()},
              object=("geosketch" if use_gs else "full"), n_cells=int(adata.n_obs), date=datetime.date.today().isoformat(),
              timings_s={k: round(t, 1) for k, t in timings.items()})
(V2WORK / "integration_choice.json").write_text(json.dumps(choice, indent=1))
set_default_reduction(adata, choice["umap"], note=f"integration benchmark: {m_rule}; cell cycle: {v_rule}")
adata.uns["integration_benchmark"] = json.dumps(choice)
show(f"**Cell-cycle treatment: {variant}** ({v_rule}).\n\n**Integration: {method}** ({m_rule}). "
     f"`X_umap` = `{choice['umap']}`; latent space used downstream: `{rep}`.")
if not DEV:
    import re as _re
    y = DESIGN_YAML.read_text()
    y = _re.sub(r"(\n  integration_method: ).*", rf"\g<1>{method}                 # chapter 06 benchmark ({choice['date']}, {choice['object']})", y)
    y = _re.sub(r"(\n  vars_to_regress: ).*", rf"\g<1>{json.dumps(VARIANTS[variant])}   # chapter 06: cell-cycle variant '{variant}' ({choice['date']})", y)
    DESIGN_YAML.write_text(y)
fig, ax = plt.subplots(figsize=(8, 4.5))
for (n, v), d in hist.groupby(["model", "variant"]):
    ax.plot(d.epoch, d.elbo_train, label=f"{n} {v}", lw=1)
ax.set_xlabel("epoch"); ax.set_ylabel("ELBO (train)"); ax.legend(frameon=False, fontsize=7, ncol=2); ax.set_title("scVI / scANVI training", loc="left")
fig_show(fig, "scvi_training", f"Training curves of scVI (max {max_ep} epochs, early stopping) and scANVI per cell-cycle variant ({NOTE}).")
table_show(pd.DataFrame([dict(step=k, seconds=round(t, 1)) for k, t in timings.items()]), "integration_timings", "Run time per step (seconds).")

# %%
for c in [c for c in adata.obs.columns if c.startswith("cta_scanvi")]: 
    if adata.obs[c].dtype == object: adata.obs[c] = adata.obs[c].astype("category")
check_conventions(adata, strict=True)
sec = json.loads(adata.uns.get("sections_run", "[]")); adata.uns["sections_run"] = json.dumps(sec + ["06_integration_benchmark"])
save_latest(adata, design, ROOT, "geosketch" if use_gs else "full", "06_integration_benchmark.ipynb")
