# -*- coding: utf-8 -*-
"""生成需要精确控制字节的定向用例：无末尾换行的注释、CRLF、空文件。

普通用例由人工编写；本脚本只负责生成这 4 个特殊字节布局的文件，
所有文件均为 UTF-8（纯 ASCII 内容）。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(os.path.dirname(HERE), "用例_cases")


def write_bytes(name, data):
    path = os.path.join(CASES, name)
    with open(path, "wb") as f:
        f.write(data)
    print("written", name, len(data), "bytes")


def main():
    # 无末尾换行的单行注释（EOF 结束）
    write_bytes("03_line_comment_eof.sy", b"int x; // no newline at EOF")
    # 无末尾换行的块注释（EOF 结束）
    write_bytes("04_block_comment_eof.sy", b"int y; /* comment at EOF */")
    # CRLF 版本：由 07_crlf_lf.sy 逐行替换行尾得到
    with open(os.path.join(CASES, "07_crlf_lf.sy"), "rb") as f:
        lf = f.read()
    crlf = lf.replace(b"\n", b"\r\n")
    write_bytes("07_crlf.sy", crlf)
    # 空文件
    write_bytes("13_empty.sy", b"")


if __name__ == "__main__":
    main()
