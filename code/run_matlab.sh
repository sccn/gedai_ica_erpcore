#!/usr/bin/env bash
# Run one MATLAB script or command of the study on the compute server, with the fixed environment
# of docs/parameters.md (end of section 4): the graphics card hidden from MATLAB, no
# display, the study code as working folder.
#   bash code/run_matlab.sh check_setup
#   bash code/run_matlab.sh "pilot('sub-001','P3')"
set -euo pipefail
[ $# -ge 1 ] || { echo "usage: $0 '<matlab command>'" >&2; exit 2; }
REPO=$(cd "$(dirname "$0")/.." && pwd)
export GEDAI_ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
export CUDA_VISIBLE_DEVICES=""
cd "$REPO/code/matlab"
exec /usr/local/bin/matlab -batch "$1"
