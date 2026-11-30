#!/bin/bash
# Run a CellProfiler pipeline on one or more LoadData CSVs as SLURM arrays.
# One array per CSV, CHUNK fields per task. Arrays run one after another (afterany) and each runs at most
# MAXRUN tasks at once, so the whole submission never holds more than MAXRUN cluster jobs.
#
#   bash common/submit.sh <pipeline.cppipe> <output dir> <loaddata.csv> [more loaddata.csv ...]
#   CHUNK=8 MAXRUN=5 bash common/submit.sh ...        (defaults: CHUNK=24, MAXRUN=5)
#
# Output: <output dir>/<csv name without .csv>/chunk_NNN/ ; logs in <output dir>/logs/
# Then: python common/merge_chunks.py <output dir>/<csv name>
set -euo pipefail
REPO_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
if [[ ! -f "$REPO_DIR/config.sh" ]]; then
  echo "Missing $REPO_DIR/config.sh. Run: cp config.example.sh config.sh, then edit it." >&2; exit 1
fi
source "$REPO_DIR/config.sh"
if [[ $# -lt 3 ]]; then
  sed -n '2,10p' "$0" >&2; exit 1
fi
PIPE=$(realpath "$1"); OUTDIR=$(realpath -m "$2"); shift 2
CHUNK=${CHUNK:-24}; MAXRUN=${MAXRUN:-5}
mkdir -p "$OUTDIR/logs"
PREV=""
for LD in "$@"; do
  LD=$(realpath "$LD"); NAME=$(basename "$LD" .csv)
  N=$(( $(wc -l < "$LD") - 1 )); T=$(( (N + CHUNK - 1) / CHUNK ))
  DEP=${PREV:+--dependency=afterany:$PREV}
  # shellcheck disable=SC2086
  j=$(sbatch --parsable $DEP $SBATCH_EXTRA --export=ALL,REPO_DIR="$REPO_DIR" \
        --job-name="cp_$NAME" --array=0-$((T - 1))%$MAXRUN \
        --output="$OUTDIR/logs/%x_%A_%a.out" \
        "$REPO_DIR/common/run_chunk.sbatch" "$PIPE" "$LD" "$OUTDIR/$NAME" "$CHUNK")
  echo "$NAME: $N fields, $T tasks, job $j"
  PREV=$j
done
