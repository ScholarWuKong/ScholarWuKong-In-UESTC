#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 Markdown 源稿生成《实验二 递归下降语法分析 实验报告》Word 文档。

用法（Windows 端，bundled Python + python-docx）：
    python build_report.py
    python build_report.py --toc-source-pdf <已转换的 PDF 路径>   # 可选：自动回填目录页码
默认读取同目录 `实验二_递归下降_实验报告.md`，输出到
`../../提交_submission/实验二_递归下降_实验报告.docx`。
"""
import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import (WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT,
                            WD_TAB_LEADER, WD_BREAK)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Emu

HERE = Path(__file__).resolve().parent
LAB_ROOT = HERE.parent.parent
DEFAULT_MD = HERE / "实验二_递归下降_实验报告.md"
DEFAULT_DOCX = LAB_ROOT / "提交_submission" / "实验二_递归下降_实验报告.docx"

BODY_FONT_EA = "宋体"
BODY_FONT_LATIN = "Times New Roman"
HEAD_FONT = "黑体"
CODE_FONT = "Consolas"
HEAD_COLOR = RGBColor(0x1F, 0x38, 0x64)
CODE_BG = "F3F5F8"
HEADER_BG = "D9E2F3"
NOTE_BG = "F2F2F2"


# --------------------------------------------------------------------------
# 基础 OOXML 辅助
# --------------------------------------------------------------------------
def set_run_fonts(run, east=BODY_FONT_EA, latin=BODY_FONT_LATIN, size=None,
                  bold=None, color=None):
    run.font.name = latin
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), east)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def set_style_fonts(style, east, latin, size, bold=False, color=None):
    style.font.name = latin
    style.font.size = Pt(size)
    style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), east)


def shade_paragraph(paragraph, fill):
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def add_left_border(paragraph, color="9DB3D4", sz="18"):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), sz)
    left.set(qn("w:space"), "6")
    left.set(qn("w:color"), color)
    pbdr.append(left)
    ppr.append(pbdr)


def add_bottom_border(paragraph, color="1F3864", sz="8"):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), sz)
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)


def shade_cell(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def set_cell_margins(table, top=40, bottom=40, left=80, right=80):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("w:top", top), ("w:left", left), ("w:bottom", bottom), ("w:right", right)):
        el = OxmlElement(tag)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr.append(mar)


def set_repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def add_field(paragraph, instr, fallback="1", size=8.5):
    run = paragraph.add_run()
    set_run_fonts(run, size=size, color=RGBColor(0x59, 0x59, 0x59))
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = " %s " % instr
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = fallback
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(it)
    run._r.append(fld2)
    run._r.append(t)
    run._r.append(fld3)


# --------------------------------------------------------------------------
# 文档骨架
# --------------------------------------------------------------------------
def setup_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.3)
    sec.left_margin = Cm(2.7)
    sec.right_margin = Cm(2.5)
    sec.header_distance = Cm(1.4)
    sec.footer_distance = Cm(1.3)
    sec.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    set_style_fonts(normal, BODY_FONT_EA, BODY_FONT_LATIN, 10.5)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)

    for name, sz, before, after in (("Heading 1", 16, 16, 8),
                                    ("Heading 2", 13, 12, 5),
                                    ("Heading 3", 11.5, 8, 3)):
        st = doc.styles[name]
        set_style_fonts(st, HEAD_FONT, "Times New Roman", sz, bold=True, color=HEAD_COLOR)
        st.font.italic = False
        spf = st.paragraph_format
        spf.space_before = Pt(before)
        spf.space_after = Pt(after)
        spf.line_spacing = 1.3
        spf.keep_with_next = True
        spf.first_line_indent = Cm(0)

    # 页眉
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("电子科技大学 · 编译原理实验报告 · 实验二　递归下降语法分析")
    set_run_fonts(hr, size=8.5, color=RGBColor(0x7F, 0x7F, 0x7F))
    add_bottom_border(hp, color="BFBFBF", sz="4")

    # 页脚：第 X 页 / 共 Y 页
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = fp.add_run("第 ")
    set_run_fonts(r1, size=8.5, color=RGBColor(0x59, 0x59, 0x59))
    add_field(fp, "PAGE")
    r2 = fp.add_run(" 页 / 共 ")
    set_run_fonts(r2, size=8.5, color=RGBColor(0x59, 0x59, 0x59))
    add_field(fp, "NUMPAGES", fallback="1")
    r3 = fp.add_run(" 页")
    set_run_fonts(r3, size=8.5, color=RGBColor(0x59, 0x59, 0x59))

    cp = doc.core_properties
    cp.title = "实验二 递归下降语法分析 实验报告"
    cp.subject = "编译原理实验报告"
    cp.author = ""
    cp.last_modified_by = ""
    cp.comments = ""
    return doc


def add_cover(doc):
    for _ in range(4):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run("电 子 科 技 大 学")
    set_run_fonts(r, east=HEAD_FONT, latin=HEAD_FONT, size=18, bold=True,
                  color=RGBColor(0x1F, 0x38, 0x64))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("编 译 原 理 实 验 报 告")
    set_run_fonts(r, east=HEAD_FONT, latin=HEAD_FONT, size=22, bold=True,
                  color=RGBColor(0x1F, 0x38, 0x64))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("实验二")
    set_run_fonts(r, east=HEAD_FONT, latin=HEAD_FONT, size=20, bold=True,
                  color=RGBColor(0x1F, 0x38, 0x64))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("递归下降语法分析")
    set_run_fonts(r, east=HEAD_FONT, latin=HEAD_FONT, size=26, bold=True,
                  color=RGBColor(0x1F, 0x38, 0x64))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(40)
    r = p.add_run("Recursive Descent Syntax Analysis")
    set_run_fonts(r, east="Times New Roman", latin="Times New Roman", size=13,
                  color=RGBColor(0x59, 0x59, 0x59))

    rows = [("课程名称", "编译原理"),
            ("实验名称", "实验二　递归下降语法分析"),
            ("姓　　名", ""),
            ("学　　号", ""),
            ("班　　级", ""),
            ("指导教师", ""),
            ("完成日期", "")]
    table = doc.add_table(rows=len(rows), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, (k, v) in enumerate(rows):
        row = table.rows[i]
        c0, c1 = row.cells
        c0.width = Cm(4.0)
        c1.width = Cm(8.5)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_after = Pt(2)
        p0.paragraph_format.line_spacing = 1.2
        r0 = p0.add_run(k + "：")
        set_run_fonts(r0, east=HEAD_FONT, latin=HEAD_FONT, size=13, bold=True,
                      color=RGBColor(0x33, 0x33, 0x33))
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_after = Pt(2)
        p1.paragraph_format.line_spacing = 1.2
        r1 = p1.add_run(v if v else "　" * 10)
        set_run_fonts(r1, size=13, color=RGBColor(0x33, 0x33, 0x33))
        # 仅保留底边线，做填写横线的效果
        for cell in (c0, c1):
            tcpr = cell._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:color"), "8EA9DB" if cell is c1 else "FFFAF0")
            borders.append(bottom)
            tcpr.append(borders)

    for _ in range(6):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("信息与软件工程学院")
    set_run_fonts(r, east=HEAD_FONT, latin=HEAD_FONT, size=12,
                  color=RGBColor(0x59, 0x59, 0x59))

    doc.add_page_break()


def add_toc(doc, entries, pages):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("目　　录")
    set_run_fonts(r, east=HEAD_FONT, latin=HEAD_FONT, size=18, bold=True,
                  color=RGBColor(0x1F, 0x38, 0x64))

    right_pos = Cm(15.6)
    for title in entries:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.left_indent = Cm(0.4)
        pf.space_after = Pt(7)
        pf.line_spacing = 1.25
        pf.tab_stops.add_tab_stop(right_pos, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = p.add_run(title)
        set_run_fonts(r, size=11.5, color=RGBColor(0x33, 0x33, 0x33))
        num = ""
        if pages and title in pages:
            num = str(pages[title])
        r2 = p.add_run("\t" + num)
        set_run_fonts(r2, size=11, color=RGBColor(0x33, 0x33, 0x33))

    doc.add_page_break()


# --------------------------------------------------------------------------
# 行内格式与块级渲染
# --------------------------------------------------------------------------
INLINE_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")
URL_RE = re.compile(r"<((?:https?://)[^>]+)>")


def add_inline(paragraph, text, size=10.5, base_bold=False, color=None):
    text = URL_RE.sub(r"\1", text)
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            set_run_fonts(r, size=size, bold=base_bold, color=color)
        tok = m.group(0)
        if tok.startswith("**"):
            inner = tok[2:-2]
            # 粗体内可能含行内代码
            p2 = 0
            for m2 in re.finditer(r"`([^`]+)`", inner):
                if m2.start() > p2:
                    rr = paragraph.add_run(inner[p2:m2.start()])
                    set_run_fonts(rr, size=size, bold=True, color=color)
                rr = paragraph.add_run(m2.group(1))
                set_run_fonts(rr, east=BODY_FONT_EA, latin=CODE_FONT, size=size - 0.5,
                              bold=True, color=RGBColor(0x1F, 0x38, 0x64))
                p2 = m2.end()
            if p2 < len(inner):
                rr = paragraph.add_run(inner[p2:])
                set_run_fonts(rr, size=size, bold=True, color=color)
        else:
            inner = tok[1:-1]
            rr = paragraph.add_run(inner)
            set_run_fonts(rr, east=BODY_FONT_EA, latin=CODE_FONT, size=size - 0.5,
                          bold=base_bold, color=RGBColor(0x1F, 0x38, 0x64))
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        set_run_fonts(r, size=size, bold=base_bold, color=color)


def add_body_paragraph(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0.74)
    pf.space_after = Pt(3)
    add_inline(p, text.strip())
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.left_indent = Cm(0.74)
    pf.first_line_indent = Cm(-0.35)
    pf.space_after = Pt(2)
    r = p.add_run("• ")
    set_run_fonts(r, size=10.5)
    add_inline(p, text)
    return p


def add_numbered(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.left_indent = Cm(0.74)
    pf.first_line_indent = Cm(-0.55)
    pf.space_after = Pt(3)
    add_inline(p, text)
    return p


def add_note(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.left_indent = Cm(0.4)
    pf.right_indent = Cm(0.2)
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(4)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.3
    add_left_border(p)
    shade_paragraph(p, NOTE_BG)
    add_inline(p, text, size=9.5, color=RGBColor(0x40, 0x40, 0x40))
    return p


def add_code_block(doc, lines):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.25)
    pf.right_indent = Cm(0.15)
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(4)
    pf.space_after = Pt(7)
    pf.line_spacing = 1.0
    pf.keep_together = True
    add_left_border(p, color="9DB3D4", sz="18")
    shade_paragraph(p, CODE_BG)
    for i, line in enumerate(lines):
        r = p.add_run(line)
        set_run_fonts(r, east=BODY_FONT_EA, latin=CODE_FONT, size=8.6,
                      color=RGBColor(0x26, 0x26, 0x26))
        if i != len(lines) - 1:
            r.add_break()
    return p


def split_md_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def add_table(doc, rows):
    if len(rows) < 2:
        return
    header = split_md_row(rows[0])
    ncol = len(header)
    body = []
    for raw in rows[2:]:
        cells = split_md_row(raw)
        if len(cells) < ncol:
            cells += [""] * (ncol - len(cells))
        if len(cells) > ncol:
            cells = cells[:ncol - 1] + [" | ".join(cells[ncol - 1:])]
        body.append(cells)

    table = doc.add_table(rows=1 + len(body), cols=ncol)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    set_cell_margins(table)

    # 根据列数设置相对宽度提示（首列不总是最宽）
    total = Cm(15.5)
    if ncol == 2:
        widths = [Cm(4.8), Cm(10.7)]
    elif ncol == 3:
        widths = [Cm(4.8), Cm(6.0), Cm(4.7)]
    elif ncol == 4:
        widths = [Cm(4.2), Cm(4.2), Cm(3.5), Cm(3.6)]
    elif ncol == 5:
        widths = [Cm(3.9), Cm(3.9), Cm(3.0), Cm(2.6), Cm(2.1)]
    else:
        widths = [total // ncol] * ncol

    def fill_cell(cell, text, bold=False, size=9.5, center=False):
        cell.paragraphs[0].text = ""
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        pf = para.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.line_spacing = 1.12
        pf.space_before = Pt(1)
        pf.space_after = Pt(1)
        add_inline(para, text, size=size, base_bold=bold)
        cell.vertical_alignment = 1  # center

    for j, h in enumerate(header):
        c = table.rows[0].cells[j]
        fill_cell(c, h, bold=True, size=9.5, center=True)
        shade_cell(c, HEADER_BG)
        c.width = widths[j] if j < len(widths) else widths[-1]
    set_repeat_header(table.rows[0])

    for i, row in enumerate(body):
        tr = table.rows[i + 1]
        for j in range(ncol):
            c = tr.cells[j]
            fill_cell(c, row[j], bold=False, size=9.5,
                      center=(ncol >= 4 and j > 0))
            c.width = widths[j] if j < len(widths) else widths[-1]

    # 禁止表格行跨页拆分（表头已设为跨页重复）
    for tr in table.rows:
        trpr = tr._tr.get_or_add_trPr()
        cantsplit = OxmlElement("w:cantSplit")
        cantsplit.set(qn("w:val"), "true")
        trpr.insert(0, cantsplit)

    # 表后留白
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 0.6
    r = sp.add_run("")
    set_run_fonts(r, size=4)


# --------------------------------------------------------------------------
# Markdown 解析主循环
# --------------------------------------------------------------------------
def is_table_line(line):
    s = line.strip()
    return s.startswith("|") and s.endswith("|") and s.count("|") >= 2


def parse_body(md_text):
    """切分成块：('h', level, text) / ('p', text) / ('code', [lines]) /
    ('table', [lines]) / ('bullet', text) / ('num', text) / ('note', text) / ('pagebreak',)."""
    lines = md_text.splitlines()
    blocks = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        if s == "":
            i += 1
            continue
        if s == "<!-- pagebreak -->":
            blocks.append(("pagebreak",))
            i += 1
            continue
        if s.startswith("```"):
            i += 1
            code = []
            while i < n and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            blocks.append(("code", code))
            continue
        m = re.match(r"^(#{2,4})\s+(.*)$", s)
        if m:
            blocks.append(("h", len(m.group(1)) - 1, m.group(2).strip()))
            i += 1
            continue
        if is_table_line(line):
            rows = []
            while i < n and is_table_line(lines[i]):
                rows.append(lines[i].strip())
                i += 1
            blocks.append(("table", rows))
            continue
        if s.startswith("> "):
            note = [s[2:].strip()]
            i += 1
            while i < n and lines[i].strip().startswith("> "):
                note.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(("note", " ".join(note)))
            continue
        if s.startswith("- "):
            blocks.append(("bullet", s[2:].strip()))
            i += 1
            continue
        m = re.match(r"^(\d+)\.\s+(.*)$", s)
        if m:
            blocks.append(("num", m.group(1) + ". " + m.group(2).strip()))
            i += 1
            continue
        # 普通段落：连续非空、非块起始行
        para = [s]
        i += 1
        while i < n:
            t = lines[i].strip()
            if t == "" or t.startswith("```") or t.startswith("|") or t.startswith("> ") \
                    or t.startswith("- ") or re.match(r"^#{2,4}\s", t) \
                    or re.match(r"^\d+\.\s", t) or t == "<!-- pagebreak -->":
                break
            para.append(t)
            i += 1
        blocks.append(("p", " ".join(para)))
    return blocks


def collect_h1(blocks):
    out = []
    for b in blocks:
        if b[0] == "h" and b[1] == 1:
            out.append(b[2])
    return out


def toc_pages_from_pdf(pdf_path, entries):
    """用 pypdf 找每个一级标题首次出现的页码（从 1 起）。失败返回 {}。"""
    try:
        from pypdf import PdfReader
    except Exception as exc:  # pragma: no cover
        print("pypdf 不可用，跳过目录页码回填:", exc)
        return {}
    try:
        reader = PdfReader(pdf_path)
    except Exception as exc:
        print("读取 PDF 失败，跳过目录页码回填:", exc)
        return {}
    norm = lambda s: re.sub(r"\s+", "", s)
    pages_text = []
    for pg in reader.pages:
        try:
            pages_text.append(norm(pg.extract_text() or ""))
        except Exception:
            pages_text.append("")
    mapping = {}
    start_idx = 2  # 跳过封面与目录页（正文从第 3 页起）
    for title in entries:
        key = norm(title)
        for idx in range(start_idx, len(pages_text)):
            if key and key in pages_text[idx]:
                mapping[title] = idx + 1
                start_idx = idx  # 章节顺序单调，避免正文中提前出现的同名文字
                break
    return mapping


def build(md_path, docx_path, toc_pdf=None):
    md_text = md_path.read_text(encoding="utf-8")
    if "<!-- BODY -->" in md_text:
        body = md_text.split("<!-- BODY -->", 1)[1]
    else:
        body = md_text
    blocks = parse_body(body)
    entries = collect_h1(blocks)

    doc = setup_document()
    add_cover(doc)

    pages = {}
    if toc_pdf:
        pages = toc_pages_from_pdf(toc_pdf, entries)
        print("目录页码回填:", json.dumps(pages, ensure_ascii=False))
    add_toc(doc, entries, pages)

    for idx, b in enumerate(blocks):
        kind = b[0]
        if kind == "h":
            level, text = b[1], b[2]
            p = doc.add_heading(level=level)
            r = p.add_run(text)
            set_run_fonts(r, east=HEAD_FONT, latin=HEAD_FONT,
                          size={1: 16, 2: 13, 3: 11.5}[level], bold=True,
                          color=HEAD_COLOR)
            if level == 1:
                add_bottom_border(p, color="1F3864", sz="8")
        elif kind == "p":
            add_body_paragraph(doc, b[1])
        elif kind == "bullet":
            add_bullet(doc, b[1])
        elif kind == "num":
            add_numbered(doc, b[1])
        elif kind == "note":
            add_note(doc, b[1])
        elif kind == "code":
            add_code_block(doc, b[1])
        elif kind == "table":
            add_table(doc, b[1])
        elif kind == "pagebreak":
            doc.add_page_break()

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(docx_path))
    print("已生成:", docx_path)
    return len(entries)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=str(DEFAULT_MD))
    ap.add_argument("--docx", default=str(DEFAULT_DOCX))
    ap.add_argument("--toc-source-pdf", default=None,
                    help="用该 PDF 的正文页码回填目录（可选）")
    args = ap.parse_args()
    build(Path(args.md), Path(args.docx), args.toc_source_pdf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
