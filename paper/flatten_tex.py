"""Write a copy of the manuscript that pandoc can convert to Word: every number written
out, the tables included, the macros expanded, the figures as PNG files.

    python3 flatten_tex.py <paper folder> <folder of the PNG figures> <output .tex>

The paper folder holds main.tex, numbers.tex, tables/ and references.bib. The flow
diagram of the methods is drawn with TikZ, which pandoc cannot read: it is written to
flow.tex next to the output, to be compiled apart (build_docx.sh), and the copy of the
manuscript includes its picture, flow.png.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def main() -> None:
    paper, figures, target = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), Path(sys.argv[3])
    text = (paper / "main.tex").read_text()
    numbers = dict(re.findall(r"^\\setnum\{([^}]*)\}\{(.*)\}$", (paper / "numbers.tex").read_text(), flags=re.M))

    # the tables written by make_paper_numbers.py
    text = re.sub(r"\\input\{(tables/[^}]*)\}", lambda found: (paper / (found.group(1) + ".tex")).read_text(), text)
    text = text.replace("\\input{numbers}", "")
    text = re.sub(r"\\makeatletter.*?\\makeatother\n", "", text, flags=re.S)  # the definition of \\num

    missing = set()

    def number(found: re.Match) -> str:
        key = found.group(1)
        if key not in numbers:
            missing.add(key)
            return f"??{key}??"
        return numbers[key]

    text = re.sub(r"\\num\{([^}]*)\}", number, text)
    # macros of the manuscript
    text = re.sub(r"\\ica(\{\})?(?![A-Za-z])", "ICA + ICLabel", text)
    text = re.sub(r"\\cleanraw(\{\})?(?![A-Za-z])", r"clean\\_rawdata", text)
    text = re.sub(r"\\newcommand\{ICA \+ ICLabel\}.*\n", "", text)
    text = re.sub(r"\\newcommand\{clean\\_rawdata\}.*\n", "", text)

    # the flow diagram: compiled apart, included as a picture
    found = re.search(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", text, flags=re.S)
    if found:
        (target.parent / "flow.tex").write_text(
            "\\documentclass[border=4pt]{standalone}\n\\usepackage[T1]{fontenc}\n\\usepackage{lmodern}\n\\usepackage{amsmath}\n"
            "\\usepackage{tikz}\n\\usetikzlibrary{positioning,arrows.meta}\n\\begin{document}\n" + found.group(0) + "\n\\end{document}\n"
        )
        text = text.replace(found.group(0), "\\includegraphics[width=0.8\\textwidth]{flow.png}")

    # the other figures: PNG in place of PDF
    def picture(found: re.Match) -> str:
        name = Path(found.group(2)).with_suffix(".png").name
        if not (figures / name).exists():
            raise FileNotFoundError(figures / name)
        return f"\\includegraphics{found.group(1)}{{{figures / name}}}"

    text = re.sub(r"\\includegraphics(\[[^\]]*\])\{(figures/[^}]*)\}", picture, text)
    # float placement and sizes that mean nothing in Word
    text = re.sub(r"\\begin\{(figure|table)\}\[[^\]]*\]", r"\\begin{\1}", text)
    target.write_text(text)
    print(f"{target}: {len(numbers)} numbers read, {len(missing)} missing{': ' + ', '.join(sorted(missing)) if missing else ''}")
    if missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
