#!/bin/bash
# Stage one week's images for CellProfiler on a compute node (reads ~100k TIFFs; ~1 h on 16 CPUs).
#   sbatch --output=staged/week09/stage_%j.out cdkn1a_knockout/scripts/stage_week.sbatch <acquisition dir> <week> <out dir>
# Run sbatch from the repo root, so the config and the script are found.
#SBATCH --job-name=cp_stage
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
set -euo pipefail
source ./config.sh
source "$CONDA_SH"
conda activate "$CONDA_ENV"
python -u cdkn1a_knockout/scripts/stage_inputs.py --acquisition-dir "$1" --week "$2" --out "$3" --workers "${SLURM_CPUS_PER_TASK:-1}"
