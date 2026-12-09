"""
Generate a clean, editable Word (.docx) document from Markdown/text output.
Supports headings, bold inline runs, bullet lists, and Markdown tables.
"""

import io
import re
from typing import List
from docx import Document
from docx.shared import Pt, RGBColor


NAVY = RGBColor(30, 58, 95)
MUTED = RGBColor(100, 100, 110)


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

    table_buf: List[List[str]] = []

    for raw in content.splitlines():
        line = raw.strip()
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line[1:-1].split("|")]
            table_buf.append(cells)
            continue

        if table_buf:
            _flush_table(doc, table_buf)
            table_buf = []

        if not line:
            continue

        if line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1)
        elif re.match(r"^[-*•]\s+", line):
            p = doc.add_paragraph(style="List Bullet")
            _add_formatted_runs(p, re.sub(r"^[-*•]\s+", "", line))
        else:
            p = doc.add_paragraph()
            _add_formatted_runs(p, line)

    if table_buf:
        _flush_table(doc, table_buf)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()
