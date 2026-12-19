# -*- coding: utf-8 -*-
"""统计 test-data 的字符与数字字面量形态，供词法分析器设计使用。"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(LAB, "测试数据_test-data")


def main():
    files = sorted(os.listdir(DATA))
    print("total entries:", len(files))
    ext = collections.Counter(os.path.splitext(f)[1] for f in files)
    print("extensions:", dict(ext))
    print(".gitkeep size:", os.path.getsize(os.path.join(DATA, ".gitkeep")))
    chars_in = collections.Counter()
    chars_sy = collections.Counter()
    for f in files:
        p = os.path.join(DATA, f)
        if not os.path.isfile(p):
            continue
        raw = open(p, "rb").read()
        try:
            s = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            print("NON-UTF8:", f, e)
            continue
        if f.endswith(".in"):
            chars_in.update(s)
        elif f.endswith(".sy"):
            chars_sy.update(s)
        nonascii = sorted(set(c for c in s if ord(c) > 127))
        if nonascii:
            print("NONASCII", f, repr("".join(nonascii))[:80])
        if "\r" in s:
            print("HAS-CR", f, s.count("\r"), "CRLF", s.count("\r\n"))

    print("\n--- .in character inventory ---")
    print("".join(sorted(k for k in chars_in if k not in "\r\n")).encode("unicode_escape").decode())
    print("\n--- .sy non-alnum/non-space inventory ---")
    inv = "".join(sorted(k for k in chars_sy if not (k.isalnum() or k.isspace() or k == "_")))
    print(inv.encode("unicode_escape").decode())

    print("\n--- .in previews ---")
    for f in files:
        if not f.endswith(".in"):
            continue
        s = open(os.path.join(DATA, f), encoding="utf-8", errors="replace").read()
        print("###", f, len(s), repr(s[:120]))

    # 粗略抽取数字字面量形态（去注释后）
    tok_re = re.compile(r"0[xX][0-9a-fA-F.]+(?:[pP][+-]?[0-9]+)?|"
                        r"(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|"
                        r"[0-9]+[eE][+-]?[0-9]+|"
                        r"[0-9]+")
    forms = collections.Counter()
    for f in files:
        if not f.endswith(".sy"):
            continue
        s = open(os.path.join(DATA, f), encoding="utf-8", errors="replace").read()
        s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
        s = re.sub(r"//[^\n]*", " ", s)
        for m in tok_re.finditer(s):
            forms[m.group(0)] += 1
    print("\n--- numeric literal forms (unique) ---")
    for k in sorted(forms, key=lambda x: (len(x), x)):
        print(repr(k), forms[k])

    print("\n--- unusual numeric forms / possible issues ---")
    for k in sorted(forms):
        if k.startswith(("0x", "0X")) and ("." in k or "p" in k or "P" in k):
            print("HEXFLOAT:", k)
        elif re.fullmatch(r"0[0-9]+", k):
            print("LEADING-ZERO-INT:", k)
        elif k.startswith("0") and not k.startswith("0."):
            print("ZERO-PREFIXED:", k)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
