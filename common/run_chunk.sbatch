#!/bin/bash
# One SLURM array task: CellProfiler on CHUNK consecutive rows (fields) of one LoadData CSV.
# Submitted by common/submit.sh, which sets the array size, log path and job name.
#   args: <pipeline.cppipe> <loaddata.csv> <run dir> <chunk>
# Writes <run dir>/chunk_NNN/ (CellProfiler CSVs, masks/) and chunk_NNN/DONE on success.
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
set -euo pipefail
PIPE=$1; LD=$2; RUN=$3; CHUNK=$4
source "$REPO_DIR/config.sh"
N=$(( $(wc -l < "$LD") - 1 ))
FIRST=$(( SLURM_ARRAY_TASK_ID * CHUNK + 1 )); LAST=$(( FIRST + CHUNK - 1 )); (( LAST > N )) && LAST=$N
OUT=$RUN/chunk_$(printf %03d "$SLURM_ARRAY_TASK_ID")
mkdir -p "$OUT"
source "$CONDA_SH"
conda activate "$CONDA_ENV"
export JAVA_TOOL_OPTIONS="-Xmx2g"
START=$(date +%s)
cellprofiler -c -r -p "$PIPE" --data-file="$LD" -o "$OUT" -f "$FIRST" -l "$LAST" -L WARNING
test -s "$OUT/Image.csv" && echo "done rows $FIRST-$LAST in $(( $(date +%s) - START )) s" > "$OUT/DONE"
cat "$OUT/DONE"
