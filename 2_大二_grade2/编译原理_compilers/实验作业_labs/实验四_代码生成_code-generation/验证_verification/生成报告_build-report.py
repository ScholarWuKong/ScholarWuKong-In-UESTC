#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 Markdown 源稿生成 提交_submission/实验四_代码生成_实验报告.docx。

复用 参考资料_reference/2026AI初稿_report.docx 的封面与学院样式（保留封面及个人信息栏空白，
保留信息表），正文由 实验四_代码生成_实验报告_源稿.md 解析生成。
可重复运行：
    python 验证_verification/生成报告_build-report.py
"""
import copy
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
TEMPLATE = LAB / "参考资料_reference" / "2026AI初稿_report.docx"
SOURCE = HERE / "实验四_代码生成_实验报告_源稿.md"
OUTPUT = LAB / "提交_submission" / "实验四_代码生成_实验报告.docx"

BLACK = RGBColor(0, 0, 0)
TABLE_FONT = 9.0
WIDE_TABLE_FONT = 8.5

TOKEN_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")


def set_run(run, size, east="宋体", ascii_font="Times New Roman", bold=False, color=BLACK):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:eastAsia"), east)
    rfonts.set(qn("w:cs"), ascii_font)
    rfonts.set(qn("w:hint"), "eastAsia")


def add_inline(paragraph, text, size=12.0, east="宋体", bold=False):
    """支持 **粗体** 与 `行内代码` 的最小 Markdown 行内解析。"""
    pos = 0
    for m in TOKEN_RE.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            set_run(r, size, east=east, bold=bold)
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            add_inline(paragraph, tok[2:-2], size=size, east=east, bold=True)
        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            r = paragraph.add_run(tok[1:-1])
            set_run(r, max(size - 0.8, 7.5), east="宋体", ascii_font="Consolas", bold=bold)
        else:
            r = paragraph.add_run(tok)
            set_run(r, size, east=east, bold=bold)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        set_run(r, size, east=east, bold=bold)


def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_table_borders(table, sz=4, color="808080"):
    """模板没有内置 Table Grid 样式，手工写入 tblBorders。"""
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def set_cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement("w:" + side)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def mark_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader")
    h.set(qn("w:val"), "true")
    trPr.append(h)
    c = OxmlElement("w:cantSplit")
    c.set(qn("w:val"), "true")
    trPr.append(c)


def fix_table_widths(table, widths_cm):
    total = sum(widths_cm)
    content_cm = 14.9
    widths = [w * content_cm / total for w in widths_cm]
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for j, w in enumerate(widths):
        table.columns[j].width = Cm(w)
        for cell in table.columns[j].cells:
            cell.width = Cm(w)


class Builder:
    def __init__(self, doc):
        self.doc = doc
        self.table_no = 0

    # ---------------------------------------------------------- headings
    def h1(self, text):
        text = text.replace("`", "")
        p = self.doc.add_paragraph(style="Heading 1")
        pf = p.paragraph_format
        pf.space_before = Pt(12)
        pf.space_after = Pt(4)
        pf.line_spacing = 1.15
        pf.keep_with_next = True
        r = p.add_run(text)
        set_run(r, 14.0, east="黑体", bold=True)

    def h2(self, text):
        text = text.replace("`", "")
        p = self.doc.add_paragraph(style="Heading 2")
        pf = p.paragraph_format
        pf.space_before = Pt(8)
        pf.space_after = Pt(3)
        pf.line_spacing = 1.15
        pf.keep_with_next = True
        r = p.add_run(text)
        set_run(r, 12.5, east="黑体", bold=True)

    # ---------------------------------------------------------- body
    def body(self, text):
        p = self.doc.add_paragraph(style="Normal (Web)")
        pf = p.paragraph_format
        pf.first_line_indent = Pt(24)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(20)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_inline(p, text, size=12.0, east="宋体")

    def bullet(self, text):
        p = self.doc.add_paragraph(style="Normal (Web)")
        pf = p.paragraph_format
        pf.left_indent = Pt(24)
        pf.first_line_indent = Pt(-12)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(20)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_inline(p, "• " + text, size=12.0, east="宋体")

    def caption(self, text):
        try:
            p = self.doc.add_paragraph(style="题注1")
        except KeyError:
            p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(text)
        set_run(r, 10.0, east="宋体")

    def pagebreak(self):
        from docx.enum.text import WD_BREAK
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.add_run().add_break(WD_BREAK.PAGE)

    # ---------------------------------------------------------- tables
    WIDTH_MAP = {
        "样例": [4.0, 0.75, 1.3, 1.7, 1.8, 1.05, 1.35, 1.05, 1.45],
        "差异类别": [3.0, 3.8, 6.4, 1.7],
        "文件": [2.5, 8.2, 4.0],
        "指标": [5.2, 4.6, 4.6],
        "用例": [3.4, 8.2, 3.0],
        "探测用例": [4.3, 3.2, 5.4, 2.0],
        "名称": [5.0, 9.7],
        "工具": [5.0, 9.7],
        "AST 结点类型": [5.2, 4.6, 4.6],
    }

    def table(self, headers, rows):
        self.table_no += 1
        ncols = len(headers)
        font_size = WIDE_TABLE_FONT if len(rows) >= 20 or ncols >= 7 else TABLE_FONT
        table = self.doc.add_table(rows=1, cols=ncols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        set_table_borders(table)
        hdr = table.rows[0]
        mark_header_row(hdr)
        for j, text in enumerate(headers):
            cell = hdr.cells[j]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_shading(cell, "E7E6E6")
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_inline(p, text, size=font_size, east="黑体", bold=True)
        for row in rows:
            tr = table.add_row()
            trPr = tr._tr.get_or_add_trPr()
            c = OxmlElement("w:cantSplit")
            c.set(qn("w:val"), "true")
            trPr.append(c)
            for j in range(ncols):
                text = row[j] if j < len(row) else ""
                cell = tr.cells[j]
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 or len(text) > 12 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.first_line_indent = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                add_inline(p, text, size=font_size, east="宋体")
        widths = self.WIDTH_MAP.get(headers[0])
        if widths is None or len(widths) != ncols:
            widths = [1.0] * ncols
        fix_table_widths(table, widths)
        set_cell_margins(table)
        # small spacer after table
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = Pt(4)
        r = sp.add_run("")
        set_run(r, 4)
        return table

    def code(self, text):
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        set_table_borders(table, sz=4, color="A6A6A6")
        c = OxmlElement("w:cantSplit")
        c.set(qn("w:val"), "true")
        table.rows[0]._tr.get_or_add_trPr().append(c)
        cell = table.rows[0].cells[0]
        set_cell_shading(cell, "F5F5F5")
        lines = text.split("\n")
        first = True
        for line in lines:
            if first:
                p = cell.paragraphs[0]
                first = False
            else:
                p = cell.add_paragraph()
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.left_indent = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(line if line else " ")
            set_run(r, 8.8, east="宋体", ascii_font="Consolas")
        fix_table_widths(table, [14.9])
        set_cell_margins(table, top=60, bottom=60, left=100, right=100)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = Pt(4)
        r = sp.add_run("")
        set_run(r, 4)


def parse_table_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def is_separator(line):
    return bool(re.match(r"^\|?[\s:\-|]+\|?$", line.strip())) and "---" in line


def ensure_styles(doc):
    styles = doc.styles
    if "Heading 2" not in [s.name for s in styles]:
        h2 = styles.add_style("Heading 2", WD_STYLE_TYPE.PARAGRAPH)
        h2.base_style = styles["Normal"]
        h2.font.name = "黑体"
        h2.font.size = Pt(12.5)
        h2.font.bold = True
        h2.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        h2.paragraph_format.keep_with_next = True
        h2.paragraph_format.space_before = Pt(8)
        h2.paragraph_format.space_after = Pt(3)


def prepare_document():
    doc = Document(str(TEMPLATE))
    body = doc.element.body
    tbl = body.find(qn("w:tbl"))
    if tbl is None:
        raise RuntimeError("模板中未找到实验信息表")
    seen = False
    for child in list(body):
        if child is tbl:
            seen = True
            continue
        if seen and child.tag != qn("w:sectPr"):
            body.remove(child)
    ensure_styles(doc)
    return doc


def main():
    if not TEMPLATE.exists():
        print("找不到模板：", TEMPLATE)
        return 1
    if not SOURCE.exists():
        print("找不到源稿：", SOURCE)
        return 1
    md = SOURCE.read_text(encoding="utf-8")
    lines = md.splitlines()
    doc = prepare_document()
    b = Builder(doc)

    # 跳过源稿标题与说明；从第一个 ## 一级章节开始
    start = 0
    for idx, line in enumerate(lines):
        if line.startswith("## "):
            start = idx
            break
    i = start
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            b.code("\n".join(buf))
            continue
        if stripped.startswith("### "):
            b.h2(stripped[4:].strip())
            i += 1
            continue
        if stripped.startswith("## "):
            b.h1(stripped[3:].strip())
            i += 1
            continue
        if stripped.startswith("# "):
            i += 1
            continue
        if stripped.startswith("|") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            headers = parse_table_row(lines[i])
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(parse_table_row(lines[i]))
                i += 1
            b.table(headers, rows)
            continue
        if stripped.startswith("表 4-") or stripped.startswith("表 4–") or stripped.startswith("图 4-"):
            b.caption(stripped)
            i += 1
            continue
        if stripped.startswith("- "):
            b.bullet(stripped[2:].strip())
            i += 1
            continue
        if stripped.startswith("> "):
            # 源稿中的旁注不进入正文（如需可改为 body）
            i += 1
            continue
        if stripped in ("---", "***"):
            i += 1
            continue
        # 源稿每个正文段落/编号项均独占一行：逐行成段，编号项（1. / （1））自然分段
        b.body(stripped)
        i += 1

    doc.save(str(OUTPUT))
    print("已生成：", OUTPUT)
    print("段落数：", len(doc.paragraphs), "表格数：", len(doc.tables))
    return 0


if __name__ == "__main__":
    sys.exit(main())
