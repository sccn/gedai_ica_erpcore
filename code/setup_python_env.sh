#!/usr/bin/env bash
# Phase 2 (issue 3). Build the Python environment of the decoding on the compute server, at the
# versions of the m4d environment file (env/requirements_decoding.txt), then the
# environment of EEGPrep (env/requirements_eegprep.txt), and record what was installed
# in env/. Run on the compute server only, in tmux:
#   bash code/setup_python_env.sh 2>&1 | tee $GEDAI_ROOT/logs/setup_python_env.log
set -euo pipefail
ROOT=${GEDAI_ROOT:-/mnt/v1/arno/project_gedai}
REPO=$(cd "$(dirname "$0")/.." && pwd)
ENVP=$ROOT/software/envs/m4d
source ~/miniconda3/etc/profile.d/conda.sh

if [ ! -x "$ENVP/bin/python" ]; then
    conda create -y -q -p "$ENVP" -c conda-forge --override-channels python=3.11.6 pip
fi
conda activate "$ENVP"
python -m pip install --no-cache-dir -r "$REPO/env/requirements_decoding.txt"

# what was installed
python -m pip freeze > "$REPO/env/python_pip_freeze.txt"
conda env export -p "$ENVP" --no-builds | grep -v '^prefix:' > "$REPO/env/python_conda_env.yml"
rc=0
python "$REPO/code/check_python_env.py" > "$REPO/env/python_setup.txt" 2> "$REPO/env/python_setup.err" || rc=$?
cat "$REPO/env/python_setup.txt"
# library warnings are kept out of the record unless the check failed
[ $rc = 0 ] && rm -f "$REPO/env/python_setup.err" || cat "$REPO/env/python_setup.err"

# Environment of EEGPrep, in its own folder (docs/decisions.md, December 11, 2026):
# EEGPrep 0.5.0 needs Python 3.12 and NumPy 2.1 or later, and the decoders must keep
# the versions of Kessler et al.
ENVPREP=$ROOT/software/envs/eegprep
if [ ! -x "$ENVPREP/bin/python" ]; then
    conda create -y -q -p "$ENVPREP" -c conda-forge --override-channels python=3.12 pip
fi
"$ENVPREP/bin/python" -m pip install --no-cache-dir -r "$REPO/env/requirements_eegprep.txt"
{
    echo "# Environment of EEGPrep (reading of the cleaned recordings, epochs, baseline), on the compute server:"
    echo "# $ENVPREP, read on $(date -u +%Y-%m-%d) with pip freeze."
    echo "# $("$ENVPREP/bin/python" --version)"
    "$ENVPREP/bin/python" -m pip freeze
} > "$REPO/env/python_eegprep_pip_freeze.txt"
echo "PYTHON_ENV_DONE rc=$rc"
exit $rc
