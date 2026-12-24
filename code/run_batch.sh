#!/usr/bin/env bash
# Run one step of the study on the 240 recordings, on the compute server, with several MATLAB
# processes side by side (code/matlab/run_batch.m). Start it inside tmux:
#   tmux new -d -s gedai-native "bash code/run_batch.sh native 3"
# Steps: controlled (common stream and both arms), native (native GEDAI pipeline),
# nativeica (ICA and ICLabel without rejection of data, post hoc, after native: no pool,
# so each process uses 4 threads),
# loss (channels, data and events removed, for three channel thresholds),
# lossnoref (the same count without the average reference before clean_rawdata),
# leakage (sealed versions of both arms on the 40 N170 recordings, after controlled).
# A recording whose output exists is skipped: to redo a step, remove its outputs first.
# The second controlled analysis (no reference before clean_rawdata) is the same step
# with another variant:  GEDAI_VARIANT=noreference bash code/run_batch.sh controlled 4
# Each process uses up to 4 threads, and 4 pool workers during GEDAI. The machine is
# shared: check uptime first and leave about eight of the 32 cores free.
set -uo pipefail
[ $# -eq 2 ] || { echo "usage: $0 <controlled|native|nativeica|loss|lossnoref|leakage> <number of processes>" >&2; exit 2; }
STEP=$1
N=$2
REPO=$(cd "$(dirname "$0")/.." && pwd)
ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
VARIANT=${GEDAI_VARIANT:-written}
export GEDAI_VARIANT=$VARIANT
NAME=$STEP
[ "$VARIANT" = written ] || NAME=${STEP}_${VARIANT}
mkdir -p "$ROOT/logs"
echo "BATCH_STARTED $STEP ($VARIANT) with $N processes, $(date -u +%Y-%m-%dT%H:%M:%SZ), commit $(git -C "$REPO" rev-parse --short HEAD)"
pids=()
logs=()
for i in $(seq 1 "$N"); do
    log="$ROOT/logs/batch_${NAME}_${i}of${N}.log"
    bash "$REPO/code/run_matlab.sh" "run_batch('$STEP', $i, $N)" > "$log" 2>&1 &
    pids+=("$!")
    logs+=("$log")
done
# A bare wait loses the workers' exit codes. MATLAB also catches individual
# recording errors, so check its final count even when the worker exited zero.
failed=0
for pid in "${pids[@]}"; do
    wait "$pid" || failed=1
done
for log in "${logs[@]}"; do
    grep -E "^RUN_BATCH_(DONE|FAILED)" "$log"
    grep -Eq "^RUN_BATCH_DONE .* 0 failed$" "$log" || failed=1
done
if [ "$failed" -ne 0 ]; then
    echo "BATCH_FAILED $STEP ($VARIANT)" >&2
    exit 1
fi
echo "BATCH_FINISHED $STEP ($VARIANT) $(date -u +%Y-%m-%dT%H:%M:%SZ)"
