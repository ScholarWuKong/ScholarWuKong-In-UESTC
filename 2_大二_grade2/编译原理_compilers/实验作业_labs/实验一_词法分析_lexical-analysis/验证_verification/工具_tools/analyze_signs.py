# -*- coding: utf-8 -*-
"""列出数字字面量前的 +/- 上下文，辅助确定“负数字面量”的判定策略。"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(LAB, "测试数据_test-data")


def strip_comments(s):
    def repl(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    s = re.sub(r"/\*.*?\*/", repl, s, flags=re.S)
    s = re.sub(r"//[^\n]*", repl, s)
    return s


def main():
    num = re.compile(r"(?:0[xX][0-9a-fA-F.]+(?:[pP][+-]?[0-9]+)?|"
                     r"(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|"
                     r"[0-9]+[eE][+-]?[0-9]+|[0-9]+)")
    hits = []
    for f in sorted(os.listdir(DATA)):
        if not f.endswith(".sy"):
            continue
        s = strip_comments(open(os.path.join(DATA, f), encoding="utf-8", errors="replace").read())
        for i, line in enumerate(s.splitlines(), 1):
            for m in num.finditer(line):
                st = m.start()
                if st > 0 and line[st - 1] in "+-":
                    ctx = line[max(0, st - 15):m.end() + 10].strip()
                    hits.append((f, i, line[st - 1], m.group(0), ctx))
                    # 前一个非空白字符用于判断一元/二元
            # 也检查 + / - 紧邻数字但数字中间有空格的写法
    print("total sign-adjacent numeric literals:", len(hits))
    for h in hits:
        print(f"{h[0]}:{h[1]} sign={h[2]} lit={h[3]} ctx={h[4]!r}")

    print("\n=== all minus signs and following char classes (outside comments) ===")
    import collections
    cls = collections.Counter()
    for f in sorted(os.listdir(DATA)):
        if not f.endswith(".sy"):
            continue
        s = strip_comments(open(os.path.join(DATA, f), encoding="utf-8", errors="replace").read())
        for m in re.finditer(r"-(\s*)(.)", s):
            nxt = m.group(2)
            prev = s[m.start() - 1] if m.start() > 0 else "\n"
            cls[(prev if not prev.isalnum() and prev not in " \t\n" else ("alnum" if prev.isalnum() else "space"), nxt)] += 1
    for k in sorted(cls, key=lambda x: -cls[x]):
        print(repr(k), cls[k])

    print("\n=== exponent-like forms / dots outside numbers ===")
    for f in sorted(os.listdir(DATA)):
        if not f.endswith(".sy"):
            continue
        s = strip_comments(open(os.path.join(DATA, f), encoding="utf-8", errors="replace").read())
        for i, line in enumerate(s.splitlines(), 1):
            if re.search(r"(?<![0-9A-Za-z_])\.(?![0-9])", line):
                print("standalone dot?", f, i, repr(line[:160]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
