#!/usr/bin/env bash
# Phase 2 (issue 3). Check that the raw data on the compute server is complete: 40 participants
# times six recordings, each with its five files, and write env/data_check.txt.
# Run on the compute server only:  bash code/check_data.sh
set -euo pipefail
ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
DS=$ROOT/data/nm000132
REPO=$(cd "$(dirname "$0")/.." && pwd)
OUT=$REPO/env/data_check.txt
TASKS="flankers MMN N170 N2pc N400 P3"
missing=0
{
    echo "raw data check, $(date -u +%Y-%m-%dT%H:%M:%SZ) on $(hostname)"
    echo "dataset: $DS, commit $(git -C "$DS" rev-parse HEAD)"
    echo "participants: $(ls -d "$DS"/sub-* | wc -l)"
    for task in $TASKS; do
        n=0
        for i in $(seq -f "%03g" 1 40); do
            base=$DS/sub-$i/eeg/sub-${i}_task-${task}
            ok=1
            for suffix in _eeg.set _eeg.fdt _eeg.json _events.tsv _channels.tsv; do
                # -s follows the git-annex link: the file must exist and not be empty
                [ -s "$base$suffix" ] || { echo "MISSING $base$suffix"; ok=0; missing=$((missing + 1)); }
            done
            n=$((n + ok))
        done
        size=$(du -cLb "$DS"/sub-*/eeg/*task-${task}_eeg.fdt | tail -1 | cut -f1)
        echo "task $task: $n of 40 recordings complete, data files $((size / 1024 / 1024)) MB"
    done
    echo "recordings (.set): $(ls "$DS"/sub-*/eeg/*_eeg.set | wc -l) (expected 240)"
    echo "missing files: $missing"
} > "$OUT"
cat "$OUT"
[ $missing = 0 ] || exit 1
