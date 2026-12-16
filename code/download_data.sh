#!/usr/bin/env bash
# Download the raw ERP CORE data (BIDS, NEMAR dataset nm000132, DOI 10.82901/nemar.nm000132)
# on the compute server. Run on the compute server only:  bash code/download_data.sh [/mnt/v1/arno/project_gedai/data]
#
# The dataset is a git-annex repository. Its S3 remote needs credentials with the old
# git-annex of the compute server (8.20210223), but the same objects are public at the address the
# remote itself declares (publicurl). Each annex key is registered with that address and
# fetched through git-annex's web remote, which checks the SHA256 of every file.
set -euo pipefail
DATA=${1:-/mnt/v1/arno/project_gedai/data}
DS=nm000132
PUBLIC=https://nemar.s3.us-east-2.amazonaws.com/$DS/objects
mkdir -p "$DATA" && cd "$DATA"
[ -d $DS ] || git clone https://github.com/nemarDatasets/$DS.git
cd $DS
git annex find --not --in here --format='${key}\n' . | sort -u | while read -r key; do
    git annex registerurl "$key" "$PUBLIC/$key" >/dev/null
done
git annex get -J8 --from web .
# provenance, copied into the project repository under env/
{
    echo "dataset: $DS (ERP CORE), https://github.com/nemarDatasets/$DS"
    echo "commit: $(git rev-parse HEAD)"
    echo "downloaded: $(date -u +%Y-%m-%dT%H:%M:%SZ) on $(hostname)"
    echo "git-annex: $(git annex version | head -1)"
    echo "files present: $(git annex find --in here . | wc -l) of $(git annex find --include '*' . | wc -l)"
    echo "missing: $(git annex find --not --in here . | wc -l)"
    echo "fsck failures: $(git annex fsck --fast -q . 2>&1 | wc -l)"
} > "$DATA/provenance_$DS.txt"
cat "$DATA/provenance_$DS.txt"
