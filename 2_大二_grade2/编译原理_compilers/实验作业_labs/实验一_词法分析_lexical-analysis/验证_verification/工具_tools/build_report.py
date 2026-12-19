# -*- coding: utf-8 -*-
"""从 `验证_verification/实验一_词法分析_实验报告.md` 生成 Word 实验报告。

依赖：python-docx（可用 DSH bundled Python 运行）。
用法（在 工具_tools 目录下，避免中文路径经 PowerShell 传参的编码问题）：
    & "<bundled python.exe>" .\build_report.py
输出：提交_submission/实验一_词法分析_实验报告.docx

样式依据学院《实验报告撰写规范（试行）》与标准实验报告模板：
  封面 + 实验目的/原理/内容/器材/步骤/结果与分析/总结/改进建议；
  正文宋体小四、标题黑体、英文 Times New Roman、20 磅行距、首行缩进 2 字符；
  代码用 1×1 带边框表格 + Consolas；表格带表题、表头底纹。
个人信息栏（学号、姓名、教师、地点、时间）保持空白，由本人填写。
"""
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFY = os.path.dirname(HERE)
LAB = os.path.dirname(VERIFY)
MD_PATH = os.path.join(VERIFY, "实验一_词法分析_实验报告.md")
DOCX_PATH = os.path.join(LAB, "提交_submission", "实验一_词法分析_实验报告.docx")

CN_BODY = "宋体"
CN_HEAD = "黑体"
EN_BODY = "Times New Roman"
EN_CODE = "Consolas"

INLINE_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")


def set_run(run, cn=CN_BODY, en=EN_BODY, size=12, bold=None, color=None,
            italic=None):
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)
    rfonts.set(qn("w:eastAsia"), cn)
    rfonts.set(qn("w:cs"), en)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_inline(par, text, size=12, bold=False, cn=CN_BODY, en=EN_BODY,
               color=None):
    for tok in INLINE_RE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) >= 4:
            r = par.add_run(tok[2:-2])
            set_run(r, cn, en, size, True, color)
        elif tok.startswith("`") and tok.endswith("`") and len(tok) >= 2:
            r = par.add_run(tok[1:-1])
            set_run(r, CN_BODY, EN_CODE, max(size - 1.5, 8.5), bold, "1F3864")
        else:
            r = par.add_run(tok)
            set_run(r, cn, en, size, bold, color)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_bottom_border(cell, sz="8", color="000000"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), sz)
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    tc_pr.append(borders)


def set_table_borders(table, val="single", sz="4", color="808080"):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tbl_pr.append(borders)


def set_table_no_borders(table):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tbl_pr.append(borders)


def keep_row_together(row):
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    tr_pr.append(el)


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    tr_pr.append(el)


def set_paragraph_border_bottom(par, color="000000", sz="6"):
    p_pr = par._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), sz)
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def add_field(par, instr, size=9):
    run = par.add_run()
    set_run(run, CN_BODY, EN_BODY, size)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = " %s " % instr
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def setup_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(2.7)
    sec.right_margin = Cm(2.6)
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(1.5)
    sec.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = EN_BODY
    normal.font.size = Pt(12)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), EN_BODY)
    rfonts.set(qn("w:hAnsi"), EN_BODY)
    rfonts.set(qn("w:eastAsia"), CN_BODY)
    normal.paragraph_format.line_spacing = Pt(20)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    for lvl, size in ((1, 14), (2, 12), (3, 12)):
        st = doc.styles["Heading %d" % lvl]
        st.font.name = CN_HEAD
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        rpr = st.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.insert(0, rfonts)
        rfonts.set(qn("w:ascii"), EN_BODY)
        rfonts.set(qn("w:hAnsi"), EN_BODY)
        rfonts.set(qn("w:eastAsia"), CN_HEAD)
        st.paragraph_format.line_spacing = Pt(20)
        st.paragraph_format.space_before = Pt(14 if lvl == 1 else 8)
        st.paragraph_format.space_after = Pt(6 if lvl == 1 else 3)
        st.paragraph_format.keep_with_next = True

    # 页眉（非首页）
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = hp.add_run("电子科技大学信息与软件工程学院　实验一　词法分析实验报告")
    set_run(hr, CN_BODY, EN_BODY, 9, color="595959")
    set_paragraph_border_bottom(hp, "808080", "4")
    # 页脚（非首页）：第 X 页 共 Y 页
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("第 ")
    set_run(r, CN_BODY, EN_BODY, 9)
    add_field(fp, "PAGE", 9)
    r = fp.add_run(" 页　共 ")
    set_run(r, CN_BODY, EN_BODY, 9)
    add_field(fp, "NUMPAGES", 9)
    r = fp.add_run(" 页")
    set_run(r, CN_BODY, EN_BODY, 9)
    return doc


def parse_cover(md_text):
    pre = md_text.split("<!--DOCX_BODY_START-->")[0]
    lines = pre.splitlines()
    school = ""
    subtitle = ""
    rows = []
    date_lines = []
    for line in lines:
        s = line.strip()
        if s.startswith("# ") and not school:
            school = s[2:].strip()
        elif s.startswith("## ") and not subtitle:
            subtitle = s[3:].strip()
        elif s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) >= 2 and cells[0] and not re.fullmatch(r":?-+:?", cells[0]):
                if cells[0] == "项目":
                    continue
                rows.append((cells[0], cells[1]))
        elif "<div" in s:
            inner = re.sub(r"<[^>]+>", "\n", s)
            date_lines = [x.strip() for x in inner.splitlines() if x.strip()]
    return school, subtitle, rows, date_lines


def add_cover(doc, school, subtitle, rows, date_lines):
    for _ in range(3):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = Pt(20)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(school or "电子科技大学信息与软件工程学院")
    set_run(r, CN_HEAD, EN_BODY, 22, True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(26)
    p.paragraph_format.space_after = Pt(40)
    r = p.add_run(subtitle or "实 验 报 告")
    set_run(r, CN_HEAD, EN_BODY, 30, True)

    table = doc.add_table(rows=len(rows), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_no_borders(table)
    for i, (label, value) in enumerate(rows):
        row = table.rows[i]
        row.height = Cm(0.95)
        c0, c1 = row.cells
        c0.width = Cm(3.5)
        c1.width = Cm(9.5)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p0.paragraph_format.space_before = Pt(3)
        p0.paragraph_format.space_after = Pt(3)
        rr = p0.add_run(label)
        set_run(rr, CN_BODY, EN_BODY, 14, True)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p1.paragraph_format.space_before = Pt(3)
        p1.paragraph_format.space_after = Pt(3)
        rr = p1.add_run(value if value else "\u3000" * 16)
        set_run(rr, CN_BODY, EN_BODY, 14)
        if i >= 3:  # 学号、姓名及之后属个人信息，用下划线示意待填
            set_cell_bottom_border(c1, "6", "000000")
        c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    for _ in range(3):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = Pt(20)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for i, line in enumerate(date_lines or ["电子科技大学", "年　　月　　日"]):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = Pt(24)
        r = p.add_run(line)
        set_run(r, CN_BODY, EN_BODY, 14 if i == 0 else 12)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("（学号、姓名、指导教师、实验地点、实验时间等个人信息栏留空待填）")
    set_run(r, CN_BODY, EN_BODY, 9, color="808080")

    doc.add_page_break()


def add_heading(doc, text, level):
    p = doc.add_paragraph(style="Heading %d" % level)
    p.paragraph_format.line_spacing = Pt(20)
    r = p.add_run(text)
    set_run(r, CN_HEAD, EN_BODY, 14 if level == 1 else 12, True, "000000")
    return p


def add_body_paragraph(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(24)
    pf.line_spacing = Pt(20)
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    add_inline(p, text, 12)
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = Pt(18)
    p.paragraph_format.keep_with_next = True
    add_inline(p, text, 10.5, True)
    return p


def add_bullet(doc, text, level=0, ordered=False, number_prefix=""):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.74 + 0.6 * level)
    pf.first_line_indent = Cm(-0.45)
    pf.line_spacing = Pt(20)
    pf.space_before = Pt(0)
    pf.space_after = Pt(2)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    prefix = (number_prefix + " ") if ordered else ("• " if level == 0 else "– ")
    r = p.add_run(prefix)
    set_run(r, CN_BODY, EN_BODY, 12)
    add_inline(p, text, 12)
    return p


def add_code_block(doc, code_lines):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, "single", "4", "BFBFBF")
    cell = table.rows[0].cells[0]
    cell.width = Cm(15.6)
    set_cell_shading(cell, "F4F5F7")
    keep_row_together(table.rows[0])
    if not code_lines:
        code_lines = [""]
    for idx, line in enumerate(code_lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.1)
        r = p.add_run(line if line else " ")
        set_run(r, CN_BODY, EN_CODE, 8.5)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = Pt(6)
    r = spacer.add_run("")
    set_run(r, CN_BODY, EN_BODY, 6)


def parse_table_rows(lines):
    rows = []
    for s in lines:
        cells = [c.strip() for c in s.strip().strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-+:?", c) for c in cells if c != ""):
            continue
        rows.append(cells)
    return rows


def add_table(doc, rows):
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    rows = [r + [""] * (ncols - len(r)) for r in rows]
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    table.style = "Table Grid"
    set_table_borders(table, "single", "4", "808080")
    if ncols == 6 and rows[0][0] == "用例":
        widths = [4.3, 3.7, 1.6, 1.9, 1.8, 1.8]
        table.autofit = False
        for ci, w in enumerate(widths):
            table.columns[ci].width = Cm(w)
            for cell in table.columns[ci].cells:
                cell.width = Cm(w)
    for ri, row_data in enumerate(rows):
        row = table.rows[ri]
        keep_row_together(row)
        if ri == 0:
            repeat_header(row)
        for ci, text in enumerate(row_data):
            cell = row.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = Pt(14)
            p.paragraph_format.first_line_indent = Pt(0)
            if ri == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_inline(p, text, 10.5, True)
                set_cell_shading(cell, "DCE6F1")
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                add_inline(p, text, 10.5, False)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = Pt(6)
    r = spacer.add_run("")
    set_run(r, CN_BODY, EN_BODY, 6)


def parse_body(doc, body_text):
    lines = body_text.splitlines()
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1
            continue
        if s.startswith("<!--"):
            while i < n and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        if s.startswith("```"):
            i += 1
            code = []
            while i < n and not lines[i].strip().startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            i += 1
            add_code_block(doc, code)
            continue
        if s.startswith("|"):
            tlines = []
            while i < n and lines[i].strip().startswith("|"):
                tlines.append(lines[i].strip())
                i += 1
            add_table(doc, parse_table_rows(tlines))
            continue
        if s.startswith("#### "):
            add_heading(doc, s[5:].strip(), 3)
            i += 1
            continue
        if s.startswith("### "):
            add_heading(doc, s[4:].strip(), 2)
            i += 1
            continue
        if s.startswith("## "):
            add_heading(doc, s[3:].strip(), 1)
            i += 1
            continue
        if s in ("---", "***"):
            i += 1
            continue
        if re.match(r"^\s*[-*] ", raw):
            m = re.match(r"^(\s*)[-*] (.*)$", raw)
            add_bullet(doc, m.group(2), len(m.group(1)) // 2, ordered=False)
            i += 1
            continue
        if re.match(r"^\s*\d+\. ", raw):
            m = re.match(r"^\s*(\d+\.)\s+(.*)$", raw)
            add_bullet(doc, m.group(2), 0, ordered=True, number_prefix=m.group(1))
            i += 1
            continue
        if re.match(r"^\*\*(表|图)\s*\d", s):
            add_caption(doc, s)
            i += 1
            continue
        para = [s]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt:
                break
            if (nxt.startswith(("#", "```", "|", "<!--")) or
                    re.match(r"^[-*] ", nxt) or re.match(r"^\d+\. ", nxt) or
                    re.match(r"^\*\*(表|图)\s*\d", nxt)):
                break
            para.append(nxt)
            i += 1
        joined = "".join(para)
        text = joined if any("\u4e00" <= ch <= "\u9fff" for ch in joined) else " ".join(para)
        add_body_paragraph(doc, text)


def main():
    with open(MD_PATH, "r", encoding="utf-8") as f:
        md_text = f.read()
    if "<!--DOCX_BODY_START-->" not in md_text:
        raise SystemExit("report md is missing <!--DOCX_BODY_START--> marker")
    school, subtitle, cover_rows, date_lines = parse_cover(md_text)
    body_text = md_text.split("<!--DOCX_BODY_START-->", 1)[1]

    doc = setup_document()
    add_cover(doc, school, subtitle, cover_rows, date_lines)
    parse_body(doc, body_text)
    doc.core_properties.title = "实验一 词法分析 实验报告"
    doc.core_properties.subject = "编译技术（编译原理）实验一"
    doc.core_properties.author = ""
    doc.core_properties.comments = "由 验证_verification/实验一_词法分析_实验报告.md 生成"

    os.makedirs(os.path.dirname(DOCX_PATH), exist_ok=True)
    doc.save(DOCX_PATH)

    check_doc = Document(DOCX_PATH)
    chars = sum(len(p.text) for p in check_doc.paragraphs)
    for t in check_doc.tables:
        for row in t.rows:
            for c in row.cells:
                chars += len(c.text)
    print("saved:", DOCX_PATH)
    print("paragraphs:", len(check_doc.paragraphs), "tables:", len(check_doc.tables),
          "approx_chars:", chars, "bytes:", os.path.getsize(DOCX_PATH))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
