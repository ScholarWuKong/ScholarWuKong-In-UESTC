#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 Markdown 报告源稿生成排版良好的 Word 报告（python-docx）。

用法（Windows 宿主机，使用带 python-docx 的 bundled Python）：
    python build_report.py

输入：
    验证_verification/报告源稿_report-source/实验五_三地址码优化_实验报告.md
    验证_verification/报告源稿_report-source/figure_optimization_pipeline.png
输出：
    提交_submission/实验五_三地址码优化_实验报告.docx

支持的 Markdown 子集：## / ### / #### 标题、段落、**加粗**、`行内代码`、
``` 代码块 ```、GFM 表格（可前置 <!-- widths: 20,30,50 --> 指定列宽百分比）、
> 图表题注、![alt](image) 图片、- 列表项、<!-- pagebreak --> 分页。
封面、实验基本信息表、页眉页脚与页码由本脚本生成。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
VER_DIR = HERE.parent
LAB_ROOT = VER_DIR.parent
SRC_DIR = VER_DIR / "报告源稿_report-source"
MD_PATH = SRC_DIR / "实验五_三地址码优化_实验报告.md"
OUT_PATH = LAB_ROOT / "提交_submission" / "实验五_三地址码优化_实验报告.docx"

CONTENT_W = 15.6  # cm，A4 21cm - 左 2.8 - 右 2.6
DARK = "1F3864"
BODY = "222222"
GRAY = "595959"

PPR_AFTER_PBDR = (
    "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
    "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
    "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
    "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
)
PPR_AFTER_SHD = PPR_AFTER_PBDR[1:]
TCPR_AFTER_SHD = (
    "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign",
    "w:hideMark", "w:headers", "w:cellIns", "w:cellDel", "w:cellMerge",
    "w:tcPrChange",
)


# ---------------------------------------------------------------------------
# 字体 / 样式 / 低层 XML 辅助
# ---------------------------------------------------------------------------

def set_run_font(run, east="宋体", ascii_f="Times New Roman", size=None,
                 bold=None, italic=None, color=None):
    run.font.name = ascii_f
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), ascii_f)
    rFonts.set(qn("w:hAnsi"), ascii_f)
    rFonts.set(qn("w:eastAsia"), east)
    rFonts.set(qn("w:cs"), ascii_f)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def set_style_font(style, east, ascii_f, size=None, bold=None, italic=None, color=None):
    style.font.name = ascii_f
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color:
        style.font.color.rgb = RGBColor.from_string(color)
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), ascii_f)
    rFonts.set(qn("w:hAnsi"), ascii_f)
    rFonts.set(qn("w:eastAsia"), east)
    rFonts.set(qn("w:cs"), ascii_f)


def add_pbdr(paragraph, sides=("bottom",), color="8EAADB", sz=8, space=4):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr")
        pPr.insert_element_before(pBdr, *PPR_AFTER_PBDR)
    for side in sides:
        el = OxmlElement("w:" + side)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), str(space))
        el.set(qn("w:color"), color)
        pBdr.append(el)


def shade_paragraph(paragraph, fill):
    pPr = paragraph._p.get_or_add_pPr()
    shd = pPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        pPr.insert_element_before(shd, *PPR_AFTER_SHD)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcPr.insert_element_before(shd, *TCPR_AFTER_SHD)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def set_cell_margins(table, top=45, bottom=45, left=85, right=85):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for name, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement("w:" + name)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def set_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)
    el2 = OxmlElement("w:cantSplit")
    trPr.append(el2)


def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trPr.append(el)


def add_field(paragraph, instr, placeholder="1", size=9, color="7F7F7F"):
    """在段落中插入一个简单域（PAGE / NUMPAGES）。"""
    r1 = paragraph.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "begin")
    r1._r.append(fld)
    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = " %s " % instr
    r2._r.append(it)
    r3 = paragraph.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "separate")
    r3._r.append(fld)
    r4 = paragraph.add_run(placeholder)
    r5 = paragraph.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "end")
    r5._r.append(fld)
    for rr in (r1, r2, r3, r4, r5):
        set_run_font(rr, "宋体", "Times New Roman", size=size, color=color)


# ---------------------------------------------------------------------------
# 行内 Markdown：**bold** 与 `code`
# ---------------------------------------------------------------------------

INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


def add_rich(paragraph, text, size=10.5, east="宋体", ascii_f="Times New Roman",
             color=BODY, bold=False):
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            set_run_font(r, east, ascii_f, size=size, bold=bold or None, color=color)
        tok = m.group(0)
        if tok.startswith("**"):
            r = paragraph.add_run(tok[2:-2])
            set_run_font(r, east, ascii_f, size=size, bold=True, color=color)
        else:
            r = paragraph.add_run(tok[1:-1])
            set_run_font(r, "宋体", "Consolas", size=size - 0.8, color="1F3864")
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        set_run_font(r, east, ascii_f, size=size, bold=bold or None, color=color)


# ---------------------------------------------------------------------------
# 文档配置：页面、样式、封面、页眉页脚
# ---------------------------------------------------------------------------

def setup_document():
    doc = Document()

    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(2.8)
    sec.right_margin = Cm(2.6)
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(1.5)

    # 正文
    normal = doc.styles["Normal"]
    set_style_font(normal, "宋体", "Times New Roman", 10.5, color=BODY)
    pf = normal.paragraph_format
    pf.line_spacing = 1.38
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    pf.first_line_indent = Pt(21)

    # 标题
    h1 = doc.styles["Heading 1"]
    set_style_font(h1, "黑体", "Times New Roman", 15, bold=True, color=DARK)
    h1.paragraph_format.space_before = Pt(16)
    h1.paragraph_format.space_after = Pt(7)
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.first_line_indent = Pt(0)
    h1.paragraph_format.line_spacing = 1.2

    h2 = doc.styles["Heading 2"]
    set_style_font(h2, "黑体", "Times New Roman", 12.5, bold=True, color=DARK)
    h2.paragraph_format.space_before = Pt(11)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.keep_with_next = True
    h2.paragraph_format.first_line_indent = Pt(0)
    h2.paragraph_format.line_spacing = 1.2

    h3 = doc.styles["Heading 3"]
    set_style_font(h3, "黑体", "Times New Roman", 11, bold=True, color="2E4A6B")
    h3.paragraph_format.space_before = Pt(7)
    h3.paragraph_format.space_after = Pt(3)
    h3.paragraph_format.keep_with_next = True
    h3.paragraph_format.first_line_indent = Pt(0)
    h3.paragraph_format.line_spacing = 1.2

    # 列表
    lb = doc.styles["List Bullet"]
    set_style_font(lb, "宋体", "Times New Roman", 10.5, color=BODY)
    lb.paragraph_format.line_spacing = 1.32
    lb.paragraph_format.space_after = Pt(2)
    lb.paragraph_format.first_line_indent = Pt(0)

    # 代码块
    code = doc.styles.add_style("CodeBlock", WD_STYLE_TYPE.PARAGRAPH)
    code.base_style = doc.styles["Normal"]
    set_style_font(code, "宋体", "Consolas", 8.9, color="1B2430")
    cpf = code.paragraph_format
    cpf.first_line_indent = Pt(0)
    cpf.left_indent = Cm(0.25)
    cpf.right_indent = Cm(0.1)
    cpf.space_before = Pt(4)
    cpf.space_after = Pt(7)
    cpf.line_spacing = 1.08
    cpf.keep_together = True

    # 允许 Word 打开时自动更新页码等域
    settings = doc.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)

    return doc


def add_cover(doc):
    def blank(pts=10):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(pts)
        p.paragraph_format.first_line_indent = Pt(0)
        return p

    def centered(text, east, ascii_f, size, bold=False, color="1F3864",
                 before=0, after=0):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        set_run_font(r, east, ascii_f, size=size, bold=bold, color=color)
        return p

    blank(20)
    blank(30)
    centered("电子科技大学", "华文行楷", "Times New Roman", 32, bold=False, color="1F3864")
    centered("信息与软件工程学院", "华文行楷", "Times New Roman", 20, bold=False, color="1F3864", before=6)

    blank(46)
    blank(30)
    centered("实 验 报 告", "黑体", "Times New Roman", 38, bold=True, color="1F3864")
    centered("（编译原理实验五：三地址码基本块优化）", "宋体", "Times New Roman", 16, color="333333", before=10)

    blank(48)
    blank(22)
    info = [
        "学　　号：____________________",
        "姓　　名：____________________",
        "（实验）课程名称：编译原理",
        "理论教师：____________________",
        "实验教师：____________________",
    ]
    for line in info:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Cm(3.8)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.55
        r = p.add_run(line)
        set_run_font(r, "宋体", "Times New Roman", size=14, color="222222")

    blank(44)
    blank(24)
    centered("二〇二六年十二月", "宋体", "Times New Roman", 14, color="333333")
    doc.add_page_break()


def add_info_table(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run("实验基本信息")
    set_run_font(r, "黑体", "Times New Roman", size=13, bold=True, color=DARK)

    rows = [
        ("（实验）课程名称", "编译原理"),
        ("实验名称", "实验五　三地址码基本块优化"),
        ("实验学时", "4 学时"),
        ("实验地点", ""),
        ("实验时间", ""),
        ("学生姓名 / 学号", ""),
        ("指导教师", ""),
    ]
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [4.8, CONTENT_W - 4.8]
    for i, (k, v) in enumerate(rows):
        row = table.rows[i]
        row.height = Cm(0.82)
        for j, val in enumerate((k, v)):
            cell = row.cells[j]
            cell.width = Cm(widths[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cp = cell.paragraphs[0]
            cp.paragraph_format.first_line_indent = Pt(0)
            cp.paragraph_format.space_before = Pt(2)
            cp.paragraph_format.space_after = Pt(2)
            cp.paragraph_format.line_spacing = 1.15
            r = cp.add_run(val)
            set_run_font(r, "宋体", "Times New Roman", size=10.5,
                         bold=(j == 0), color=(DARK if j == 0 else BODY))
            if j == 0:
                shade_cell(cell, "EDF2F9")
    set_cell_margins(table)
    for col_idx, w in enumerate(widths):
        table.columns[col_idx].width = Cm(w)

    # 表后留一点空白
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = Pt(8)
    sp.paragraph_format.first_line_indent = Pt(0)


def add_header_footer(doc):
    sec = doc.sections[0]
    sec.different_first_page_header_footer = True

    hp = sec.header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.paragraph_format.first_line_indent = Pt(0)
    r = hp.add_run("电子科技大学 · 编译原理实验五　三地址码基本块优化")
    set_run_font(r, "宋体", "Times New Roman", size=8.5, color="808080")
    add_pbdr(hp, ("bottom",), "BFBFBF", 4, 2)

    fp = sec.footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.paragraph_format.first_line_indent = Pt(0)
    r = fp.add_run("第 ")
    set_run_font(r, "宋体", "Times New Roman", size=9, color="7F7F7F")
    add_field(fp, "PAGE")
    r = fp.add_run(" 页 / 共 ")
    set_run_font(r, "宋体", "Times New Roman", size=9, color="7F7F7F")
    add_field(fp, "NUMPAGES")
    r = fp.add_run(" 页")
    set_run_font(r, "宋体", "Times New Roman", size=9, color="7F7F7F")


# ---------------------------------------------------------------------------
# Markdown 块级解析
# ---------------------------------------------------------------------------

def parse_table(lines, start, pending_widths):
    """从 lines[start] 起解析 GFM 表格，返回 (header, aligns, rows, next_idx)。"""
    block = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        block.append(lines[i].strip())
        i += 1
    if len(block) < 2:
        return None, None, None, start
    def split_row(line):
        s = line.strip()
        if s.startswith("|"):
            s = s[1:]
        if s.endswith("|"):
            s = s[:-1]
        return [c.strip() for c in s.split("|")]
    header = split_row(block[0])
    sep = split_row(block[1])
    aligns = []
    for c in sep:
        c = c.strip()
        if c.startswith(":") and c.endswith(":"):
            aligns.append("center")
        elif c.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    rows = [split_row(x) for x in block[2:]]
    return header, aligns, rows, i


def set_cell_text(cell, text, *, size, bold=False, align="left", color=BODY):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.left_indent = Pt(0)
    p.paragraph_format.right_indent = Pt(0)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.12
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    add_rich(p, text, size=size, color=color, bold=bold)


def add_md_table(doc, header, aligns, rows, widths_pct):
    ncols = len(header)
    if widths_pct is None or len(widths_pct) != ncols:
        widths_pct = [100.0 / ncols] * ncols
    total = sum(widths_pct)
    widths = [CONTENT_W * x / total for x in widths_pct]
    fs = 9.0 if ncols >= 5 else 9.4

    table = doc.add_table(rows=1 + len(rows), cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_cell_margins(table, 40, 40, 75, 75)

    for j in range(ncols):
        table.columns[j].width = Cm(widths[j])

    for j, text in enumerate(header):
        cell = table.rows[0].cells[j]
        cell.width = Cm(widths[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_text(cell, text, size=fs, bold=True,
                      align=aligns[j] if j < len(aligns) else "left", color="1F3864")
        shade_cell(cell, "D9E2F3")
    set_repeat_header(table.rows[0])

    for i, rowvals in enumerate(rows):
        row = table.rows[i + 1]
        prevent_row_split(row)
        for j in range(ncols):
            val = rowvals[j] if j < len(rowvals) else ""
            cell = row.cells[j]
            cell.width = Cm(widths[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_text(cell, val, size=fs,
                          align=aligns[j] if j < len(aligns) else "left")
            if i % 2 == 1:
                shade_cell(cell, "F5F8FC")

    # 表后空白（小）
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = Pt(5)
    sp.paragraph_format.first_line_indent = Pt(0)
    return table


def add_code_block(doc, lines):
    p = doc.add_paragraph(style="CodeBlock")
    p.paragraph_format.first_line_indent = Pt(0)
    for idx, line in enumerate(lines):
        r = p.add_run(line if line else " ")
        set_run_font(r, "宋体", "Consolas", size=8.9, color="1B2430")
        if idx < len(lines) - 1:
            r.add_break()
    add_pbdr(p, ("top", "left", "bottom", "right"), "D9D9D9", 4, 5)
    # 左边框加粗为蓝色强调
    pBdr = p._p.get_or_add_pPr().find(qn("w:pBdr"))
    if pBdr is not None:
        for el in pBdr.findall(qn("w:left")):
            el.set(qn("w:sz"), "18")
            el.set(qn("w:color"), "2F5597")
    shade_paragraph(p, "F6F8FB")


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.1
    if text.startswith("表"):
        p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "宋体", "Times New Roman", size=9.5, color="404040")
    return p


def add_image(doc, rel_path):
    path = (SRC_DIR / rel_path).resolve()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(str(path), width=Cm(15.2))


# ---------------------------------------------------------------------------
# 主解析循环
# ---------------------------------------------------------------------------

def build():
    if not MD_PATH.exists():
        raise SystemExit("找不到报告源稿: %s" % MD_PATH)
    lines = MD_PATH.read_text(encoding="utf-8").splitlines()

    doc = setup_document()
    add_cover(doc)
    add_header_footer(doc)
    add_info_table(doc)

    pending_widths = None
    in_code = False
    code_buf = []
    title_seen = False
    skip_first_h1 = True
    i = 0
    section6_pagebreak_done = False
    appendix_pagebreak_done = False

    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()

        # 代码块
        if stripped.startswith("```"):
            if not in_code:
                in_code = True
                code_buf = []
            else:
                in_code = False
                add_code_block(doc, code_buf)
            i += 1
            continue
        if in_code:
            code_buf.append(line)
            i += 1
            continue

        if stripped == "":
            i += 1
            continue

        # 注释
        if stripped.startswith("<!--"):
            if "pagebreak" in stripped:
                doc.add_page_break()
            else:
                m = re.search(r"widths:\s*([0-9.,\s]+)", stripped)
                if m:
                    pending_widths = [float(x) for x in m.group(1).replace(" ", "").split(",") if x]
            i += 1
            continue

        # 标题
        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            text = m.group(2).strip()
            if level == 1 and skip_first_h1:
                title_seen = True
                skip_first_h1 = False
                i += 1
                continue
            if level == 2:
                p = doc.add_paragraph(style="Heading 1")
                add_rich(p, text, size=15, east="黑体", color=DARK, bold=True)
                add_pbdr(p, ("bottom",), "8EAADB", 8, 4)
                if text.startswith("六、") and not section6_pagebreak_done:
                    p.paragraph_format.page_break_before = True
                    section6_pagebreak_done = True
                if text.startswith("附录 A") and not appendix_pagebreak_done:
                    p.paragraph_format.page_break_before = True
                    appendix_pagebreak_done = True
            elif level == 3:
                p = doc.add_paragraph(style="Heading 2")
                add_rich(p, text, size=12.5, east="黑体", color=DARK, bold=True)
            else:
                p = doc.add_paragraph(style="Heading 3")
                add_rich(p, text, size=11, east="黑体", color="2E4A6B", bold=True)
            i += 1
            continue

        # 表格
        if stripped.startswith("|"):
            header, aligns, rows, nxt = parse_table(lines, i, pending_widths)
            if header:
                add_md_table(doc, header, aligns, rows, pending_widths)
                pending_widths = None
                i = nxt
                continue

        # 图片
        m = re.match(r"^!\[(.*?)\]\((.*?)\)\s*$", stripped)
        if m:
            add_image(doc, m.group(2))
            i += 1
            continue

        # 题注（引用块）
        if stripped.startswith(">"):
            cap = stripped[1:].strip()
            add_caption(doc, cap)
            i += 1
            continue

        # 无序列表
        if stripped.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            add_rich(p, stripped[2:].strip(), size=10.5)
            i += 1
            continue

        # 普通段落
        p = doc.add_paragraph()
        add_rich(p, stripped, size=10.5)
        i += 1

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_PATH))
    print("saved", OUT_PATH)
    print("size bytes:", OUT_PATH.stat().st_size)


if __name__ == "__main__":
    build()
