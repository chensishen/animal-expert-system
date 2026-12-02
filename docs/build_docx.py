"""按照暨南大学本科生课程论文模板（课程论文模板.doc）生成《设计说明文档.docx》。"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parent
MD_PATH = BASE_DIR / "设计说明文档.md"
DOCX_PATH = BASE_DIR / "设计说明文档.docx"

# 行内格式：粗体、行内代码、上标参考文献引用 ^[n]
_INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\^\[[^\]]+\])")
_IMAGE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")
_TABLE_SEP_RE = re.compile(r"^\|[\s:\-\|]+\|$")


def set_run_font(
    run,
    west_font: str = "Times New Roman",
    east_font: str = "宋体",
    size_pt: float = 12.0,
    bold: bool | None = None,
    underline: bool | None = None,
    superscript: bool | None = None,
    color: RGBColor | None = None,
) -> None:
    """统一设置中英文字体、字号、加粗、下划线、上标与颜色。"""
    run.font.name = west_font
    run.font.size = Pt(size_pt)
    if bold is not None:
        run.bold = bold
    if underline is not None:
        run.underline = underline
    if superscript is not None:
        run.font.superscript = superscript
    if color is not None:
        run.font.color.rgb = color

    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), west_font)
    rFonts.set(qn("w:hAnsi"), west_font)
    rFonts.set(qn("w:eastAsia"), east_font)


def set_paragraph_shading(paragraph, fill_hex: str = "F2F2F2") -> None:
    """为代码块段落设置浅灰背景底纹。"""
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    pPr.append(shd)


def set_header_bottom_border(paragraph) -> None:
    """为页眉段落添加细下边框线。"""
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "000000")
    pBdr.append(bottom)
    pPr.append(pBdr)


def add_page_number_field(run) -> None:
    """向 run 插入 Word 动态页码域（PAGE）。"""
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = " PAGE "
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    run._element.append(fldChar1)
    run._element.append(instrText)
    run._element.append(fldChar2)
    run._element.append(fldChar3)


def set_page_number_start(section, start: int = 1) -> None:
    """设置分节后的页码从指定阿拉伯数字开始编排。"""
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    pgNumType.set(qn("w:start"), str(start))


def apply_a4_margins(section) -> None:
    """模板撰写格式要求：A4 纸，页边距左 3cm、右 2cm、上 2.5cm、下 2.5cm。"""
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.0)


def add_inline_runs(
    paragraph,
    text: str,
    size_pt: float = 12.0,
    base_bold: bool = False,
    east_font: str = "宋体",
) -> None:
    """解析行内粗体 `**...**`、代码 `` `...` `` 与上标引用 `^[n]`。"""
    parts = _INLINE_RE.split(text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) >= 4:
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, "Times New Roman", east_font, size_pt, bold=True)
        elif part.startswith("`") and part.endswith("`") and len(part) >= 2:
            run = paragraph.add_run(part[1:-1])
            code_size = min(size_pt, 10.5)
            set_run_font(run, "Consolas", east_font, code_size, bold=base_bold)
        elif part.startswith("^[") and part.endswith("]"):
            run = paragraph.add_run(part[1:])
            set_run_font(
                run,
                "Times New Roman",
                east_font,
                size_pt,
                bold=base_bold,
                superscript=True,
            )
        else:
            run = paragraph.add_run(part)
            set_run_font(run, "Times New Roman", east_font, size_pt, bold=base_bold)


def configure_styles(doc: Document) -> None:
    """按模板要求配置正文与 1/2/3 级标题全部使用宋体。"""
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "宋体")

    # 一级三号(16pt)加黑、二级小三号(15pt)加黑、三级四号(14pt)加黑
    for level, size_pt in [(1, 16), (2, 15), (3, 14)]:
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size_pt)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        hrPr = style.element.get_or_add_rPr()
        hrFonts = hrPr.find(qn("w:rFonts"))
        if hrFonts is None:
            hrFonts = OxmlElement("w:rFonts")
            hrPr.insert(0, hrFonts)
        hrFonts.set(qn("w:ascii"), "Times New Roman")
        hrFonts.set(qn("w:hAnsi"), "Times New Roman")
        hrFonts.set(qn("w:eastAsia"), "宋体")


def split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def add_markdown_table(doc: Document, table_lines: list[str]) -> None:
    rows_data: list[list[str]] = []
    for line in table_lines:
        if _TABLE_SEP_RE.match(line.strip()):
            continue
        rows_data.append(split_table_row(line))
    if not rows_data:
        return

    num_cols = max(len(r) for r in rows_data)
    table = doc.add_table(rows=len(rows_data), cols=num_cols)
    table.style = "Table Grid"
    for r_idx, row_cells in enumerate(rows_data):
        is_header = r_idx == 0
        for c_idx in range(num_cols):
            text = row_cells[c_idx] if c_idx < len(row_cells) else ""
            cell = table.cell(r_idx, c_idx)
            p = cell.paragraphs[0]
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            add_inline_runs(p, text, size_pt=10.5, base_bold=is_header)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def render_cover(doc: Document, cover_lines: list[str]) -> None:
    """渲染封面（第 1 节）：不编入页码，栏目名称与模板保持一致。"""
    apply_a4_margins(doc.sections[0])

    for _ in range(2):
        doc.add_paragraph()

    title_lines = [ln[2:].strip() for ln in cover_lines if ln.startswith("# ")]
    field_lines = [ln.strip() for ln in cover_lines if ln.strip() and not ln.startswith("# ")]

    for t in title_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(10)
        r = p.add_run(t)
        set_run_font(r, "Times New Roman", "宋体", 36.0, bold=True)

    for _ in range(3):
        doc.add_paragraph()

    for line in field_lines:
        if "：" in line:
            label, value = line.split("：", 1)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.5)
            is_topic = label.startswith("论文题目")
            size_pt = 18.0 if is_topic else 15.0
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(24 if is_topic else 8)
            r1 = p.add_run(label + "：")
            set_run_font(r1, "Times New Roman", "宋体", size_pt, bold=True)
            padded_val = f"  {value}  "
            r2 = p.add_run(padded_val)
            set_run_font(r2, "Times New Roman", "宋体", size_pt, bold=True, underline=True)
        else:
            # 日期行
            for _ in range(3):
                doc.add_paragraph()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(line)
            set_run_font(r, "Times New Roman", "宋体", 14.0, bold=True)


def setup_body_section(doc: Document, paper_title: str) -> None:
    """新增第 2 节（摘要与正文）：配置页边距、居中页眉与右下角阿拉伯数字页码。"""
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    apply_a4_margins(sec)
    sec.header.is_linked_to_previous = False
    sec.footer.is_linked_to_previous = False
    set_page_number_start(sec, 1)

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_header_bottom_border(hp)
    hrun = hp.add_run(paper_title)
    set_run_font(hrun, "Times New Roman", "宋体", 9.0)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    frun = fp.add_run()
    set_run_font(frun, "Times New Roman", "宋体", 9.0)
    add_page_number_field(frun)


def build_docx(md_path: Path = MD_PATH, docx_path: Path = DOCX_PATH) -> None:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    doc = Document()
    configure_styles(doc)

    # 划分封面块与摘要+正文块（以 "<!-- 摘要页 -->" 为界）
    cover_lines: list[str] = []
    body_start = 0
    for idx, line in enumerate(lines):
        if line.strip() == "<!-- 摘要页 -->":
            body_start = idx + 1
            break
        if not line.strip().startswith("<!--"):
            cover_lines.append(line)

    paper_title = "动物识别专家系统的设计与实现"
    for ln in cover_lines:
        if ln.startswith("论文题目："):
            paper_title = ln.split("：", 1)[1].strip()
            break

    render_cover(doc, cover_lines)
    setup_body_section(doc, paper_title)

    i = body_start
    n = len(lines)
    in_references = False

    while i < n:
        raw = lines[i]
        stripped = raw.strip()

        if not stripped or stripped.startswith("<!--"):
            i += 1
            continue

        # "---" 用于摘要页结束后的分页
        if stripped == "---":
            doc.add_page_break()
            i += 1
            continue

        # 摘要页中英文主标题
        if raw.startswith("## [中文题目] ") or raw.startswith("## [英文题目] "):
            title = raw.split("] ", 1)[1].strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(12 if "中文" in raw else 18)
            p.paragraph_format.space_after = Pt(10)
            r = p.add_run(title)
            set_run_font(r, "Times New Roman", "宋体", 18.0, bold=True)
            i += 1
            continue

        # 摘要与关键词标签段落（小四号，[摘 要]/[关键词]/[Abstract]/[Keywords] 加黑）
        if (
            stripped.startswith("[摘 要]")
            or stripped.startswith("[关键词]")
            or stripped.startswith("[Abstract]")
            or stripped.startswith("[Keywords]")
        ):
            tag_end = stripped.find("]") + 1
            tag = stripped[:tag_end]
            rest = stripped[tag_end:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.first_line_indent = Cm(0)
            r_tag = p.add_run(tag + " ")
            set_run_font(r_tag, "Times New Roman", "宋体", 12.0, bold=True)
            add_inline_runs(p, rest, size_pt=12.0)
            i += 1
            continue

        # 章节标题
        if raw.startswith("## ") or raw.startswith("### ") or raw.startswith("#### "):
            if raw.startswith("#### "):
                level, text, size_pt = 3, raw[5:].strip(), 14.0
            elif raw.startswith("### "):
                level, text, size_pt = 2, raw[4:].strip(), 15.0
            else:
                level, text, size_pt = 1, raw[3:].strip(), 16.0

            if text in ("结论", "参考文献"):
                doc.add_page_break()
            in_references = text == "参考文献"

            h = doc.add_heading(level=level)
            if text == "参考文献":
                h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            h.paragraph_format.space_before = Pt(10 if level == 1 else 6)
            h.paragraph_format.space_after = Pt(4)
            run = h.add_run(text)
            set_run_font(
                run,
                "Times New Roman",
                "宋体",
                size_pt,
                bold=True,
                color=RGBColor(0, 0, 0),
            )
            i += 1
            continue

        # 代码块
        if stripped.startswith("```"):
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            set_paragraph_shading(p, "F2F2F2")
            run = p.add_run("\n".join(code_lines))
            set_run_font(run, "Consolas", "宋体", 9.0)
            continue

        # 表格标题（表 X-Y ... 置于表上方，居中，五号字 10.5pt）
        if re.match(r"^表\s+\d+-\d+\s+", stripped):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(stripped)
            set_run_font(r, "Times New Roman", "宋体", 10.5)
            i += 1
            continue

        # 表格
        if stripped.startswith("|"):
            table_lines: list[str] = []
            while i < n and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            add_markdown_table(doc, table_lines)
            continue

        # 图片及图题（图题置于图下方，居中，五号字 10.5pt）
        img_match = _IMAGE_RE.match(stripped)
        if img_match:
            alt, rel_path = img_match.group(1), img_match.group(2)
            img_file = (md_path.parent / rel_path).resolve()
            width = Cm(12.5) if "and_or_graph" in rel_path else Cm(13.5)

            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(6)
            p_img.paragraph_format.space_after = Pt(2)
            p_img.add_run().add_picture(str(img_file), width=width)

            p_cap = doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_before = Pt(0)
            p_cap.paragraph_format.space_after = Pt(6)
            cap_run = p_cap.add_run(alt)
            set_run_font(cap_run, "Times New Roman", "宋体", 10.5)
            i += 1
            continue

        # 参考文献条目（无首行缩进，悬挂缩进排版）
        if in_references and re.match(r"^\[\d+\]\s+", stripped):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(3)
            add_inline_runs(p, stripped, size_pt=12.0)
            i += 1
            continue

        # 普通正文段落（小四号 12pt 宋体，单倍行距，首行缩进 2 字符）
        para_parts = [stripped]
        i += 1
        while i < n:
            nxt = lines[i]
            nxt_s = nxt.strip()
            if (
                not nxt_s
                or nxt_s == "---"
                or nxt_s.startswith("<!--")
                or nxt.startswith("#")
                or nxt_s.startswith("```")
                or nxt_s.startswith("|")
                or _IMAGE_RE.match(nxt_s)
                or re.match(r"^表\s+\d+-\d+\s+", nxt_s)
                or (in_references and re.match(r"^\[\d+\]\s+", nxt_s))
            ):
                break
            para_parts.append(nxt_s)
            i += 1

        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.85)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        add_inline_runs(p, " ".join(para_parts), size_pt=12.0)

    doc.save(docx_path)
    print(f"已按课程论文模板生成 {docx_path}")


if __name__ == "__main__":
    build_docx()
