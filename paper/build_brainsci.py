"""Word copy of the manuscript in the format of Brain Sciences (MDPI), on the laptop.

    python3 paper/build_brainsci.py tree <paper folder> <figures folder> <work folder>
        writes <work folder>/final.json, the document tree that pandoc turns into Word
    python3 paper/build_brainsci.py docx <work folder> <output .docx>
    python3 paper/build_brainsci.py tracked <earlier work folder> <new work folder> <output .docx> <author>
        the new version with its differences from the earlier one as tracked changes
    python3 paper/build_brainsci.py reference <reference .docx>
        the Word styles (fonts, sizes) that the two commands above use

What it does, in this order (pandoc, tectonic and pdftoppm must be installed):
1. flatten_tex.py writes the manuscript with every number in place and PNG figures.
2. Every \\ref is replaced by its number (sections, figures, tables, with S1, S2 after
   \\supplement), since pandoc does not number them the way the journal wants.
3. Every table is taken out: its caption stays as text and its body is compiled by
   LaTeX and inserted as a picture (asked by the senior author on December 17, 2026, so that the
   tables look as in the PDF). The references cited inside a table get the numbers of
   the Word reference list.
4. pandoc reads the result and numbers the references in order of appearance with
   the MDPI style (mdpi.csl, from the Citation Style Language repository).
5. The tree is put in the journal's format: "1. Introduction", "2.1. Data", captions
   that start with "Figure 1." or "Table 1." in bold, "Abstract:" before the abstract,
   the reference list before the supplementary part.
Tracked changes are computed by track_changes.py on two such trees, so they show the
changes of wording and structure only. Reference numbers are compared by the cited
keys, and the reference list is not tracked.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSL = HERE / "mdpi.csl"
ABBREVIATIONS = HERE / "journal_abbreviations.json"  # journal names as the journal asks
TEXT_WIDTH_CM = 16.2  # width of the text of main.tex (A4, margins of 2.4 cm)
DPI = 400


def run(command: list[str], folder: Path) -> None:
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"{' '.join(command)}\n{done.stdout[-2000:]}\n{done.stderr[-2000:]}")


# ---------------------------------------------------------------- LaTeX side


def braces(text: str, start: int) -> int:
    """Index after the group that opens at text[start] == '{'."""
    depth = 0
    for index in range(start, len(text)):
        if text[index] == "{" and text[index - 1] != "\\":
            depth += 1
        elif text[index] == "}" and text[index - 1] != "\\":
            depth -= 1
            if depth == 0:
                return index + 1
    raise ValueError("unbalanced braces")


def resolve_references(text: str) -> tuple[str, dict[str, str]]:
    """Numbers of the sections, figures and tables, and the text with each \\ref
    replaced by its number and each \\label removed."""
    marker = re.compile(r"\\(section\*?|subsection\*?|begin\{figure\}|begin\{table\}|end\{figure\}|end\{table\}|supplement(?![A-Za-z])|label\{([^}]*)\})")
    section = subsection = figure = table = 0
    prefix, current, inside, labels = "", "", "", {}
    for found in marker.finditer(text):
        name = found.group(1)
        if name == "section":
            section, subsection = section + 1, 0
            current = str(section)
        elif name == "subsection":
            subsection += 1
            current = f"{section}.{subsection}"
        elif name == "supplement":
            prefix, figure, table = "S", 0, 0
        elif name == "begin{figure}":
            figure += 1
            inside = f"{prefix}{figure}"
        elif name == "begin{table}":
            table += 1
            inside = f"{prefix}{table}"
        elif name.startswith("end{"):
            inside = ""
        elif name.startswith("label{"):
            labels[found.group(2)] = inside or current

    def number(found: re.Match) -> str:
        if found.group(1) not in labels:
            sys.exit(f"reference without label: {found.group(1)}")
        return labels[found.group(1)]

    text = re.sub(r"\\ref\{([^}]*)\}", number, text)
    return re.sub(r"\\label\{[^}]*\}", "", text), labels


def float_numbers(text: str, kind: str) -> list[str]:
    """Numbers of the figure or table environments in order, S1, S2, ... after \\supplement."""
    out, count, prefix = [], 0, ""
    for found in re.finditer(r"\\(begin\{" + kind + r"\}|supplement(?![A-Za-z]))", text):
        if found.group(1).startswith("supplement"):
            prefix, count = "S", 0
        else:
            count += 1
            out.append(f"{prefix}{count}")
    return out


def take_tables(text: str) -> tuple[str, list[dict]]:
    """Each table environment is replaced by its caption as a paragraph, a paragraph
    that holds the references cited in its body (to number them, removed later) and its
    picture. Returns the text and, for each table, its LaTeX body and its citations."""
    tables: list[dict] = []
    pattern = re.compile(r"\\begin\{table\}.*?\\end\{table\}", re.S)

    def replace(found: re.Match) -> str:
        block = found.group(0)
        start = block.index("\\caption{") + len("\\caption")
        end = braces(block, start)
        caption = block[start + 1 : end - 1]
        setup = block[len("\\begin{table}") : block.index("\\caption{")]
        setup = re.sub(r"\\centering", "", setup).strip()
        body = block[end : block.index("\\end{table}")].strip()
        cites = re.findall(r"\\citep\{[^}]*\}", body)
        index = len(tables) + 1
        tables.append({"setup": setup, "body": body, "cites": cites})
        marks = f"TABLECITES{index} " + " ".join(cites) if cites else ""
        return f"TABLECAPTION{index} {caption}\n\n{marks}\n\n\\includegraphics[width=\\textwidth]{{table{index}.png}}\n"

    return pattern.sub(replace, text), tables


def compile_tables(tables: list[dict], numbers: dict[int, list[str]], folder: Path, measure_only: bool = False) -> None:
    """One PNG per table, compiled by LaTeX as in the PDF. `numbers` gives, for a table
    with citations in its body, their text in the Word reference list, in order. With
    measure_only, the citations are written "[00]" and only the width is kept."""
    for index, table in enumerate(tables, start=1):
        body = table["body"]
        replacements = ["[00]"] * len(table["cites"]) if measure_only else numbers.get(index, [])
        for cite, text in zip(table["cites"], replacements):
            body = body.replace(cite, text, 1)
        if "\\cite" in body:
            sys.exit(f"table {index}: a citation has no number")
        source = (
            "\\documentclass[border=3pt]{standalone}\n\\usepackage[T1]{fontenc}\n\\usepackage{lmodern}\n\\usepackage{booktabs}\n"
            "\\usepackage{amsmath}\n\\usepackage{array}\n\\usepackage{textcomp}\n\\usepackage[hidelinks]{hyperref}\n\\begin{document}\n"
            + table["setup"]
            + "\n"
            + body
            + "\n\\end{document}\n"
        )
        (folder / f"table{index}.tex").write_text(source)
        run(["tectonic", f"table{index}.tex"], folder)
        size = subprocess.run(["pdfinfo", f"table{index}.pdf"], cwd=folder, capture_output=True, text=True).stdout
        points = float(re.search(r"Page size:\s+([\d.]+) x", size).group(1))
        table["width"] = min(1.0, points / 72 * 2.54 / TEXT_WIDTH_CM)
        if not measure_only:
            run(["pdftoppm", "-png", "-r", str(DPI), "-singlefile", f"table{index}.pdf", f"table{index}"], folder)


# ---------------------------------------------------------------- the tree


def string(text: str) -> list[dict]:
    out: list[dict] = []
    for index, word in enumerate(text.split(" ")):
        if index:
            out.append({"t": "Space"})
        if word:
            out.append({"t": "Str", "c": word})
    return out


def strong(text: str) -> dict:
    return {"t": "Strong", "c": string(text)}


def styled(style: str, blocks: list[dict]) -> dict:
    return {"t": "Div", "c": [["", [], [["custom-style", style]]], blocks]}


def plain(inlines: list) -> str:
    out = []
    for inline in inlines:
        kind, content = inline["t"], inline.get("c")
        if kind == "Str":
            out.append(content)
        elif kind in ("Space", "SoftBreak"):
            out.append(" ")
        elif kind in ("Strong", "Emph"):
            out.append(plain(content))
        elif kind in ("Cite", "Span", "Link"):
            out.append(plain(content[1]))
    return "".join(out)


def unbold_title(inlines: list) -> list:
    """The first sentence of a caption is bold in the PDF. In the journal's format only
    the label ("Figure 1.") is bold."""
    while inlines and inlines[0]["t"] in ("Space", "SoftBreak"):
        inlines = inlines[1:]
    if inlines and inlines[0]["t"] == "Strong":
        return inlines[0]["c"] + inlines[1:]
    return inlines


def word_bibliography(text: str) -> str:
    """The reference file as the citation style of the Word copy needs it. The PDF reads
    the file as it is. A preprint or a software record written as @misc would lose where
    it was published, so it becomes an article of arXiv, bioRxiv or Zenodo."""

    def entry(found: re.Match) -> str:
        kind, key, body = found.group(1), found.group(2), found.group(3)
        arxiv = re.search(r"howpublished=\{(arXiv:[^}]*)\}", body)
        if arxiv:
            kind = "article"
            body = body.replace(arxiv.group(0), f"journal={{arXiv}},\n  pages={{{arxiv.group(1)}}}")
        elif "howpublished={Zenodo" in body:
            kind = "article"
            body = re.sub(r"howpublished=\{Zenodo[^}]*\}", "journal={Zenodo}", body)
        elif "10.1101/" in body and "journal=" not in body:
            body = body.rstrip() + ",\n  journal={bioRxiv},\n  pages={" + re.search(r"DOI=\{10\.1101/([^}]*)\}", body).group(1) + "}\n"
        body = re.sub(r"booktitle=\{Proceedings of the ([^}]*)\}", r"booktitle={{\1}}", body)  # the style writes these words itself
        return f"@{kind}{{{key},{body}}}"

    return re.sub(r"@(\w+)\{([^,\s]+),(.*?\n)\}", entry, text, flags=re.S)


def author_names(bibliography: Path) -> dict[str, str]:
    """For each reference, its authors as written in a sentence: "Holm", "Lakens and
    Scheel", "Kessler et al."."""
    out = {}
    for found in re.finditer(r"@\w+\{([^,\s]+),(.*?)\n\}", bibliography.read_text(), flags=re.S):
        authors = re.search(r"author\s*=\s*\{(.*)\}", found.group(2))
        if not authors:
            continue
        names = [name.split(",")[0].strip() for name in authors.group(1).split(" and ")]
        out[found.group(1)] = names[0] if len(names) == 1 else f"{names[0]} and {names[1]}" if len(names) == 2 else f"{names[0]} et al."
    return out


def name_authors(node, names: dict[str, str]):
    """A citation written with \\citet shows only its number in a numbered style: the
    authors are written before it, as natbib does in the PDF."""
    if isinstance(node, list):
        out = []
        for one in node:
            if isinstance(one, dict) and one.get("t") == "Cite" and one["c"][0][0]["citationMode"]["t"] == "AuthorInText":
                out += string(names[one["c"][0][0]["citationId"]]) + [{"t": "Space"}]
            out.append(name_authors(one, names))
        return out
    if isinstance(node, dict):
        return {key: name_authors(value, names) for key, value in node.items()}
    return node


def format_tree(tree: dict, tables: list[dict], figure_labels: list[str], table_labels: list[str]) -> tuple[dict, dict[int, list[str]]]:
    """The tree in the journal's format, and the numbers of the citations of the tables."""
    references = [block for block in tree["blocks"] if block["t"] == "Div" and block["c"][0][0] == "refs"]
    figures_seen = tables_seen = section = subsection = 0
    cite_numbers: dict[int, list[str]] = {}
    out: list[dict] = []
    for block in tree["blocks"]:
        kind, content = block["t"], block.get("c")
        if kind == "Div" and content[0][0] == "refs":
            continue
        first = content[0]["c"] if kind == "Para" and content and content[0]["t"] == "Str" else ""
        if first == "REFERENCESHERE":  # where the manuscript has its \bibliography
            out.append({"t": "Header", "c": [1, ["references", ["unnumbered"], []], string("References")]})
            out += references
            references = []
        elif kind == "Header":
            level, attr, inlines = content
            if "unnumbered" in attr[1]:
                if plain(inlines).startswith("Supplementary"):
                    out.append({"t": "RawBlock", "c": ["openxml", '<w:p><w:r><w:br w:type="page"/></w:r></w:p>']})
                out.append(block)
                continue
            if level == 1:
                section, subsection = section + 1, 0
                label = f"{section}."
            else:
                subsection += 1
                label = f"{section}.{subsection}."
            out.append({"t": "Header", "c": [level, attr, string(label) + [{"t": "Space"}] + inlines]})
        elif kind == "Figure":
            figures_seen += 1
            blocks = content[1][1]
            if blocks and blocks[0]["t"] in ("Para", "Plain"):
                blocks[0]["c"] = [strong(f"Figure {figure_labels[figures_seen - 1]}."), {"t": "Space"}] + unbold_title(blocks[0]["c"])
            out.append(block)
        elif first.startswith("TABLECAPTION"):
            tables_seen += 1
            label = strong(f"Table {table_labels[tables_seen - 1]}.")
            out.append(styled("Table Caption", [{"t": "Para", "c": [label, {"t": "Space"}] + unbold_title(content[1:])}]))
        elif first.startswith("TABLECITES"):
            index = int(first[len("TABLECITES") :])
            cite_numbers[index] = [plain(inline["c"][1]) for inline in content if inline["t"] == "Cite"]
        elif kind == "Para" and len(content) == 1 and content[0]["t"] == "Image" and re.fullmatch(r"table\d+\.png", content[0]["c"][2][0]):
            index = int(re.search(r"\d+", content[0]["c"][2][0]).group(0))
            content[0]["c"][0] = ["", [], [["width", f"{100 * tables[index - 1]['width']:.0f}%"]]]
            out.append(styled("Table Picture", [block]))
        else:
            out.append(block)
    if references:
        out.append({"t": "Header", "c": [1, ["references", ["unnumbered"], []], string("References")]})
        out += references
    if figures_seen != len(figure_labels) or tables_seen != len(table_labels):
        sys.exit(f"{figures_seen} figures for {len(figure_labels)} numbers, {tables_seen} tables for {len(table_labels)} numbers")
    # the abstract opens the text, with its label in its first line and no title above it
    abstract = tree["meta"].pop("abstract", None)
    if abstract and abstract["t"] == "MetaBlocks" and abstract["c"]:
        first_block = abstract["c"][0]
        first_block["c"] = [strong("Abstract:"), {"t": "Space"}] + first_block["c"]
        out = [styled("Abstract", abstract["c"])] + out
    tree["blocks"] = out
    return tree, cite_numbers


def build_tree(paper: Path, figures: Path, work: Path) -> None:
    work.mkdir(parents=True, exist_ok=True)
    run([sys.executable, str(HERE / "flatten_tex.py"), str(paper), str(figures), str(work / "flat0.tex")], work)
    if (work / "flow.tex").exists():
        run(["tectonic", "flow.tex"], work)
        run(["pdftoppm", "-png", "-r", "300", "-singlefile", "flow.pdf", "flow"], work)
    text = (work / "flat0.tex").read_text()
    text = re.sub(r"^%.*\n", "", text, flags=re.M)  # comment lines
    text = re.sub(r"\\newcommand\{\\supplement\}.*\n", "", text)
    text = re.sub(r"\$\^\{?\*\}?\$", r"\\textsuperscript{*}", text)  # a formula with an empty base shows a box in Word
    figure_labels, table_labels = float_numbers(text, "figure"), float_numbers(text, "table")
    text, labels = resolve_references(text)
    text, tables = take_tables(text)
    text = re.sub(r"\\supplement(?![A-Za-z])", "", text)
    text = re.sub(r"\\bibliography\{[^}]*\}", "\n\nREFERENCESHERE\n\n", text)
    (work / "flat.tex").write_text(text)
    (work / "references.bib").write_text(word_bibliography((paper / "references.bib").read_text()))
    run(["pandoc", "flat.tex", "-t", "json", "-o", "flat.json", "--citeproc", "--csl", str(CSL), "--citation-abbreviations", str(ABBREVIATIONS), "--bibliography", "references.bib"], work)
    tree = json.loads((work / "flat.json").read_text())
    tree = name_authors(tree, author_names(paper / "references.bib"))
    compile_tables(tables, {}, work, measure_only=True)
    tree, cite_numbers = format_tree(tree, tables, figure_labels, table_labels)
    compile_tables(tables, cite_numbers, work)
    (work / "final.json").write_text(json.dumps(tree))
    print(f"{work / 'final.json'}: figures {' '.join(figure_labels)}, tables {' '.join(table_labels)} (as pictures), {len(labels)} labels")


# ---------------------------------------------------------------- Word files


def reference_docx(target: Path) -> None:
    """Styles of the Word files: Palatino Linotype as in the journal's template, black
    headings, small captions. Made from pandoc's own reference document."""
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = subprocess.run(["pandoc", "-o", str(target), "--print-default-data-file", "reference.docx"], capture_output=True)
    if raw.returncode != 0:
        sys.exit(raw.stderr.decode())
    with zipfile.ZipFile(target) as archive:
        members = [(info, archive.read(info.filename)) for info in archive.infolist()]
    font = "Palatino Linotype"

    def restyle(styles: str) -> str:
        # one font for the whole document, 10 points
        styles = re.sub(r"<w:rFonts [^>]*/>", f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}"/>', styles)
        styles = re.sub(r"(<w:rPrDefault>.*?<w:sz w:val=\")\d+(\".*?<w:szCs w:val=\")\d+", r"\g<1>20\g<2>20", styles, flags=re.S)
        styles = re.sub(r"<w:i ?/>|<w:iCs ?/>", "", styles)  # captions upright, as in the journal
        # headings and title in black
        styles = re.sub(r"<w:color w:val=\"[0-9A-Fa-f]{6}\"[^>]*/>", '<w:color w:val="000000"/>', styles)
        return styles

    def size(styles: str, style_id: str, half_points: int, bold: bool | None = None) -> str:
        found = re.search(rf'<w:style [^>]*w:styleId="{style_id}".*?</w:style>', styles, flags=re.S)
        if not found:
            return styles
        block = found.group(0)
        new = re.sub(r"<w:sz w:val=\"\d+\"\s*/>", f'<w:sz w:val="{half_points}"/>', block)
        new = re.sub(r"<w:szCs w:val=\"\d+\"\s*/>", f'<w:szCs w:val="{half_points}"/>', new)
        if "<w:sz " not in new:
            if "<w:rPr>" in new:
                new = new.replace("<w:rPr>", f'<w:rPr><w:sz w:val="{half_points}"/><w:szCs w:val="{half_points}"/>', 1)
            else:
                new = new.replace("</w:style>", f'<w:rPr><w:sz w:val="{half_points}"/><w:szCs w:val="{half_points}"/></w:rPr></w:style>')
        return styles.replace(block, new)

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for info, data in members:
            if info.filename == "word/styles.xml":
                styles = restyle(data.decode("utf-8"))
                for style_id, half_points in (("Title", 36), ("Heading1", 24), ("Heading2", 20), ("Heading3", 20), ("Abstract", 20), ("ImageCaption", 18), ("TableCaption", 18), ("Bibliography", 18), ("Author", 20), ("Date", 16)):
                    styles = size(styles, style_id, half_points)
                data = styles.encode("utf-8")
                picture = (
                    '<w:style w:type="paragraph" w:customStyle="1" w:styleId="TablePicture"><w:name w:val="Table Picture"/><w:basedOn w:val="Normal"/>'
                    '<w:pPr><w:spacing w:before="0" w:after="240"/><w:jc w:val="center"/></w:pPr></w:style>'
                )
                data = styles.replace("</w:styles>", picture + "</w:styles>").encode("utf-8")
            if info.filename == "word/document.xml":  # A4, margins of 2.4 cm as in main.tex
                page = data.decode("utf-8")
                page = re.sub(r"<w:pgSz [^>]*/>", '<w:pgSz w:w="11906" w:h="16838"/>', page)
                page = re.sub(r"<w:pgMar [^>]*/>", '<w:pgMar w:top="1361" w:right="1361" w:bottom="1361" w:left="1361" w:header="720" w:footer="720" w:gutter="0"/>', page)
                data = page.encode("utf-8")
            if info.filename == "word/theme/theme1.xml":
                theme = data.decode("utf-8")
                theme = re.sub(r'<a:latin typeface="[^"]*"', f'<a:latin typeface="{font}"', theme)
                data = theme.encode("utf-8")
            archive.writestr(info.filename, data)
    print(f"{target}: styles written")


def write_docx(work: Path, source: str, target: Path) -> None:
    reference = work / "reference.docx"
    if not reference.exists():
        reference_docx(reference)
    run(["pandoc", source, "-f", "json", "-o", str(target), "--resource-path=.", f"--reference-doc={reference}"], work)
    print(f"written {target}")


def walk(node, visit) -> None:
    """Calls visit on every dictionary of a pandoc tree."""
    if isinstance(node, dict):
        visit(node)
        for value in node.values():
            walk(value, visit)
    elif isinstance(node, list):
        for value in node:
            walk(value, visit)


def tracked(old_work: Path, new_work: Path, target: Path, author: str) -> None:
    sys.path.insert(0, str(HERE))
    import track_changes

    old, new = json.loads((old_work / "final.json").read_text()), json.loads((new_work / "final.json").read_text())
    is_references = lambda block: block["t"] == "Div" and block["c"][0][0] == "refs"  # noqa: E731
    new_references = [block for block in new["blocks"] if is_references(block)]
    # the reference list is not tracked: the earlier version takes that of the new one
    old["blocks"] = [new_references[0] if is_references(block) and new_references else block for block in old["blocks"]]
    # a citation of the earlier version is written with the numbers of the new list (a
    # reference that the new version no longer cites keeps its key), so that a deleted
    # citation can be read against the list of the document
    numbers = {entry["c"][0][0][len("ref-") :]: str(index) for index, entry in enumerate(new_references[0]["c"][1], start=1)} if new_references else {}

    def renumber(node: dict) -> None:
        if node.get("t") == "Cite":
            keys = [citation["citationId"] for citation in node["c"][0]]
            node["c"][1] = [{"t": "Str", "c": "[" + ",".join(numbers.get(key, key) for key in keys) + "]"}]

    walk(old["blocks"], renumber)
    walk(old["meta"], renumber)

    # two citations are the same when they cite the same references, whatever their numbers
    earlier_text = track_changes.inline_text

    def inline_text(inline: dict) -> str:
        if inline["t"] == "Cite":
            return "[" + ",".join(citation["citationId"] for citation in inline["c"][0]) + "]"
        return earlier_text(inline)

    def deleted_inlines(inlines: list) -> list:
        track_changes.inline_text = earlier_text  # a deleted citation shows its numbers
        text = track_changes.inlines_text(inlines)
        track_changes.inline_text = inline_text
        return [track_changes.span("deletion", [{"t": "Str", "c": text}])] if text else []

    track_changes.inline_text = inline_text
    track_changes.deleted_inlines = deleted_inlines
    track_changes.AUTHOR = author
    merged = {"pandoc-api-version": new["pandoc-api-version"], "meta": track_changes.merge_meta(old["meta"], new["meta"]), "blocks": track_changes.merge_blocks(old["blocks"], new["blocks"])}
    track_changes.inline_text = earlier_text
    text = json.dumps(merged)
    (new_work / "tracked.json").write_text(text)
    print(f"tracked.json: {text.count(chr(34) + 'insertion' + chr(34))} insertions, {text.count(chr(34) + 'deletion' + chr(34))} deletions")
    write_docx(new_work, "tracked.json", target)
    track_changes.finish(str(target))


def main() -> None:
    command = sys.argv[1]
    if command == "tree":
        build_tree(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), Path(sys.argv[4]).resolve())
    elif command == "docx":
        write_docx(Path(sys.argv[2]).resolve(), "final.json", Path(sys.argv[3]).resolve())
    elif command == "tracked":
        tracked(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), Path(sys.argv[4]).resolve(), sys.argv[5])
    elif command == "reference":
        reference_docx(Path(sys.argv[2]).resolve())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
