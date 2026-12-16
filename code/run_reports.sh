#!/usr/bin/env bash
# Tables, statistics and figures from the results that are on disk, on the compute server:
#   bash code/run_reports.sh 24 > /mnt/v1/arno/project_gedai/logs/reports.log 2>&1
# Nothing is decoded here, and the epochs files of export_epochs.py must exist. For each variant whose decoding exists: the ERP table, the
# decoding tables (collect), the statistics with the time courses (the slow part, about
# ten minutes with 24 tasks side by side) and the summary table. Then the leakage table
# and the figures, and last the numbers and tables of the paper (paper/numbers.tex,
# paper/tables/). Run it after code/run_queue.sh, or again after a change of the
# statistics or of the figures.
set -uo pipefail
JOBS=${1:-8}
REPO=$(cd "$(dirname "$0")/.." && pwd)
ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
export GEDAI_OUT=${GEDAI_OUT:-$ROOT}  # where the epochs and the outcome files are (code/run_revision.sh)
PY=$ROOT/software/envs/m4d/bin/python
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd "$REPO/code/python"
quiet() { grep -v -E "^\[Parallel|Warning|warn"; }
echo "REPORTS_STARTED $(date -u +%Y-%m-%dT%H:%M:%SZ), commit $(git rev-parse --short HEAD 2> /dev/null)"
GEDAI_VARIANT=written $PY run_leakage.py --collect
for variant in written noreference; do
    export GEDAI_VARIANT=$variant
    suffix=""; [ "$variant" = written ] || suffix="_$variant"
    if ! ls "$GEDAI_OUT/derivatives$suffix/outcomes/decoding/"*.json > /dev/null 2>&1; then
        echo "REPORTS_VARIANT_LEFT_OUT $variant: no decoding result"
        continue
    fi
    echo "REPORTS_VARIANT $variant"
    $PY run_erp.py --jobs "$JOBS" 2>&1 | quiet
    $PY run_decoding.py --collect
    $PY group_stats.py --jobs "$JOBS" 2>&1 | quiet
    # post hoc comparisons added after the review of the paper (docs/decisions.md, December 2, 2026)
    $PY posthoc_review.py 2>&1 | quiet
    # post hoc: paired tables with the margin and the EEGNet seeds (docs/decisions.md, December 11, 2026)
    $PY paired_revision.py 2>&1 | quiet
    $PY make_tables.py 2>&1 | quiet
done
$PY make_figures.py 2>&1 | quiet
$PY make_paper_numbers.py 2>&1 | quiet
echo "REPORTS_FINISHED $(date -u +%Y-%m-%dT%H:%M:%SZ)"
