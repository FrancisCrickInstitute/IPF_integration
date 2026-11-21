#!/usr/bin/env python3
"""build_notebooks.py - build the chapter notebooks (<book>/*.ipynb) from the percent-format sources in
notebook_sources/<book>/*.py (readable diffs; the .ipynb are the Quarto chapters and the parallel notebook series).

Source format:  first lines  '# title: <chapter title>'  then cells separated by  '# %%' (code),
'# %% [markdown]' (markdown; lines start with '# ') or '# %% [raw]'.  The placeholder line '#@@IPF578_LIB@@'
inside a code cell is replaced by the content of ../lib/ipf578.py (chapter 01 shows the helper code in the report).
Every notebook gets, in this order: front matter (raw), the intro markdown, the UNCHANGED set-up cells 1-3 and the renv
cell of tools/analysis_template.ipynb (environment check, rpy2 start, R session check, renv::restore), the
template's project-path cell, then the import of the project helpers, the body, and the environment-record cells.
Usage:  python tools/build_notebooks.py [book ...]
"""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; V2 = HERE.parent
KERNEL = {"name": "ipf578_single_cell_venv_310", "display_name": "ipf578_single_cell_venv_310 (Python 3.10)", "language": "python"}
TPL = json.load(open(HERE / "analysis_template.ipynb"))["cells"]
def src(c): return "".join(c["source"])
setup_cells = [c for c in TPL if c["cell_type"] == "code"]
ENV_CHECK, RPY2, RCHECK, RENV, PATHS = setup_cells[0], setup_cells[1], setup_cells[2], setup_cells[3], setup_cells[4]
ENV_TAIL = setup_cells[-2:]                                   # pip freeze + sessionInfo/renv::status
RENV_LOAD = "%%R\n# activate this book's renv library (renv.lock in the book folder) for the R cells of this notebook\nrenv::load(getwd())\ncat('renv project:', renv::project(), '\\n')\n"
LIB_IMPORT = ("# ── 5 · Project helpers (full source shown in chapter 01 'Design, samples and patient metadata') ──\n"
              "sys.path.insert(0, str(Path.cwd().parent / 'lib'))\nfrom ipf578 import *\n")

def cell(kind, text, tags=None):
    c = {"cell_type": kind, "metadata": {}, "source": text.splitlines(keepends=True)}
    if kind == "code": c.update(execution_count=None, outputs=[])
    if tags: c["metadata"]["tags"] = tags
    return c

def parse(path):
    lines = Path(path).read_text().splitlines()
    title = lines[0].split(":", 1)[1].strip(); body = "\n".join(lines[1:])
    cells = []
    for chunk in re.split(r"^# %%", body, flags=re.M)[1:]:
        head, _, rest = chunk.partition("\n")
        if "[markdown]" in head:
            cells.append(cell("markdown", "\n".join(re.sub(r"^# ?", "", l) for l in rest.strip("\n").splitlines())))
        elif "[raw]" in head:
            cells.append(cell("raw", rest.strip("\n")))
        else:
            t = rest.strip("\n")
            if "#@@IPF578_LIB@@" in t:
                t = t.replace("#@@IPF578_LIB@@", (V2 / "lib" / "ipf578.py").read_text().rstrip("\n"))
            if t: cells.append(cell("code", t))
    return title, cells

def build(book):
    out = []
    for p in sorted((V2 / "notebook_sources" / book).glob("*.py")):
        title, body = parse(p)
        fm = f"---\ntitle: \"{title}\"\nformat:\n  html:\n    output-ext: htm\n---"
        intro = body.pop(0) if body and body[0]["cell_type"] == "markdown" else cell("markdown", "")
        cells = [cell("raw", fm), intro, cell("markdown", "## Set-up"), dict(ENV_CHECK, outputs=[], execution_count=None),
                 dict(RPY2, outputs=[], execution_count=None), dict(RCHECK, outputs=[], execution_count=None),
                 dict(RENV, outputs=[], execution_count=None), cell("code", RENV_LOAD),
                 dict(PATHS, outputs=[], execution_count=None), cell("code", LIB_IMPORT)] + body + \
                [cell("markdown", "## Environment record")] + [dict(c, outputs=[], execution_count=None) for c in ENV_TAIL]
        nb = {"cells": cells, "metadata": {"kernelspec": KERNEL, "language_info": {"name": "python"}},
              "nbformat": 4, "nbformat_minor": 5}
        for i, c in enumerate(nb["cells"]): c["id"] = f"c{i:03d}"
        dst = V2 / book / (p.stem + ".ipynb")
        if dst.exists():   # keep executed outputs when the code is unchanged (only rewrite changed notebooks)
            old = json.loads(dst.read_text())
            sig = lambda n: [(c["cell_type"], "".join(c["source"]) if isinstance(c["source"], list) else c["source"]) for c in n["cells"]]
            if sig(old) == sig(nb):
                continue
        dst.write_text(json.dumps(nb, indent=1) + "\n"); out.append(dst.name)
    print(book, "rewritten:", out)

if __name__ == "__main__":
    for b in (sys.argv[1:] or ["01_main_analysis", "02_dge_analysis"]): build(b)
