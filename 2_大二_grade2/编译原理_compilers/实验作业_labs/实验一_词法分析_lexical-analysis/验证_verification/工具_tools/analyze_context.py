# -*- coding: utf-8 -*-
"""定位可疑字符/数字字面量所在的行，判断其是否位于注释中。"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(LAB, "测试数据_test-data")


def strip_comments(s):
    # 用空格替换注释但保留换行，便于按行定位
    def repl(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    s = re.sub(r"/\*.*?\*/", repl, s, flags=re.S)
    s = re.sub(r"//[^\n]*", repl, s)
    return s


def main():
    allowed = set("0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_ \t\r\n")
    allowed |= set("+-*/%<>=!&|(){}[],;.")
    print("=== .sy characters outside comments that are not in allowed set ===")
    for f in sorted(os.listdir(DATA)):
        if not f.endswith(".sy"):
            continue
        s = open(os.path.join(DATA, f), encoding="utf-8", errors="replace").read()
        code = strip_comments(s)
        for i, line in enumerate(code.splitlines(), 1):
            bad = sorted(set(c for c in line if c not in allowed))
            if bad:
                print(f, i, [hex(ord(c)) for c in bad], repr(line[:200]))

    print("\n=== occurrences of 0-prefixed integer tokens with 8/9 or unusual forms ===")
    for f in sorted(os.listdir(DATA)):
        if not f.endswith(".sy"):
            continue
        s = open(os.path.join(DATA, f), encoding="utf-8", errors="replace").read()
        code = strip_comments(s)
        for i, line in enumerate(code.splitlines(), 1):
            for m in re.finditer(r"(?<![0-9A-Za-z_.])0[0-9]+(?![0-9A-Za-z_.])", line):
                if re.search(r"[89]", m.group(0)):
                    print("0-8/9:", f, i, m.group(0), "|", line.strip()[:160])

    print("\n=== occurrences of ^ or unusual .in chars ===")
    for f in sorted(os.listdir(DATA)):
        if not f.endswith(".in"):
            continue
        s = open(os.path.join(DATA, f), encoding="utf-8", errors="replace").read()
        for i, line in enumerate(s.splitlines(), 1):
            bad = sorted(set(c for c in line if c not in allowed))
            if bad:
                print(f, i, [repr(c) for c in bad], repr(line[:160]))

    print("\n=== .sy files with CRLF / empty / huge ===")
    sizes = []
    for f in sorted(os.listdir(DATA)):
        if f.endswith(".sy"):
            b = open(os.path.join(DATA, f), "rb").read()
            sizes.append((len(b), f))
            if b"\r\n" in b:
                print("CRLF:", f)
    print("largest .sy:", sorted(sizes, reverse=True)[:8])
    print("smallest .sy:", sorted(sizes)[:5])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
