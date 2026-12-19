#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 Markdown 报告源稿渲染为 Word 实验报告（python-docx）。

用法（使用 bundled Python）:
    python build_report_docx.py
输入:
    验证_verification/报告源稿_report_source/实验三_LR语法分析_实验报告.md
输出:
    提交_submission/实验三_LR语法分析_实验报告.docx

支持：## / ### 标题、段落、无序/有序列表、围栏代码块、管道表格、**粗体**、`行内代码`、
<!-- pagebreak -->。封面（个人信息栏留空）与页眉页脚由本脚本生成。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
VERIFY = HERE.parent
LAB = VERIFY.parent
MD_PATH = VERIFY / "报告源稿_report_source" / "实验三_LR语法分析_实验报告.md"
OUT_PATH = LAB / "提交_submission" / "实验三_LR语法分析_实验报告.docx"

BODY_CN = "宋体"
BODY_EN = "Times New Roman"
HEAD_CN = "黑体"
CODE_FONT = "Consolas"
ACCENT = RGBColor(0x1F, 0x3A, 0x5F)
GRAY = RGBColor(0x59, 0x59, 0x59)

INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


def set_run_font(run, name=BODY_EN, east=BODY_CN, size=10.5, bold=None, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    rfonts.set(qn("w:eastAsia"), east)
    rfonts.set(qn("w:cs"), name)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def preserve_space(run):
    for t in run._element.findall(qn("w:t")):
        t.set(qn("xml:space"), "preserve")


def add_inline_runs(p, text, size=10.5, color=None, base_bold=False):
    """支持 **粗体** 与 `行内代码`。"""
    for tok in INLINE_RE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            # 粗体内部还可能嵌有 `行内代码`，分别用粗体正文/粗体等宽字体输出
            for part in re.split(r"(`[^`]+`)", tok[2:-2]):
                if not part:
                    continue
                if part.startswith("`") and part.endswith("`") and len(part) > 2:
                    r = p.add_run(part[1:-1])
                    set_run_font(r, CODE_FONT, BODY_CN, max(size - 1.0, 7.5), bold=True,
                                 color=RGBColor(0x1F, 0x3A, 0x5F))
                else:
                    r = p.add_run(part)
                    set_run_font(r, BODY_EN, BODY_CN, size, bold=True, color=color)
                preserve_space(r)
        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            r = p.add_run(tok[1:-1])
            set_run_font(r, CODE_FONT, BODY_CN, max(size - 1.0, 7.5), bold=base_bold,
                         color=RGBColor(0x1F, 0x3A, 0x5F))
        else:
            r = p.add_run(tok)
            set_run_font(r, BODY_EN, BODY_CN, size, bold=base_bold, color=color)
        preserve_space(r)


def plain_inline(text):
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return text


_AFTER_SHD = (
    "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
    "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
    "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
    "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
    "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr",
    "w:sectPr", "w:pPrChange",
)


def shade_paragraph(p, fill="F4F6F9", left_bar="4472C4"):
    ppr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "18")
    left.set(qn("w:space"), "6")
    left.set(qn("w:color"), left_bar)
    pbdr.append(left)
    ppr.insert_element_before(pbdr, "w:shd", *_AFTER_SHD)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.insert_element_before(shd, *_AFTER_SHD)


def shade_cell(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def set_cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for key, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{key}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr.append(mar)


def mark_header_row(row):
    trpr = row._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trpr.append(th)


def set_table_width_pct(table, pct=5000):
    tblpr = table._tbl.tblPr
    tblw = tblpr.find(qn("w:tblW"))
    if tblw is None:
        tblw = OxmlElement("w:tblW")
        tblpr.append(tblw)
    tblw.set(qn("w:w"), str(pct))
    tblw.set(qn("w:type"), "pct")
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "autofit")
    tblpr.append(layout)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("第 ")
    set_run_font(r, size=9, color=GRAY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), " PAGE ")
    rr = OxmlElement("w:r")
    rt = OxmlElement("w:t")
    rt.text = "1"
    rr.append(rt)
    fld.append(rr)
    p._p.append(fld)
    r2 = p.add_run(" 页 / 共 ")
    set_run_font(r2, size=9, color=GRAY)
    fld2 = OxmlElement("w:fldSimple")
    fld2.set(qn("w:instr"), " NUMPAGES ")
    rr2 = OxmlElement("w:r")
    rt2 = OxmlElement("w:t")
    rt2.text = "1"
    rr2.append(rt2)
    fld2.append(rr2)
    p._p.append(fld2)
    r3 = p.add_run(" 页")
    set_run_font(r3, size=9, color=GRAY)


def add_header(section):
    hp = section.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run("编译原理（编译技术）实验报告　·　实验三　LR 语法分析")
    set_run_font(r, size=9, color=GRAY)
    # 页眉下划线
    ppr = hp._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "A6A6A6")
    pbdr.append(bottom)
    ppr.insert_element_before(pbdr, "w:shd", *_AFTER_SHD)


def build_cover(doc):
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("编译原理（编译技术）课程实验报告")
    set_run_font(r, HEAD_CN, HEAD_CN, 15, bold=False, color=GRAY)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("实验三　LR 语法分析")
    set_run_font(r, HEAD_CN, HEAD_CN, 28, bold=True, color=ACCENT)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    r = p.add_run("——基于 Bison / Flex 的 SysY 抽象语法树构造、缺陷修复与批量验证")
    set_run_font(r, BODY_EN, BODY_CN, 12.5, color=RGBColor(0x40, 0x40, 0x40))

    for _ in range(3):
        doc.add_paragraph()

    # 个人信息栏：全部留空待填
    info = doc.add_table(rows=6, cols=2)
    info.alignment = WD_TABLE_ALIGNMENT.CENTER
    info.style = "Table Grid"
    info.autofit = True
    labels = ["姓　　名", "学　　号", "班　　级", "指导教师", "实验日期", "成　　绩"]
    for i, label in enumerate(labels):
        c0, c1 = info.rows[i].cells
        c0.width = Cm(4.2)
        c1.width = Cm(8.4)
        shade_cell(c0, "EAF0F7")
        pp = c0.paragraphs[0]
        pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = pp.add_run(label)
        set_run_font(rr, BODY_EN, BODY_CN, 11, bold=True)
        c1.paragraphs[0].add_run("")   # 留空

    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("（请按实际情况填写个人信息栏；报告正文中的输出与统计均来自本仓库脚本的真实运行）")
    set_run_font(r, BODY_EN, BODY_CN, 9, color=GRAY)

    doc.add_page_break()


def is_table_sep(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c or "") for c in cells)


def split_md_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    parts, cur, esc = [], [], False
    for ch in s:
        if esc:
            cur.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == "|":
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur).strip())
    return parts


def add_table(doc, rows):
    ncol = max(len(r) for r in rows)
    rows = [r + [""] * (ncol - len(r)) for r in rows]
    nrow = len(rows)
    size = 8.0 if ncol >= 4 else 9.0
    t = doc.add_table(rows=nrow, cols=ncol)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = True
    widths = {2: [4.3, 11.9], 3: [4.8, 8.6, 2.6], 4: [4.0, 4.0, 4.0, 3.8],
              5: [0.9, 2.9, 3.0, 3.6, 5.6]}.get(ncol)
    if widths:
        t.autofit = False
        for ci, w in enumerate(widths):
            t.columns[ci].width = Cm(w)
            for cell in t.columns[ci].cells:
                cell.width = Cm(w)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.cell(ri, ci)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            if ri == 0:
                shade_cell(cell, "DCE6F1")
                add_inline_runs(p, plain_inline(val), size=size, base_bold=True)
            else:
                add_inline_runs(p, val, size=size)
    mark_header_row(t.rows[0])
    # 表后留白
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)
    sp.paragraph_format.line_spacing = 0.5
    return t


def add_code_block(doc, lines):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.35)
    pf.right_indent = Cm(0.15)
    pf.space_before = Pt(3)
    pf.space_after = Pt(7)
    pf.line_spacing = 1.0
    shade_paragraph(p)
    for i, line in enumerate(lines):
        r = p.add_run(line)
        set_run_font(r, CODE_FONT, BODY_CN, 8.3, color=RGBColor(0x20, 0x20, 0x20))
        preserve_space(r)
        if i != len(lines) - 1:
            r.add_break()


def add_heading(doc, text, level):
    h = doc.add_heading("", level=level)
    pf = h.paragraph_format
    pf.keep_with_next = True
    if level == 1:
        pf.space_before = Pt(16)
        pf.space_after = Pt(7)
        size = 16
    elif level == 2:
        pf.space_before = Pt(11)
        pf.space_after = Pt(5)
        size = 12.5
    else:
        pf.space_before = Pt(8)
        pf.space_after = Pt(3)
        size = 11
    r = h.add_run(plain_inline(text))
    set_run_font(r, HEAD_CN, HEAD_CN, size, bold=True, color=ACCENT)
    return h


def add_para(doc, text, size=10.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.3
    add_inline_runs(p, text, size=size)
    return p


def add_list_item(doc, text, ordered):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.75)
    pf.first_line_indent = Cm(-0.45)
    pf.space_before = Pt(0)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.25
    marker = re.match(r"^(\d+\.)\s+", text)
    if ordered and marker:
        text = text[marker.end():]
        marker_text = marker.group(1) + " "
    else:
        marker_text = "• "
    r = p.add_run(marker_text)
    set_run_font(r, BODY_EN, BODY_CN, 10.5, bold=False, color=ACCENT)
    add_inline_runs(p, text, size=10.5)
    return p


def build_body(doc, lines):
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        line = raw.rstrip("\n")
        stripped = line.strip()
        if stripped == "":
            i += 1
            continue
        if stripped == "<!-- pagebreak -->":
            doc.add_page_break()
            i += 1
            continue
        if stripped.startswith("```"):
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i].rstrip("\n"))
                i += 1
            i += 1  # skip closing fence
            add_code_block(doc, buf)
            continue
        if stripped.startswith("|") and i + 1 < n and is_table_sep(lines[i + 1]):
            rows = [split_md_row(line)]
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                rows.append(split_md_row(lines[i]))
                i += 1
            add_table(doc, rows)
            continue
        m = re.match(r"^(#{2,4})\s+(.*)$", line)
        if m:
            add_heading(doc, m.group(2).strip(), len(m.group(1)) - 1)
            i += 1
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            add_list_item(doc, m.group(1), ordered=False)
            i += 1
            continue
        m = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if m:
            add_list_item(doc, line.strip(), ordered=True)
            i += 1
            continue
        # 普通段落：合并连续文本行
        buf = [stripped]
        i += 1
        while (i < n and lines[i].strip() != "" and not lines[i].strip().startswith(("```", "|", "#", "- ", "* ", "<!--"))
               and not re.match(r"^\s*\d+\.\s+", lines[i])):
            buf.append(lines[i].strip())
            i += 1
        add_para(doc, "".join(buf))
    return doc


def main():
    text = MD_PATH.read_text(encoding="utf-8")
    lines = text.splitlines()
    # 正文从第一个 "## " 开始（Markdown 顶部的封面信息由 docx 封面替代）
    start = next((idx for idx, l in enumerate(lines) if l.startswith("## ")), 0)
    body_lines = lines[start:]

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.4)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.2)
    sec.header_distance = Cm(1.3)
    sec.footer_distance = Cm(1.3)

    normal = doc.styles["Normal"]
    normal.font.name = BODY_EN
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_CN)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.3

    # 封面使用第一节的“首页不同”，不显示页眉页脚
    sec.different_first_page_header_footer = True
    add_header(sec)
    add_page_number_footer(sec)

    build_cover(doc)

    # 目录（按 ## 标题生成）
    doc.add_heading("", level=1)
    # 重新设置目录标题格式
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("目　　录")
    set_run_font(r, HEAD_CN, HEAD_CN, 16, bold=True, color=ACCENT)
    for l in body_lines:
        if l.startswith("## "):
            tp = doc.add_paragraph()
            tp.paragraph_format.space_after = Pt(3)
            tp.paragraph_format.left_indent = Cm(0.6)
            rr = tp.add_run(plain_inline(l[3:].strip()))
            set_run_font(rr, BODY_EN, BODY_CN, 11)
    doc.add_page_break()

    build_body(doc, body_lines)
    doc.save(str(OUT_PATH))
    print(f"saved: {OUT_PATH}")
    print(f"paragraphs={len(doc.paragraphs)} tables={len(doc.tables)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
