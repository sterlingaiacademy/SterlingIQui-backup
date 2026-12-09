"""
Generate a clean, classroom-ready PowerPoint (.pptx) presentation
from any Faculty Platform output.
"""

import io
import re
from typing import List, Tuple
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt


NAVY = RGBColor(30, 58, 95)
GOLD = RGBColor(184, 137, 51)
INK = RGBColor(24, 24, 27)
MUTED = RGBColor(100, 100, 110)
CREAM = RGBColor(250, 249, 246)
WHITE = RGBColor(255, 255, 255)


def _strip_md(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text).replace("`", "").strip()


def _split_into_sections(content: str) -> List[Tuple[str, List[str]]]:
    """Split Markdown output into (slide_title, bullet_lines) sections."""
    sections: List[Tuple[str, List[str]]] = []
    cur_title = "Overview"
    cur_lines: List[str] = []

    heading_re = re.compile(r"^(?:#{1,3}\s+(.+)|(?:\d+\.\s+)?\*\*([^*]+)\*\*:?\s*(.*))$")

    for raw in content.splitlines():
        line = raw.strip()
        if not line:
            continue
        if re.match(r"^\|[\s:\-\|]+\|$", line):
            continue

        m = heading_re.match(line)
        if m and (line.startswith("#") or len(line) < 95):
            if cur_lines:
                sections.append((cur_title, cur_lines))
                cur_lines = []
            cur_title = _strip_md(m.group(1) or m.group(2) or "Section")
            trailing = _strip_md(m.group(3) or "")
            if trailing:
                cur_lines.append(trailing)
            continue

        if line.startswith("|") and line.endswith("|"):
            cells = [_strip_md(c) for c in line[1:-1].split("|")]
            cur_lines.append(" | ".join(c for c in cells if c))
        else:
            clean = _strip_md(re.sub(r"^[-*•]\s+", "", line))
            if clean:
                cur_lines.append(clean)

    if cur_lines:
        sections.append((cur_title, cur_lines))

    return sections or [("Class Presentation", [_strip_md(content)])]


def _set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def build_pptx_bytes(
    content: str,
    title: str = "Faculty Teaching Deck",
    subtitle: str = "STERLING IQ · Management Education",
) -> bytes:
    """Create a 16:9 .pptx byte stream ready for classroom projection."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # 1. Title Slide
    title_slide = prs.slides.add_slide(blank_layout)
    _set_slide_bg(title_slide, NAVY)

    accent_bar = title_slide.shapes.add_shape(1, Inches(0.9), Inches(2.1), Inches(1.4), Inches(0.08))
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = GOLD
    accent_bar.line.fill.background()

    tb = title_slide.shapes.add_textbox(Inches(0.9), Inches(2.35), Inches(11.5), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(38)
    p.font.bold = True
    p.font.color.rgb = WHITE

    sub_box = title_slide.shapes.add_textbox(Inches(0.9), Inches(4.5), Inches(11.5), Inches(1.0))
    stf = sub_box.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sp.text = subtitle
    sp.font.size = Pt(18)
    sp.font.color.rgb = RGBColor(225, 220, 210)

    # 2. Content Slides (max ~7 bullets per slide for clean projection)
    sections = _split_into_sections(content)
    max_bullets = 7

    for sec_title, bullets in sections:
        chunks = [bullets[i:i + max_bullets] for i in range(0, len(bullets), max_bullets)]
        for c_idx, chunk in enumerate(chunks):
            slide = prs.slides.add_slide(blank_layout)
            _set_slide_bg(slide, CREAM)

            # Top header bar
            header = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
            header.fill.solid()
            header.fill.fore_color.rgb = NAVY
            header.line.fill.background()

            htb = slide.shapes.add_textbox(Inches(0.7), Inches(0.22), Inches(11.8), Inches(0.7))
            htf = htb.text_frame
            htf.word_wrap = True
            hp = htf.paragraphs[0]
            hp.text = f"{sec_title} (cont.)" if c_idx > 0 else sec_title
            hp.font.size = Pt(24)
            hp.font.bold = True
            hp.font.color.rgb = WHITE

            # Body bullets
            btb = slide.shapes.add_textbox(Inches(0.8), Inches(1.35), Inches(11.7), Inches(5.6))
            btf = btb.text_frame
            btf.word_wrap = True
            for b_idx, line in enumerate(chunk):
                bp = btf.paragraphs[0] if b_idx == 0 else btf.add_paragraph()
                bp.text = f"•  {line}"
                bp.font.size = Pt(16.5)
                bp.font.color.rgb = INK
                bp.space_after = Pt(10)

            # Footer
            ftb = slide.shapes.add_textbox(Inches(0.8), Inches(7.05), Inches(11.7), Inches(0.3))
            fp = ftb.text_frame.paragraphs[0]
            fp.text = "STERLING IQ · Faculty Teaching Platform"
            fp.font.size = Pt(10.5)
            fp.font.color.rgb = MUTED

    buf = io.BytesIO()
    prs.save(buf)
    buf.seek(0)
    return buf.getvalue()
