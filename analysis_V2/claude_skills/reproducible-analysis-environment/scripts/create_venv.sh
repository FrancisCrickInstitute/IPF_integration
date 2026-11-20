#!/usr/bin/env bash
# create_venv.sh - run INSIDE the container (apptainer exec $CONTAINER_IMG bash scripts/create_venv.sh)
# Creates $PROJECT_VENV with the container's python 3.10, installs the Jupyter/rpy2 base set and registers
# the venv as a Jupyter kernel. Project packages are added later with pip and recorded in envs/venv.lock.
set -euo pipefail
: "${PROJECT_VENV:?source envs/env.\$USER.sh first}"
if [ ! -x "$PROJECT_VENV/bin/python" ]; then
  python3 -m venv "$PROJECT_VENV"
fi
source "$PROJECT_VENV/bin/activate"
python -m pip install --upgrade pip
python -m pip install ipykernel jupyter rpy2 anndata2ri nbconvert nbstripout
# typical single-cell stack (edit as needed): scanpy anndata geosketch scvi-tools ...
python -m ipykernel install --user --name "$(basename "$PROJECT_VENV")" \
       --display-name "$(basename "$PROJECT_VENV") (Python $(python -c 'import platform;print(platform.python_version())'))" \
       --env R_HOME /usr/local/lib/R
python --version; echo "venv ready: $PROJECT_VENV"
# unusual dependencies that pip cannot provide: conda inside the container (/opt/conda), e.g.
#   conda create -p "$PROJECT_VENV-conda" -c conda-forge -c bioconda <pkg>   (document it in envs/ENVIRONMENT.md)
