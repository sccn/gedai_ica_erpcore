#!/usr/bin/env bash
# Builds paper/main.pdf on the laptop with tectonic. The figures are copied from
# results/figures/, and numbers.tex and tables/ must have been written by
# code/python/make_paper_numbers.py (on the compute server, then pulled).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p figures
cp ../results/figures/*.pdf figures/
tectonic --keep-logs main.tex
# a number that does not exist is printed as ??key??: none may be left
if grep -a -q "??" main.log 2>/dev/null; then echo "warning: check main.log"; fi
echo "built $(pwd)/main.pdf"
