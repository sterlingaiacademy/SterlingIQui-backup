"""
Generate a clean, editable Word (.docx) document from Markdown/text output.
Supports headings, bold inline runs, bullet lists, and Markdown tables.
"""

import io
import re
from typing import List
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor


NAVY = RGBColor(30, 58, 95)
MUTED = RGBColor(100, 100, 110)


def table_borders(table, val: str = "single") -> None:
    """Write borders onto the table itself so every viewer (Word, Pages, Docs) draws them."""
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val)
        if val != "nil":
            el.set(qn("w:sz"), "6")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "404040")
        borders.append(el)
    # Schema order matters to Word: tblBorders goes before shd/tblLayout/tblCellMar/tblLook.
    tbl_pr.insert_element_before(
        borders, "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook", "w:tblCaption", "w:tblDescription"
    )


def _add_formatted_runs(paragraph, text: str) -> None:
    """Render **bold** segments cleanly inside a Word paragraph."""
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        else:
            paragraph.add_run(part)


def _flush_table(doc: Document, table_rows: List[List[str]]) -> None:
    if len(table_rows) < 2:
        for r in table_rows:
            doc.add_paragraph(" | ".join(r))
        return

    filtered = [
        r for idx, r in enumerate(table_rows)
        if not (idx == 1 and all(re.match(r"^:?-+:?$", c) for c in r))
    ]
    if not filtered:
        return

    cols = max(len(r) for r in filtered)
    table = doc.add_table(rows=len(filtered), cols=cols)
    table.style = "Table Grid"
    table_borders(table)
    for r_idx, row_cells in enumerate(filtered):
        for c_idx in range(cols):
            val = row_cells[c_idx] if c_idx < len(row_cells) else ""
            cell = table.cell(r_idx, c_idx)
            p = cell.paragraphs[0]
            _add_formatted_runs(p, val)
            if r_idx == 0:
                for run in p.runs:
                    run.bold = True
    doc.add_paragraph("")


def render_markdown(doc: Document, content: str) -> None:
    """Add Markdown-ish text (headings, bullets, tables, **bold**) to a document."""
    table_buf: List[List[str]] = []

    for raw in (content or "").splitlines():
        line = raw.strip()
        if line.startswith("```"):
            continue
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line[1:-1].split("|")]
            table_buf.append(cells)
            continue

        if table_buf:
            _flush_table(doc, table_buf)
            table_buf = []

        if not line or re.match(r"^[-_*]{3,}$", line):
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            level = min(len(heading.group(1)), 3)
            doc.add_heading(heading.group(2).strip().strip("*"), level=level)
        elif re.match(r"^[-*•]\s+", line):
            p = doc.add_paragraph(style="List Bullet")
            _add_formatted_runs(p, re.sub(r"^[-*•]\s+", "", line))
        else:
            p = doc.add_paragraph()
            _add_formatted_runs(p, line)

    if table_buf:
        _flush_table(doc, table_buf)


def build_docx_bytes(
    content: str,
    title: str = "Sterling AI Faculty Output",
    subtitle: str = "STERLING IQ · Management Education",
) -> bytes:
    """Create a formatted .docx byte stream."""
    doc = Document()

    h = doc.add_heading(title, level=1)
    for run in h.runs:
        run.font.color.rgb = NAVY

    if subtitle:
        sub_p = doc.add_paragraph()
        sub_run = sub_p.add_run(subtitle)
        sub_run.font.size = Pt(10)
        sub_run.font.color.rgb = MUTED

    render_markdown(doc, content)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()
