# -*- coding: utf-8 -*-
"""抽取实验指导 PDF/PPTX 与 SysY 语言规范中的文字，便于核对词法约定。"""
import os
import sys

from pypdf import PdfReader
from pptx import Presentation

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(os.path.dirname(HERE))
COURSE = os.path.dirname(os.path.dirname(LAB))
MAT = os.path.join(LAB, "指导材料_materials")
SPEC = os.path.join(COURSE, "学习资料_docs", "语言规范_language", "SysY2022语言定义-V1.pdf")
OUT = os.path.join(HERE, "_guidance_text.txt")


def pdf_text(path):
    reader = PdfReader(path)
    parts = []
    for i, page in enumerate(reader.pages, 1):
        parts.append(f"\n===== page {i} =====\n")
        parts.append(page.extract_text() or "")
    return "".join(parts)


def ppt_text(path):
    prs = Presentation(path)
    parts = []
    for i, slide in enumerate(prs.slides, 1):
        parts.append(f"\n===== slide {i} =====\n")
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                parts.append(shape.text + "\n")
    return "".join(parts)


def main():
    chunks = []
    for name in sorted(os.listdir(MAT)):
        p = os.path.join(MAT, name)
        if name.lower().endswith(".pdf") and "实验1" in name or name == "实验1 词法分析.pdf":
            chunks.append(f"\n########## {name} ##########\n" + pdf_text(p))
        elif name.lower().endswith(".pptx") and "实验一" in name:
            chunks.append(f"\n########## {name} ##########\n" + ppt_text(p))
    if os.path.exists(SPEC):
        chunks.append("\n########## SysY2022语言定义-V1.pdf ##########\n" + pdf_text(SPEC))
    text = "".join(chunks)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print("written", OUT, len(text))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
