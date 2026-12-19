# -*- coding: utf-8 -*-
"""读取学院实验报告模板的结构与文字，供报告排版参考。"""
import os
import sys

from docx import Document

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\ScholarWuKong\ScholarWuKong-In-UESTC\2_大二_grade2\编译原理_compilers\学习资料_docs\报告模板_templates"


def main():
    for f in sorted(os.listdir(ROOT)):
        if not f.endswith(".docx"):
            continue
        print("=" * 30, f)
        try:
            doc = Document(os.path.join(ROOT, f))
        except Exception as e:
            print("ERR", e)
            continue
        print("sections", len(doc.sections), "paragraphs", len(doc.paragraphs), "tables", len(doc.tables))
        for i, p in enumerate(doc.paragraphs):
            t = p.text.strip()
            if t:
                print(f"[P{i}][{p.style.name}] {t[:300]}")
        for ti, tb in enumerate(doc.tables):
            print(f"--table {ti}: rows={len(tb.rows)} cols={len(tb.columns)}")
            for r in tb.rows:
                print("   " + " | ".join(c.text.replace("\n", " / ")[:150] for c in r.cells))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
