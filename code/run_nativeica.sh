#!/usr/bin/env bash
# The post hoc arm "ICA + ICLabel without rejection of data" (docs/decisions.md,
# December 17, 2026), on the compute server, in one tmux session:
#   tmux new -d -s gedai-nativeica "GEDAI_OUT=/mnt/v1/arno/gedai_compare_claude/out bash code/run_nativeica.sh 24 > /mnt/v1/arno/project_gedai/logs/nativeica.log 2>&1"
# GEDAI_OUT must be the folder that holds the epochs and the result files of the native
# GEDAI pipeline (code/run_revision.sh): the new arm reads them and writes next to them,
# under new names. Nothing that exists is computed again or overwritten.
# Order: the pilot (sub-001, P3) with its checks, the cleaning of the 240 recordings
# (MATLAB), the epochs (EEGPrep), the quality table, the artifact and ERP measures, the
# decoding of the arm, its tables and statistics, then the control that decodes what the
# arm removed, and the tables again.
# Every step skips what is done, so the queue can be stopped and started again.
# Publish only after checking the results and model fits for that stage. On a
# rerun, never replace a table containing controls with a main-only table.
# MATLAB on the compute server has an online license: it starts only while the sign-in of the
# MathWorks account is valid. When MATLAB asks for the sign-in, the queue waits (line
# NATIVEICA_WAITING_MATLAB) and starts by itself once someone has signed in
# (`matlab -nodisplay` in a terminal on the compute server). It never answers the prompt.
# The machine is shared: 6 threads are kept free beyond what every other process takes,
# the other projects of the same user included (code/run_revision.sh counts the other
# users only), and at most the number given is used.
# Lines to look for in the log: NATIVEICA_STEP (progress), NATIVEICA_PILOT_PASSED,
# NATIVEICA_MAIN_DONE (tables of the arm pushed), NATIVEICA_STOPPED (a check failed,
# nothing more is computed), NATIVEICA_GIT_FAILED, and NATIVEICA_FINISHED at the end.
set -Eeuo pipefail

# the whole queue is one function, read by bash before it runs: a `git pull` that
# rewrites this file while the queue waits or computes cannot change what it does
main() {
    MAX=${1:-24}
    REPO=$(cd "$(dirname "$0")/.." && pwd)
    ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
    export GEDAI_OUT=${GEDAI_OUT:-$ROOT}
    export GEDAI_VARIANT=written
    PY=$ROOT/software/envs/m4d/bin/python          # decoders and statistics (Kessler et al.)
    PYPREP=$ROOT/software/envs/eegprep/bin/python  # reading and epoching (EEGPrep)
    export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
    EXPERIMENTS="ERN LRP MMN N170 N2pc N400 P3"
    PILOT_SUBJECT=sub-001
    PILOT_TASK=P3
    PILOT_EXPERIMENT=P3
    MATLAB_WAIT_DAYS=14
    cd "$REPO/code/python" || exit 1

    echo "NATIVEICA_STARTED $(now), commit $(git rev-parse --short HEAD), at most $MAX tasks side by side, outcomes in $GEDAI_OUT"
    if [ "$(ls "$GEDAI_OUT"/derivatives/epochs/sub-*/sub-*_nativeinput_epochs.npz 2>/dev/null | wc -l)" -ne 280 ]; then
        stop "the 280 epochs files of the filtered-only data are not in $GEDAI_OUT (set GEDAI_OUT)"
    fi

    step "checks of the code on the versions of the study (nothing written)"
    room
    $PYPREP run_nativeica.py --artifacts --parity --jobs "$JOBS" 2>&1 | quiet | tee "$ROOT/logs/nativeica_parity.txt"
    $PY run_nativeica.py --erp --stats --parity --jobs "$JOBS" 2>&1 | quiet | tee -a "$ROOT/logs/nativeica_parity.txt"
    # 240 recordings, 280 cases of two versions, 7 experiments of two decoders
    if ! grep -q "computed again: 240, of which not found in artifact_measures.csv: 0$" "$ROOT/logs/nativeica_parity.txt" \
        || ! grep -q "computed again: 560, of which not found in erp_measures.csv: 0$" "$ROOT/logs/nativeica_parity.txt" \
        || ! grep -q "computed again: 14, of which differ from stats_posthoc_paired.csv: 0$" "$ROOT/logs/nativeica_parity.txt" \
        || [ "$(grep -c "^failures: 0$" "$ROOT/logs/nativeica_parity.txt")" -ne 2 ]; then
        stop "the code does not give the rows of the study again"
    fi

    wait_for_matlab

    step "pilot: $PILOT_SUBJECT $PILOT_TASK end to end, with its checks"
    if [ ! -f "$ROOT/derivatives/$PILOT_SUBJECT/${PILOT_SUBJECT}_task-${PILOT_TASK}_desc-nativeica_qc.json" ]; then
        bash "$REPO/code/run_matlab.sh" "run_native_ica('$PILOT_SUBJECT', '$PILOT_TASK')" < /dev/null > "$ROOT/logs/nativeica_pilot_matlab.log" 2>&1
        tail -n 3 "$ROOT/logs/nativeica_pilot_matlab.log"
    fi
    $PYPREP export_epochs.py --only "$PILOT_SUBJECT" "$PILOT_EXPERIMENT" --group nativeica 2>&1 | quiet
    $PYPREP run_nativeica.py --pilot "$PILOT_SUBJECT" "$PILOT_EXPERIMENT" 2>&1 | quiet | tee "$ROOT/logs/nativeica_pilot.txt"
    grep -q "^NATIVEICA_PILOT_PASSED$" "$ROOT/logs/nativeica_pilot.txt" || stop "the pilot did not pass its checks"

    step "cleaning of the 240 recordings (MATLAB): ICA and ICLabel on the filtered-only data"
    room
    bash "$REPO/code/run_batch.sh" nativeica $(( (JOBS + 3) / 4 )) < /dev/null
    $PY run_nativeica.py --qc | tee "$ROOT/logs/qc_table_nativeica.txt"
    if ! grep -q "240 of 240 recordings with a quality file, 0 missing" "$ROOT/logs/qc_table_nativeica.txt" \
        || ! grep -q "failure files of the batch: 0" "$ROOT/logs/qc_table_nativeica.txt"; then
        stop "the cleaning is not complete or has failures"
    fi

    step "epochs with EEGPrep"
    room
    $PYPREP export_epochs.py --jobs "$JOBS" --group nativeica 2>&1 | quiet
    $PYPREP export_epochs.py --check | tee "$ROOT/logs/export_check_nativeica.txt"
    if [ "$(ls "$GEDAI_OUT"/derivatives/epochs/sub-*/sub-*_nativeica_epochs.npz 2>/dev/null | wc -l)" -ne 280 ] \
        || ! grep -q ", 0 missing, 0 failures" "$ROOT/logs/export_check_nativeica.txt"; then
        stop "the epochs are not complete or have failures"
    fi

    step "artifact measures (EEGPrep environment) and ERP measures"
    $PYPREP run_nativeica.py --artifacts --jobs "$JOBS" 2>&1 | quiet
    $PY run_nativeica.py --erp --jobs "$JOBS" 2>&1 | quiet

    step "decoding of the arm, planned seed"
    decode nativeica
    local scores="$REPO/results/tables/nativeica_decoding_scores.csv"
    if [ -f "$scores" ] && grep -q ',removed_nativeica,' "$scores"; then
        step "control table already present, publish once after checking both stages together"
    else
        report main "results: tables of ICA without rejection"
        echo "NATIVEICA_MAIN_DONE $(now)"
    fi

    step "control: decoding of what the arm removed"
    decode removed_nativeica
    report control "results: ICA without rejection, control"
    echo "NATIVEICA_FINISHED $(now)"
}

now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
step() { echo "NATIVEICA_STEP $(now) $*"; }
stop() { echo "NATIVEICA_STOPPED $(now): $*"; exit 1; }
quiet() { sed -E '/^\[Parallel|Warning|warn|WARNING|run_backward/d'; }

# sets JOBS to the number of tasks the queue may run side by side now. It is called
# between two steps, when the queue computes nothing: what runs outside its own session
# is the work of others.
room() {
    local others mine
    mine=$(ps -o sid= -p $$ | tr -d ' ')
    while true; do
        others=$(ps -eo sid,pcpu --no-headers | awk -v mine="$mine" '$1 != mine { s += $2 } END { printf "%d", (s + 50) / 100 }')
        JOBS=$(( $(nproc --all) - 6 - others ))  # --all: plain nproc obeys OMP_NUM_THREADS
        [ "$JOBS" -gt "$MAX" ] && JOBS=$MAX
        [ "$JOBS" -ge 2 ] && return
        echo "NATIVEICA_WAITING $(now) other work uses $others threads"
        sleep 600
    done
}

# MATLAB starts without asking anything: no input is ever given to it
matlab_starts() {
    timeout 300 /usr/local/bin/matlab -batch "disp('MATLAB_STARTS')" < /dev/null 2>&1 | grep "^MATLAB_STARTS$" >/dev/null
}

# waits until MATLAB starts. It is tried again when the file of the sign-in changes,
# and every three hours otherwise, for MATLAB_WAIT_DAYS days at most.
wait_for_matlab() {
    local store=$HOME/.matlab/credentials/default_store.xml stamp last_try started
    started=$(date +%s)
    while true; do
        stamp=$(stat -c %Y "$store" 2>/dev/null || echo 0)
        last_try=$(date +%s)
        if matlab_starts; then
            echo "NATIVEICA_MATLAB_READY $(now)"
            return
        fi
        echo "NATIVEICA_WAITING_MATLAB $(now) MATLAB asks for the sign-in of the MathWorks account: sign in once on the compute server (matlab -nodisplay), the queue then goes on by itself"
        while [ "$(stat -c %Y "$store" 2>/dev/null || echo 0)" = "$stamp" ] && [ $(( $(date +%s) - last_try )) -lt 10800 ]; do
            [ $(( $(date +%s) - started )) -gt $(( MATLAB_WAIT_DAYS * 86400 )) ] && stop "MATLAB did not start in $MATLAB_WAIT_DAYS days"
            sleep 120
        done
        sleep 60  # the sign-in may still be in progress when its file changes
    done
}

# decode <version>: one experiment after the other, each with the room of the moment
decode() {
    local experiment
    for experiment in $EXPERIMENTS; do
        room
        echo "NATIVEICA_DECODING $(now) $1 $experiment, $JOBS tasks side by side"
        $PY run_decoding.py --jobs "$JOBS" --experiments "$experiment" --versions "$1" 2>&1 | quiet
    done
}

# Do not call this function in an if or an &&/|| list: that disables errexit
# inside the function, including the pipelines that filter progress messages.
report() {
    local stage=$1
    step "collect, check and fit $stage"
    "$PY" run_nativeica.py --collect --stage "$stage"
    "$PY" check_nativeica.py --stage "$stage"
    room
    "$PY" run_nativeica.py --stats --stage "$stage" --jobs "$JOBS" 2>&1 | quiet
    "$PY" check_nativeica_models.py --stage "$stage"
    publish "$2"
}

# commit the new tables with their paths, and push them
publish() (
    trap 'echo "NATIVEICA_GIT_FAILED $(now): check the local commit and upstream branch in $REPO"; exit 1' ERR
    cd "$REPO"
    local files=(results/qc/recordings_nativeica.csv results/tables/nativeica_*.csv)
    local ahead tested
    git add -- "${files[@]}"
    if git diff --cached --quiet -- "${files[@]}"; then
        # A refused push leaves a clean working tree with one unpublished commit.
        ahead=$(git rev-list --count '@{upstream}..HEAD')
        if [ "$ahead" -eq 0 ]; then
            echo "NATIVEICA_GIT $(now) nothing new to commit"
            exit 0
        fi
        if [ "$ahead" -ne 1 ] || [ "$(git log -1 --format=%s)" != "$1" ]; then
            echo "NATIVEICA_GIT_FAILED $(now): unrelated commits pending in $REPO"
            exit 1
        fi
    else
        git commit -q -m "$1" -m "Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>" -- "${files[@]}"
    fi
    tested=$(git rev-parse HEAD)
    git pull -q --rebase --autostash
    git diff --quiet "$tested" HEAD -- results/qc results/tables
    git push -q
    echo "NATIVEICA_GIT $(now) pushed $(git rev-parse --short HEAD)"
)

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    trap 'stop "command failed on line $LINENO (exit $?)"' ERR
    main "$@"
fi
