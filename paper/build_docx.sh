#!/usr/bin/env bash
# Word copy of the manuscript, on the laptop (pandoc, tectonic, pdftoppm):
#   bash paper/build_docx.sh                     writes paper/main.docx
#   bash paper/build_docx.sh paper-2026-12-02    also writes paper/main_tracked_changes.docx,
#                                                the changes since that tag as tracked changes
# The manuscript is first written with every number in place (flatten_tex.py), since
# Word cannot read numbers.tex, and read by pandoc. The tracked changes are computed
# word by word on pandoc's document tree (track_changes.py) and written by pandoc.
# Microsoft Word is not used: a script that drives it acts on whatever is open in it.
set -euo pipefail
PAPER=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$PAPER/.." && pwd)
WORK=$REPO/temp/docx
TAG=${1:-}

# to_tree <paper folder> <folder of the PNG figures> <work folder>: writes flat.json there
to_tree() {
    mkdir -p "$3"
    python3 "$PAPER/flatten_tex.py" "$1" "$2" "$3/flat.tex"
    (cd "$3" && tectonic flow.tex > /dev/null 2>&1 && pdftoppm -png -r 220 -singlefile flow.pdf flow)
    (cd "$3" && pandoc flat.tex -t json -o flat.json --citeproc --bibliography "$1/references.bib")
}

rm -rf "$WORK/new"
to_tree "$PAPER" "$REPO/results/figures" "$WORK/new"
(cd "$WORK/new" && pandoc flat.json -f json -o "$PAPER/main.docx" --resource-path=.)
echo "written $PAPER/main.docx"
[ -n "$TAG" ] || exit 0

rm -rf "$WORK/old"
mkdir -p "$WORK/old"
git -C "$REPO" archive "$TAG" paper results/figures | tar -x -C "$WORK/old"
to_tree "$WORK/old/paper" "$WORK/old/results/figures" "$WORK/old"
OUT=$PAPER/main_tracked_changes.docx
python3 "$PAPER/track_changes.py" merge "$WORK/old/flat.json" "$WORK/new/flat.json" "$WORK/new/tracked.json" "Revision since $TAG"
(cd "$WORK/new" && pandoc tracked.json -f json -o "$OUT" --resource-path=.)
python3 "$PAPER/track_changes.py" finish "$OUT"
