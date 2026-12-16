"""Word file with tracked changes between two versions of the manuscript.

    python3 track_changes.py merge <earlier .json> <new .json> <merged .json> <author>
    python3 track_changes.py finish <.docx written by pandoc from the merged file>

Both versions are first read by pandoc into its document tree (JSON). `merge` writes the
tree of the new version in which every word that the new version adds sits in a span of
class "insertion" and every word it drops in a span of class "deletion", which pandoc
writes as tracked insertions and deletions of Word. Blocks (paragraphs, headings,
captions, table cells, the abstract) are matched first, then compared word by word. A
paragraph rewritten for more than half is shown as one deletion and one insertion.
`finish` gives each tracked change its own number in the Word file and marks the end of
paragraph of a paragraph that is deleted or inserted as a whole, so that accepting all
changes leaves no empty paragraph. Figures are those of the new version: a change of a
picture is not tracked, only its caption.
"""

from __future__ import annotations

import datetime
import json
import re
import sys
import zipfile
from difflib import SequenceMatcher
from pathlib import Path

AUTHOR = "Revision"
DATE = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
REWRITTEN = 0.5  # below this share of common words a paragraph is deleted and inserted whole
PAIRED = 0.3  # below this share two blocks are not versions of each other
WRAPPERS = ("Emph", "Strong", "Underline", "Strikeout", "Superscript", "Subscript", "SmallCaps")

# ---------------------------------------------------------------- text of the tree


def inline_text(inline: dict) -> str:
    kind, content = inline["t"], inline.get("c")
    if kind == "Str":
        return content
    if kind in ("Space", "SoftBreak", "LineBreak"):
        return " "
    if kind in WRAPPERS:
        return inlines_text(content)
    if kind in ("Quoted", "Cite", "Span"):
        return inlines_text(content[1])
    if kind in ("Link", "Image"):
        return inlines_text(content[1])
    if kind in ("Code", "Math", "RawInline"):
        return content[1]
    if kind == "Note":
        return blocks_text(content)
    return ""


def inlines_text(inlines: list) -> str:
    return "".join(inline_text(inline) for inline in inlines)


def cells(table: dict) -> list[list]:
    """The cells of a table, each a list of blocks, row by row (head, bodies, foot)."""
    _, _, _, head, bodies, foot = table["c"]
    rows = list(head[1])
    for body in bodies:
        rows += body[2] + body[3]
    rows += foot[1]
    return [[cell[4] for cell in row[1]] for row in rows]


def block_text(block: dict) -> str:
    kind, content = block["t"], block.get("c")
    if kind in ("Para", "Plain"):
        return inlines_text(content)
    if kind == "Header":
        return inlines_text(content[2])
    if kind == "Figure":
        return blocks_text(content[1][1]) + " " + blocks_text(content[2])
    if kind == "Table":
        return blocks_text(content[1][1]) + " " + " ".join(blocks_text(cell) for row in cells(block) for cell in row)
    if kind == "Div":
        return blocks_text(content[1])
    if kind == "BlockQuote":
        return blocks_text(content)
    if kind == "BulletList":
        return " ".join(blocks_text(item) for item in content)
    if kind == "OrderedList":
        return " ".join(blocks_text(item) for item in content[1])
    if kind == "LineBlock":
        return " ".join(inlines_text(line) for line in content)
    if kind in ("CodeBlock", "RawBlock"):
        return content[1]
    return ""


def blocks_text(blocks: list) -> str:
    return " ".join(block_text(block) for block in blocks)


def words(text: str) -> list[str]:
    return text.split()


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, words(a), words(b), autojunk=False).ratio()


# ---------------------------------------------------------------- marks


def span(kind: str, inlines: list) -> dict:
    return {"t": "Span", "c": [["", [kind], [["author", AUTHOR], ["date", DATE]]], inlines]}


def deleted_inlines(inlines: list) -> list:
    """Dropped text, as plain text (a link or a formula cannot sit inside a deletion)."""
    text = inlines_text(inlines)
    return [span("deletion", [{"t": "Str", "c": text}])] if text else []


def inserted_inline(inline: dict) -> list:
    """One added inline. The mark goes inside a link, and a formula or a picture is left
    unmarked, since Word does not take them inside an insertion."""
    kind, content = inline["t"], inline.get("c")
    if kind in ("Math", "Image", "Note", "RawInline"):
        return [inline]
    if kind == "Link":
        return [{"t": "Link", "c": [content[0], inserted_inlines(content[1]), content[2]]}]
    if kind in ("Cite", "Span", "Quoted"):
        return [{"t": kind, "c": [content[0], inserted_inlines(content[1])]}]
    return [span("insertion", [inline])]


def inserted_inlines(inlines: list) -> list:
    out: list = []
    run: list = []  # simple inlines in a row share one mark
    for inline in inlines:
        if inline["t"] in ("Math", "Image", "Note", "RawInline", "Link", "Cite", "Span", "Quoted"):
            if run:
                out.append(span("insertion", run))
                run = []
            out += inserted_inline(inline)
        else:
            run.append(inline)
    if run:
        out.append(span("insertion", run))
    return out


def mark_block(block: dict, mark) -> dict:
    """The block with every list of inlines passed through `mark`."""
    kind, content = block["t"], block.get("c")
    many = lambda blocks: [mark_block(one, mark) for one in blocks]  # noqa: E731
    if kind in ("Para", "Plain"):
        return {"t": kind, "c": mark(content)}
    if kind == "Header":
        return {"t": kind, "c": [content[0], content[1], mark(content[2])]}
    if kind == "Figure":
        return {"t": kind, "c": [content[0], [content[1][0], many(content[1][1])], content[2]]}
    if kind == "Table":
        attr, caption, specs, head, bodies, foot = content
        row = lambda one: [one[0], [[cell[0], cell[1], cell[2], cell[3], many(cell[4])] for cell in one[1]]]  # noqa: E731
        return {
            "t": kind,
            "c": [
                attr,
                [caption[0], many(caption[1])],
                specs,
                [head[0], [row(one) for one in head[1]]],
                [[body[0], body[1], [row(one) for one in body[2]], [row(one) for one in body[3]]] for body in bodies],
                [foot[0], [row(one) for one in foot[1]]],
            ],
        }
    if kind == "Div":
        return {"t": kind, "c": [content[0], many(content[1])]}
    if kind == "BlockQuote":
        return {"t": kind, "c": many(content)}
    if kind == "BulletList":
        return {"t": kind, "c": [many(item) for item in content]}
    if kind == "OrderedList":
        return {"t": kind, "c": [content[0], [many(item) for item in content[1]]]}
    if kind == "LineBlock":
        return {"t": kind, "c": [mark(line) for line in content]}
    return block


def deleted_block(block: dict) -> list:
    """A block that the new version drops. A figure keeps only its caption."""
    if block["t"] == "Figure":
        return [mark_block(one, deleted_inlines) for one in block["c"][1][1]]
    if block["t"] in ("CodeBlock", "RawBlock", "HorizontalRule"):
        text = block_text(block)
        return [{"t": "Para", "c": deleted_inlines([{"t": "Str", "c": text}])}] if text.strip() else []
    return [mark_block(block, deleted_inlines)]


def inserted_block(block: dict) -> list:
    return [mark_block(block, inserted_inlines)]


# ---------------------------------------------------------------- comparison


def key(inline: dict) -> str:
    if inline["t"] in ("Space", "SoftBreak"):
        return " "
    return inline["t"] + ":" + inline_text(inline) if inline["t"] != "Str" else inline["c"]


def merge_inlines(old: list, new: list) -> list:
    """Word by word: what both have, what the earlier text alone has (deleted) and what
    the new text alone has (inserted)."""
    if inlines_text(old) == inlines_text(new):
        return new
    if similarity(inlines_text(old), inlines_text(new)) < REWRITTEN:
        return deleted_inlines(old) + inserted_inlines(new)
    out: list = []
    matcher = SequenceMatcher(None, [key(one) for one in old], [key(one) for one in new], autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            out += new[j1:j2]
            continue
        if tag in ("delete", "replace"):
            out += deleted_inlines(old[i1:i2])
        if tag in ("insert", "replace"):
            out += inserted_inlines(new[j1:j2])
    return out


def merge_table(old: dict, new: dict) -> list:
    old_cells, new_cells = cells(old), cells(new)
    if [len(row) for row in old_cells] != [len(row) for row in new_cells]:
        return deleted_block(old) + inserted_block(new)
    merged = iter([merge_blocks(a, b) for row_a, row_b in zip(old_cells, new_cells) for a, b in zip(row_a, row_b)])
    attr, caption, specs, head, bodies, foot = new["c"]
    row = lambda one: [one[0], [[cell[0], cell[1], cell[2], cell[3], next(merged)] for cell in one[1]]]  # noqa: E731
    head = [head[0], [row(one) for one in head[1]]]
    bodies = [[body[0], body[1], [row(one) for one in body[2]], [row(one) for one in body[3]]] for body in bodies]
    foot = [foot[0], [row(one) for one in foot[1]]]
    return [{"t": "Table", "c": [attr, [caption[0], merge_blocks(old["c"][1][1], caption[1])], specs, head, bodies, foot]}]


def merge_pair(old: dict, new: dict) -> list:
    """Two versions of the same block."""
    kind = new["t"]
    if old == new:
        return [new]
    if old["t"] != kind:
        return deleted_block(old) + inserted_block(new)
    a, b = old.get("c"), new.get("c")
    if kind in ("Para", "Plain"):
        return [{"t": kind, "c": merge_inlines(a, b)}]
    if kind == "Header":
        return [{"t": kind, "c": [b[0], b[1], merge_inlines(a[2], b[2])]}]
    if kind == "Figure":
        return [{"t": kind, "c": [b[0], [b[1][0], merge_blocks(a[1][1], b[1][1])], b[2]]}]
    if kind == "Table":
        return merge_table(old, new)
    if kind == "Div":
        return [{"t": kind, "c": [b[0], merge_blocks(a[1], b[1])]}]
    if kind == "BlockQuote":
        return [{"t": kind, "c": merge_blocks(a, b)}]
    if block_text(old) == block_text(new):
        return [new]
    return deleted_block(old) + inserted_block(new)


def merge_blocks(old: list, new: list) -> list:
    """Two lists of blocks: the same blocks are kept, the versions of a block are
    compared word by word, the others are deleted or inserted whole."""
    old_text, new_text = [block["t"] + ":" + block_text(block) for block in old], [block["t"] + ":" + block_text(block) for block in new]
    out: list = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, old_text, new_text, autojunk=False).get_opcodes():
        if tag == "equal":
            out += new[j1:j2]
        elif tag == "delete":
            for block in old[i1:i2]:
                out += deleted_block(block)
        elif tag == "insert":
            for block in new[j1:j2]:
                out += inserted_block(block)
        else:  # replace: each new block takes the closest earlier block that follows the last one taken
            start = i1
            for j in range(j1, j2):
                best, best_score = None, PAIRED
                for i in range(start, i2):
                    if old[i]["t"] != new[j]["t"]:
                        continue
                    score = 1.0 if old[i]["t"] in ("Figure", "Table") and old[i]["c"][0][0] and old[i]["c"][0][0] == new[j]["c"][0][0] else similarity(old_text[i], new_text[j])
                    if score > best_score:
                        best, best_score = i, score
                if best is None:
                    out += inserted_block(new[j])
                    continue
                for i in range(start, best):
                    out += deleted_block(old[i])
                out += merge_pair(old[best], new[j])
                start = best + 1
            for i in range(start, i2):
                out += deleted_block(old[i])
    return out


def merge_meta(old: dict, new: dict) -> dict:
    out = dict(new)
    for name, value in new.items():
        earlier = old.get(name)
        if earlier is None or earlier == value or earlier["t"] != value["t"]:
            continue
        if value["t"] == "MetaInlines":
            out[name] = {"t": "MetaInlines", "c": merge_inlines(earlier["c"], value["c"])}
        elif value["t"] == "MetaBlocks":
            out[name] = {"t": "MetaBlocks", "c": merge_blocks(earlier["c"], value["c"])}
        elif value["t"] == "MetaList" and len(value["c"]) == len(earlier["c"]):
            out[name] = {"t": "MetaList", "c": [merge_meta({"x": a}, {"x": b})["x"] for a, b in zip(earlier["c"], value["c"])]}
    return out


def merge(earlier_file: str, new_file: str, target: str, author: str) -> None:
    global AUTHOR
    AUTHOR = author
    old, new = json.loads(Path(earlier_file).read_text()), json.loads(Path(new_file).read_text())
    merged = {"pandoc-api-version": new["pandoc-api-version"], "meta": merge_meta(old["meta"], new["meta"]), "blocks": merge_blocks(old["blocks"], new["blocks"])}
    text = json.dumps(merged)
    Path(target).write_text(text)
    print(f"{target}: {text.count(chr(34) + 'insertion' + chr(34))} insertions, {text.count(chr(34) + 'deletion' + chr(34))} deletions")


# ---------------------------------------------------------------- the Word file

CHANGE = re.compile(r"<w:(ins|del) w:id=\"[^\"]*\"")
PARAGRAPH = re.compile(r"<w:p>(.*?)</w:p>|<w:p (?:[^>]*[^/])?>(.*?)</w:p>", re.S)


def finish(docx: str) -> None:
    """Numbers of the tracked changes, and the end of paragraph of the paragraphs that
    are deleted or inserted as a whole."""
    path = Path(docx)
    with zipfile.ZipFile(path) as archive:
        members = [(info, archive.read(info.filename)) for info in archive.infolist()]
    count = {"marks": 0, "paragraphs": 0}

    def whole(found: re.Match) -> str:
        paragraph = found.group(0)
        body = re.sub(r"<w:pPr>.*?</w:pPr>|<w:pPr/>", "", paragraph[paragraph.index(">") + 1 : -len("</w:p>")], flags=re.S)
        body = re.sub(r"<w:bookmark(Start|End)[^>]*/>", "", body)
        for kind in ("del", "ins"):
            parts = re.findall(rf"<w:{kind} [^>]*>.*?</w:{kind}>", body, flags=re.S)
            if parts and "".join(parts) == body:
                attributes = re.search(rf"<w:{kind} ([^>]*)>", body).group(1)
                mark = f"<w:rPr><w:{kind} {attributes}/></w:rPr>"
                count["paragraphs"] += 1
                if "<w:pPr>" in paragraph and "<w:rPr>" not in paragraph[: paragraph.index("</w:pPr>")]:
                    return paragraph.replace("</w:pPr>", mark + "</w:pPr>", 1)
                if "<w:pPr>" not in paragraph and "<w:pPr/>" not in paragraph:
                    head = paragraph.index(">") + 1
                    return paragraph[:head] + f"<w:pPr>{mark}</w:pPr>" + paragraph[head:]
                count["paragraphs"] -= 1
        return paragraph

    def number(found: re.Match) -> str:
        count["marks"] += 1
        return f'<w:{found.group(1)} w:id="{9000 + count["marks"]}"'

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for info, data in members:
            if info.filename.endswith("/"):
                continue  # folder entries
            if info.filename == "word/document.xml":
                text = PARAGRAPH.sub(whole, data.decode("utf-8"))
                data = CHANGE.sub(number, text).encode("utf-8")
            archive.writestr(info.filename, data)
    print(f"{docx}: {count['marks']} tracked changes numbered, {count['paragraphs']} paragraphs deleted or inserted whole")


if __name__ == "__main__":
    if sys.argv[1] == "merge":
        merge(*sys.argv[2:6])
    elif sys.argv[1] == "finish":
        finish(sys.argv[2])
    else:
        sys.exit(__doc__)
