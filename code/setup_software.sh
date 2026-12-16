#!/usr/bin/env bash
# Phase 2 (issue 3). Check, or install when absent, the software of the study on the compute server
# at the commits of docs/parameters.md section 1, and write env/software_versions.txt.
# Run on the compute server only:  bash code/setup_software.sh
# An existing clone at another commit is an error: it is never moved silently.
set -euo pipefail
ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
SW=$ROOT/software
REPO=$(cd "$(dirname "$0")/.." && pwd)
OUT=$REPO/env/software_versions.txt
mkdir -p "$SW" "$REPO/env"

# name|url|commit
PINS="eeglab|https://github.com/sccn/eeglab.git|16cc13212f189403fea4f49f41635027a2327259
GEDAI-master|https://github.com/neurotuning/GEDAI-master.git|ebe71d67347b078004903a6ccee0b8df54bb2043
gedai-python|https://github.com/neurotuning/gedai.git|ab0e0727aa218064803ea26e0cb98b5243a6f519
m4d|https://github.com/kesslerr/m4d.git|c1afce437a912a8c4381da2b6e888be2c2407277
picard|https://github.com/pierreablin/picard.git|24a9523d1935edbf65b265ee3e513b0481437e60"
# plugins of EEGLAB (git submodules): path|commit
SUBPINS="plugins/clean_rawdata|85eab7d22f00f1ed36392c96eb0774752d62bd11
plugins/firfilt|ff8227f85816364e5cd26d9d22665091be4ead17
plugins/ICLabel|644578bd34c77262ab5563ae4af5fb7269ccc81c
plugins/EEG-BIDS|ea4df87b18634128ba6c315d9d54c85a3dac5dfb"

fail=0
{
    echo "software of the study, checked $(date -u +%Y-%m-%dT%H:%M:%SZ) on $(hostname)"
    echo "system: $(. /etc/os-release && echo "$PRETTY_NAME"), kernel $(uname -r), $(nproc) cores"
    echo "folder: $SW"
    echo
    while IFS='|' read -r name url pin; do
        dir=$SW/$name
        if [ ! -d "$dir/.git" ]; then
            git clone -q "$url" "$dir"
            git -C "$dir" checkout -q "$pin"
            [ "$name" = eeglab ] && git -C "$dir" submodule update -q --init --recursive
        fi
        head=$(git -C "$dir" rev-parse HEAD)
        dirty=$(git -C "$dir" status --porcelain | wc -l)
        status=ok
        [ "$head" = "$pin" ] || { status="MISMATCH (pinned $pin)"; fail=1; }
        [ "$dirty" = 0 ] || { status="$status, $dirty modified files"; fail=1; }
        echo "$name: $url"
        echo "  commit $head ($(git -C "$dir" log -1 --format=%ad --date=short)), $status"
    done <<< "$PINS"
    echo
    echo "plugins of EEGLAB (submodules of $SW/eeglab):"
    while IFS='|' read -r path pin; do
        head=$(git -C "$SW/eeglab/$path" rev-parse HEAD 2>/dev/null || echo absent)
        status=ok
        [ "$head" = "$pin" ] || { status="MISMATCH (pinned $pin)"; fail=1; }
        echo "  $path: commit $head, $status"
    done <<< "$SUBPINS"
    echo "all submodules, as git reports them:"
    git -C "$SW/eeglab" submodule status --recursive | sed 's/^/  /'
} > "$OUT"
cat "$OUT"
[ $fail = 0 ] || { echo "ERROR: a clone is not at its pinned commit, see above" >&2; exit 1; }
