#!/usr/bin/env bash
#SBATCH --job-name=ipf578_commit
#SBATCH --partition=ncpu
#SBATCH --account=u_babs
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --output=slurm/logs/%x.%j.out
#SBATCH --error=slurm/logs/%x.%j.err
# Record the environment (envs/) and commit ONLY the analysis_V2 code and the V2 design files (notebooks stripped by
# nbstripout). Other staged changes in the repository are left untouched (pathspec commit). No push.
set -euo pipefail
. "${SLURM_SUBMIT_DIR}/slurm/lib/preamble.sh"
SK=/nemo/stp/babs/working/boeings/claude/claude-science-data/orgs/b0af5df2-c073-4f2b-af44-5b5fababa3bb/skills/reproducible-analysis-environment/scripts
REPO=$PROJECT_DIR/scripts/IPF_integration
export SINGULARITYENV_PROJECT_VENV=$VENV
$SING bash -c "export PROJECT_VENV=$VENV; bash $SK/setup_nbstripout.sh $REPO"
$SING bash -c "export PROJECT_VENV=$VENV; source $PROJECT_DIR/envs/env.boeings.sh; bash $SK/document_env.sh $PROJECT_DIR" || echo "document_env had warnings"
PATHS="analysis_V2 .gitattributes design/IPF578.design.yaml design/IPF578.samples.csv design/sample.name.and.group.colors.csv design/author_label_harmonisation.csv"
$SING bash -c "cd $REPO && git add $PATHS && git commit -m 'analysis_V2: scanpy re-analysis (QC, DecontX, scDblFinder, integration + cell-cycle benchmark, scANVI annotation, glmGamPoi DGE), Quarto books, notebooks, design V2' -- $PATHS && git log --oneline -1 && git status --short | head -20"
echo COMMIT_DONE
