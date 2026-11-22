#!/usr/bin/env python3
"""make_mode_banner.py - write _mode_banner.html into both books (included at the top of every page via
include-before-body): states whether the reports were made in GEOSKETCH or FULL mode, with cell numbers from the
object manifest. Run before rendering (slurm/render_books.sh)."""
import json, yaml, pandas as pd
from pathlib import Path
V2 = Path(__file__).resolve().parent.parent; ROOT = V2.parents[2]
d = yaml.safe_load((ROOT / "scripts/IPF_integration/design/IPF578.design.yaml").read_text())
man = pd.read_csv(ROOT / d["objects"]["dir"] / "h5ad_md5_manifest.tsv", sep="\t")
n_full = int(man[man.which == "full"].n_cells.iloc[-1]); n_sk = int(man[man.which == "geosketch"].n_cells.iloc[-1])
import os
env = os.environ.get("IPF578_USE_GEOSKETCH", "")      # same priority as lib/ipf578.py geosketch_mode()
use = (env == "1") if env in ("0", "1") else bool(d["objects"].get("use_geosketch", True))
mode = "geosketch" if use else "full"
if mode == "geosketch":
    title = "Analysis mode: GEOSKETCH (review run)"
    text = (f"Chapters from <i>Integration benchmark</i> onwards and the DGE, cell-cell communication, differential abundance and MOFA analyses use the geometric "
            f"sketch of <b>{n_sk:,}</b> of {n_full:,} cells; data loading, QC, ambient RNA / doublet removal and normalisation used all "
            f"cells. Statistics on the sketch are a technical test. Geosketch over-samples rare cell states, so cell-type proportions, Milo neighbourhood abundance and the MOFA composition view do not reflect true composition. The full-data run follows after review.")
    col = "#FAE618"
else:
    title = "Analysis mode: FULL DATA"
    text = f"All chapters use the full object with <b>{n_full:,}</b> cells."
    col = "#B9E66E"
html = (f'<div class="report-mode-banner" style="border-left:6px solid {col};background:#FFFDE6;padding:0.6em 1em;'
        f'margin:0 0 1em 0;font-size:0.92em;"><b>{title}.</b> {text}</div>\n')
for b in ("01_main_analysis", "02_dge_analysis"):
    (V2 / b / "_mode_banner.html").write_text(html)
print(title, n_sk, n_full)
