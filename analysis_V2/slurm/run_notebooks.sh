#!/usr/bin/env bash
#SBATCH --job-name=ipf578_nb
#SBATCH --partition=ncpu
#SBATCH --account=u_babs
#SBATCH --time=24:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=256G
#SBATCH --output=slurm/logs/%x.%j.out
#SBATCH --error=slurm/logs/%x.%j.err
# Execute chapter notebooks IN PLACE (outputs stored in the .ipynb; Quarto renders them later without re-executing).
#   sbatch --export=ALL,BOOK=01_main_analysis,NOTEBOOKS="03_load_qc 04_ambient_doublets",IPF578_DEV=0 slurm/run_notebooks.sh
set -euo pipefail
. "${SLURM_SUBMIT_DIR}/slurm/lib/preamble.sh"
BOOK=${BOOK:?set BOOK}; NOTEBOOKS=${NOTEBOOKS:?set NOTEBOOKS}
export IPF578_DEV=${IPF578_DEV:-0}
export SINGULARITYENV_PROJECT_VENV=$VENV SINGULARITYENV_IPF578_DEV=$IPF578_DEV
export CELLTYPIST_FOLDER=$PROJECT_DIR/workdir/analysis_V2_cache/celltypist_models; export SINGULARITYENV_CELLTYPIST_FOLDER=$CELLTYPIST_FOLDER
echo "== $(hostname) cpus=${SLURM_CPUS_PER_TASK} book=$BOOK dev=$IPF578_DEV notebooks: $NOTEBOOKS"
for nb in $NOTEBOOKS; do
  t0=$SECONDS; echo "== $(date +%T) start $nb"
  $SING bash -c "source $VENV/bin/activate && cd $MOD/$BOOK && jupyter nbconvert --to notebook --execute --inplace \
      --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=ipf578_single_cell_venv_310 $nb.ipynb"
  echo "== $(date +%T) done $nb in $(( (SECONDS - t0) / 60 )) min"
done
echo NOTEBOOKS_OK
