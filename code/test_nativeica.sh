#!/usr/bin/env bash
# Regression tests for the all-trials comparison, using the completed study.
# No fitting of EEGNet, changes to the source results, MATLAB or Git writes.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
export GEDAI_ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai} GEDAI_VARIANT=written
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
py="$GEDAI_ROOT/software/envs/m4d/bin/python"
archive=${GEDAI_OUT:-$GEDAI_ROOT}/derivatives
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"

# A separate shell preserves the queue's errexit behavior. Simulate a command
# failure, never a measurement. Record each attempted publication locally.
for stage in main control; do
    for fault in none collect data stats models; do
        rc=0
        bash -c '
            source "$1/code/run_nativeica.sh"
            room() { JOBS=1; }
            publish() { echo published; }
            probe() {
                case "$*" in
                    run_nativeica.py*--collect*) step=collect ;;
                    check_nativeica.py*) step=data ;;
                    run_nativeica.py*--stats*) step=stats ;;
                    check_nativeica_models.py*) step=models ;;
                    *) exit 2 ;;
                esac
                echo "$step $*"
                if [ "$step" = "$fault" ]; then return 17; fi
            }
            PY=probe
            fault=$3
            report "$2" test
        ' test "$repo" "$stage" "$fault" > queue.log || rc=$?
        if [ "$fault" = none ]; then
            test "$rc" = 0
            grep -q '^published$' queue.log
            test "$(grep -c -- "--stage $stage" queue.log)" = 4
        else
            test "$rc" = 17
            grep -q "^$fault " queue.log
            if grep -q '^published$' queue.log; then exit 1; fi
        fi
    done
done
echo "Both publication stages stopped on each injected error"

# Copy only code, tables and small result files. The epochs are read in place.
export GEDAI_OUT="$work/out"
dir="$GEDAI_OUT/derivatives/outcomes/decoding"
mkdir -p "$dir" code results
cp -R "$repo/code/python" code/
cp -R "$repo/results/tables" "$repo/results/qc" results/
cp "$archive"/outcomes/decoding/sub-*_native{input,ica,gedai}.json "$dir/"
cd code/python
reject() {
    local message=$1
    shift
    if "$py" "$@" >"$work/error.log" 2>&1; then
        echo "Unexpected success: $*" >&2
        exit 1
    fi
    grep -Fq "$message" "$work/error.log" || { cat "$work/error.log"; exit 1; }
}

# Withhold the epochs. A retry after restoring them must save the exclusion.
casefile="$dir/sub-005_ERN_nativeica"
mv "$casefile.json" "$work/excluded.json"
retry=(run_decoding.py --subjects sub-005 --experiments ERN --versions nativeica)
reject FileNotFoundError "${retry[@]}"
test -s "$casefile.failed.txt"
reject sub-005_ERN_nativeica.failed.txt run_nativeica.py --collect
cmp ../../results/tables/nativeica_decoding_scores.csv "$repo/results/tables/nativeica_decoding_scores.csv"
ln -s "$archive/epochs" "$GEDAI_OUT/derivatives/epochs"
"$py" "${retry[@]}"
test ! -e "$casefile.failed.txt"
grep -q 'fewer than 10 trials in a class' "$casefile.json"

# Remove the JSON alone and then just the CSV row. Neither loss may pass.
for version in removed_nativegedai removed_nativeica; do
    name="sub-001_P3_${version}.json"
    mv "$dir/$name" "$work/$name"
    reject "$name" check_nativeica.py
    mv "$work/$name" "$dir/$name"
    file=decoding_scores.csv
    if [ "$version" = removed_nativeica ]; then file=nativeica_decoding_scores.csv; fi
    sed "/^sub-001,P3,native,$version,/d" "$repo/results/tables/$file" > "../../results/tables/$file"
    reject "('sub-001', 'P3', '$version')" check_nativeica.py
    cp "$repo/results/tables/$file" "../../results/tables/$file"
done
"$py" check_nativeica.py
"$py" check_nativeica_models.py
echo NATIVEICA_TESTS_PASSED
