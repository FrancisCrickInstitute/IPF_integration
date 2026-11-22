---
name: general-setup-folder-structure-and-project-directory
description: Set up and check the folder structure of an analysis project (project 578 scRNA-seq IPF integration and similar BABS projects) - ask for the project folder on first use, confirm it exists (offer to create it), create the default sub-folders envs, workdir, html_local, data and scripts, create the optional folders presentations, GEO-upload and article-draft only on demand, keep large files out of scripts/ (GitHub repositories), and locate the project root from code without absolute paths. Use at the start of work in a project, when a folder is missing, when deciding where a file belongs, or before committing to a repo under scripts/.
---

# Set up the folder structure and project directory

Self-contained sub-skill. Everything it needs is in this folder:
- `scripts/project_setup.py`: check, create and add folders, find the project root (Python standard library only);
- `scripts/project_root.R`: R function that finds the project root.
Repo copy: `<project>/scripts/IPF_integration/analysis_V2/claude_skills/general-setup-folder-structure-and-project-directory/`.

## 1. First run in a project: ask for the project folder

The project folder is "known" when a marker file **`.project_structure.json`** exists in it, i.e. `python
scripts/project_setup.py root` finds it from the working directory. If it is not known:
1. **Ask the user for the project folder** (`ask_user`). For project 578 the answer is
   `/nemo/stp/babs/working/boeings/projects/yunemvam/brintha.selvarajah/578_scRNAseq_IPF_integration_GSE136831_GSE136831_GSE128033`.
   Offer it as the recommended option.
2. Check that the folder exists. **If it does not, offer to create it** (ask; never create it silently), then use
   `create --create-root`.
3. Run `python scripts/project_setup.py check <project>` and show the result.
4. **Dry run, then create:** `create <project> --dry-run` lists what would be made. After the user agrees,
   `create <project>` makes the missing default folders (group-writable, setgid) and writes the marker.
Existing folders and files are never moved, renamed or deleted. Unknown folders (for example `basedata/`, `FASTQ_files/`,
`outputs/` in project 578) are reported and left alone.

## 2. Folders

Default: created by `create`.

| folder | purpose |
|---|---|
| `envs/` | information about analysis environments, if applicable (container definitions, lock files such as `renv.lock` / `venv.lock`, per-user environment files) |
| `workdir/` | scratch directory for analyses (intermediate objects, caches, large working files) |
| `html_local/` | HTML reports **and every file they link to** (figures, pdfs, tables), organised so the folder can be copied to a web server as is (relative links only) |
| `data/` | large data files, in sub-folders where appropriate (for example `data/GSE136831/`, `data/GSE128033/`) |
| `scripts/` | analysis code: **one or more GitHub repositories** as sub-folders (project 578: `scripts/IPF_integration/`). **No large files** here, to stay within GitHub size limits |

Optional: **not created by default**. Create one only when needed (`add <project> <name>`):

| folder | when |
|---|---|
| `presentations/` | when the first PowerPoint presentation is made |
| `GEO-upload/` | for GEO data transfers, on request |
| `article-draft/` | for article drafts, on request |

## 3. Where files go

- Raw/processed input data, downloads (GEO matrices, h5ad/rds inputs) go in `data/`.
- Intermediate results, checkpoints and caches go in `workdir/`.
- Rendered reports plus linked figure/table files go in `html_local/`.
- Code, notebooks, Quarto sources, small config/design tables and skills go in a repo under `scripts/`.
- Environment records go in `envs/`.
- **Large-file rule for `scripts/`:** nothing above 50 MB (GitHub warns at 50 MB and rejects > 100 MB). Data, objects,
  figures and rendered HTML never go under `scripts/`. `check` lists offending files. Move them to `data/` or `workdir/`
  and add patterns to the repo's `.gitignore` (h5ad, rds, loom, RData, large csv/tsv, `_book/`, `_freeze/`).

## 4. Paths in code

Never write user-specific absolute paths into scripts. Find the root at run time:

```python
from pathlib import Path
def project_root(start=None, marker=".project_structure.json"):
    p = Path(start or Path.cwd()).resolve()
    for q in [p, *p.parents]:
        if (q / marker).exists():
            return q
    raise FileNotFoundError(f"{marker} not found above {p}")
ROOT = project_root()
DATA, WORK, HTML, ENVS = ROOT / "data", ROOT / "workdir", ROOT / "html_local", ROOT / "envs"
```
R: `source("<skill>/scripts/project_root.R"); ROOT <- project_root()` (or paste the function into the notebook).

## 5. Checklist

- [ ] Project folder asked for on first use, its existence confirmed (creation offered if missing).
- [ ] `envs/`, `workdir/`, `html_local/`, `data/`, `scripts/` present; marker `.project_structure.json` written.
- [ ] Optional folders only when needed.
- [ ] `check` shows no large files under `scripts/`.
- [ ] Code finds the root via the marker; no absolute paths.
