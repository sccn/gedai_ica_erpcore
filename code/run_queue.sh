#!/usr/bin/env bash
# The outcome computations of the study in their order, on the compute server, in one tmux session:
#   tmux new -d -s gedai-queue "bash code/run_queue.sh 24 > /mnt/v1/arno/project_gedai/logs/queue.log 2>&1"
# It needs the preprocessing of both variants (code/run_batch.sh controlled, with and
# without GEDAI_VARIANT=noreference) and of the native GEDAI pipeline (run_batch.sh native).
# Every step skips what is done, so the queue can be stopped and started again.
# Order: the sealed cleaning of the leakage test first (the last MATLAB step), then
# code/run_revision.sh: the epochs cut with EEGPrep, what the primary comparison needs
# (the decoding of the two arms, in both variants), then the controls and the native
# pipelines. The decoding runs one thread per task, as m4d.
# The machine is shared: before each step the queue counts the threads that other
# users are using, keeps 6 more free, and takes what is left, up to the number given
# (24 by default). It waits when fewer than 2 are left.
set -uo pipefail
MAX=${1:-24}
REPO=$(cd "$(dirname "$0")/.." && pwd)
ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
PY=$ROOT/software/envs/m4d/bin/python
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd "$REPO/code/python"
now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
step() { echo "QUEUE_STEP $(now) $*"; }
quiet() { grep -v -E "^\[Parallel|Warning|warn"; }

# sets JOBS to the number of tasks the study may run side by side now
room() {
    local others
    while true; do
        others=$(ps -eo user:32,pcpu --no-headers | awk -v me="$(id -un)" '$1 != me { s += $2 } END { printf "%d", (s + 50) / 100 }')
        JOBS=$(( $(nproc --all) - 6 - others ))  # --all: plain nproc obeys OMP_NUM_THREADS
        [ "$JOBS" -gt "$MAX" ] && JOBS=$MAX
        [ "$JOBS" -ge 2 ] && return
        echo "QUEUE_WAITING $(now) other users use $others threads"
        sleep 600
    done
}

echo "QUEUE_STARTED $(now), commit $(git rev-parse --short HEAD), at most $MAX tasks side by side"

# a variant enters only when its preprocessing is complete and without failure
VARIANTS=""
for variant in written noreference; do
    step "$variant: check of the preprocessing"
    GEDAI_VARIANT=$variant $PY qc_table.py controlled > "$ROOT/logs/qc_table_$variant.txt" 2>&1
    cat "$ROOT/logs/qc_table_$variant.txt"
    if grep -q "240 of 240 recordings with a quality file, 0 problems" "$ROOT/logs/qc_table_$variant.txt" \
        && grep -q "failure files of the batch: 0" "$ROOT/logs/qc_table_$variant.txt"; then
        VARIANTS="$VARIANTS $variant"
    else
        echo "QUEUE_VARIANT_LEFT_OUT $variant: its preprocessing is not complete"
    fi
done

step "leakage test: sealed cleaning of the N170 recordings (MATLAB), pipeline as written"
if [ "$(ls "$ROOT"/derivatives/leakage/sub-*/*_leakage_qc.json 2>/dev/null | wc -l)" -eq 40 ]; then
    echo "already done for the 40 recordings"
else
    room
    GEDAI_VARIANT=written bash "$REPO/code/run_batch.sh" leakage $(( (JOBS + 3) / 4 ))
fi

# From here on the outcomes are computed from the epochs cut with EEGPrep, by
# code/run_revision.sh (docs/decisions.md, December 11, 2026): epochs, artifact and
# ERP measures, decoding of the two arms (planned seed, then seeds 109 to 112), leakage
# test, controls and native pipelines. It takes both variants.
if [ "$(echo $VARIANTS | wc -w)" -ne 2 ]; then
    echo "QUEUE_STOPPED $(now): the preprocessing of a variant is not complete"
    exit 1
fi
step "outcomes: code/run_revision.sh"
bash "$REPO/code/run_revision.sh" "$MAX"
echo "QUEUE_FINISHED $(now)"
