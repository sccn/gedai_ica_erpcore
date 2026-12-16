#!/usr/bin/env bash
# The rerun of December 2026 (docs/decisions.md, December 11 and 13, 2026), on the compute server,
# in one tmux session:
#   tmux new -d -s gedai-revision "bash code/run_revision.sh 24 > $GEDAI_OUT/logs/revision.log 2>&1"
# Every outcome of the study is computed again from the epochs cut with EEGPrep, and the
# two arms are decoded with four more EEGNet seeds (post hoc). The cleaned recordings are
# not computed again: the MATLAB preprocessing did not change.
# Every step skips what is done, so the queue can be stopped and started again.
# Order: the epochs (EEGPrep), the artifact and ERP measures, the two arms with the
# planned seed, the two arms with seeds 109 to 112, the leakage test, then the controls
# and the native pipelines. Tables are collected after each decoding step.
# GEDAI_OUT is where the epochs and the outcome files go (default: the work folder).
# The machine is shared: same rule as code/run_queue.sh (6 threads kept free beyond
# what other users take, at most the number given).
set -uo pipefail
MAX=${1:-24}
REPO=$(cd "$(dirname "$0")/.." && pwd)
ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
export GEDAI_OUT=${GEDAI_OUT:-$ROOT}
PY=$ROOT/software/envs/m4d/bin/python          # decoders and statistics (Kessler et al.)
PYPREP=$ROOT/software/envs/eegprep/bin/python  # reading and epoching (EEGPrep)
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
ARMS="ica gedai"
CONTROLS="common eog removed_ica removed_gedai ica_native"
NATIVE="nativegedai nativeinput nativeeog removed_nativegedai"
EXPERIMENTS="ERN LRP MMN N170 N2pc N400 P3"
SEEDS="109 110 111 112"
cd "$REPO/code/python"
now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
step() { echo "REVISION_STEP $(now) $*"; }
quiet() { grep -v -E "^\[Parallel|Warning|warn|WARNING|run_backward"; }

# sets JOBS to the number of tasks the study may run side by side now
room() {
    local others
    while true; do
        others=$(ps -eo user:32,pcpu --no-headers | awk -v me="$(id -un)" '$1 != me { s += $2 } END { printf "%d", (s + 50) / 100 }')
        JOBS=$(( $(nproc --all) - 6 - others ))  # --all: plain nproc obeys OMP_NUM_THREADS
        [ "$JOBS" -gt "$MAX" ] && JOBS=$MAX
        [ "$JOBS" -ge 2 ] && return
        echo "REVISION_WAITING $(now) other users use $others threads"
        sleep 600
    done
}

# decode <seed> <versions...>: one experiment after the other, each with the room of the moment
decode() {
    local experiment seed=$1
    shift
    for experiment in $EXPERIMENTS; do
        room
        echo "REVISION_DECODING $(now) $GEDAI_VARIANT seed $seed $experiment, $JOBS tasks side by side"
        $PY run_decoding.py --jobs "$JOBS" --seed "$seed" --experiments "$experiment" --versions "$@" 2>&1 | quiet
    done
}

echo "REVISION_STARTED $(now), at most $MAX tasks side by side, outcomes in $GEDAI_OUT"

for variant in written noreference; do
    export GEDAI_VARIANT=$variant
    step "$variant: epochs with EEGPrep"
    room
    $PYPREP export_epochs.py --jobs "$JOBS" 2>&1 | quiet
    $PYPREP export_epochs.py --check
    step "$variant: artifact measures (EEGPrep environment) and ERP measures"
    $PYPREP run_artifacts.py --jobs "$JOBS" 2>&1 | quiet
    $PY run_erp.py --jobs "$JOBS" 2>&1 | quiet
done

for variant in written noreference; do
    export GEDAI_VARIANT=$variant
    step "$variant: decoding of the two arms, planned seed"
    decode 108 $ARMS
    $PY run_decoding.py --collect
done

for seed in $SEEDS; do
    for variant in written noreference; do
        export GEDAI_VARIANT=$variant
        step "$variant: decoding of the two arms, seed $seed (post hoc)"
        decode "$seed" $ARMS
        $PY run_decoding.py --collect
    done
done

export GEDAI_VARIANT=written
step "leakage test: decoding"
room
$PY run_leakage.py --jobs "$JOBS" 2>&1 | quiet
$PY run_leakage.py --collect

for variant in written noreference; do
    export GEDAI_VARIANT=$variant
    step "$variant: decoding of the controls and of the native pipelines"
    # the versions of the native GEDAI pipeline are computed once, with the first variant
    decode 108 $CONTROLS $NATIVE
    $PY run_decoding.py --collect
done
echo "REVISION_FINISHED $(now)"
