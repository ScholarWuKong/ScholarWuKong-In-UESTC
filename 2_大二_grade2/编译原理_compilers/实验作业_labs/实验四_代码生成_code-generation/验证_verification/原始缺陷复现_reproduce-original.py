#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""复核 2026 初始版本的三处环境/词法缺陷（基线的前置缺陷）。

用当前提交源码复制出一份工作副本，仅把对应位置“还原”为初始版本，观察真实报错：
  A. 初始 Makefile：-I/evecode/include/、-L/evecode/libs -lfl -lm 在本地是否存在/可用；
  B. 初始 lrlex.l 的 SINGLE_COMMENT 规则：只有 ("，flex 是否报错；
  C. 仅修 SINGLE_COMMENT、但空白规则不含 \\r 时：CRLF 输入是否报 Unrecognized character。
这些是 基线_baseline 之前就已经修掉的问题，单独留证。
输出：验证_verification/输出_outputs/原始缺陷复现_original-defects/
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
SRC = LAB / "提交_submission"
TESTDATA = LAB / "测试数据_test-data"
OUT = HERE / "输出_outputs" / "原始缺陷复现_original-defects"

ORIGINAL_MAKEFILE = """TARGET := calc
SRC := ast.c genllvm.c lex.yy.c lrparser.tab.c main.c
HDR := ast.h genllvm.h
CFLAGS := -O0 -g -I/evecode/include/
LDFLAGS := -L/evecode/libs -lfl -lm

all: $(TARGET)

$(TARGET): $(SRC) $(HDR)
\tgcc $(CFLAGS) -o $@ $(SRC) $(LDFLAGS)

lrparser.tab.c lrparser.tab.h: lrparser.y
\tbison -d lrparser.y

lex.yy.c: lrlex.l
\tflex -o $@ $<

.PHONY: clean
clean:
\trm -f $(TARGET) lex.yy.c lrparser.tab.c lrparser.tab.h
"""


def run(cmd, cwd=None, timeout=120, stdin_bytes=None):
    p = subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        input=stdin_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
    )
    return {"rc": p.returncode, "out": p.stdout, "err": p.stderr}


def copy_sources(dst):
    dst.mkdir(parents=True, exist_ok=True)
    for name in ["ast.c", "ast.h", "genllvm.c", "genllvm.h", "lrlex.l", "lrparser.y", "main.c"]:
        shutil.copy2(SRC / name, dst / name)


def dec(b):
    return b.decode("utf-8", "replace")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    results = {}

    # ---------------- A. original Makefile ----------------
    ad = OUT / "初始Makefile_original-makefile"
    copy_sources(ad)
    (ad / "Makefile").write_text(ORIGINAL_MAKEFILE, encoding="utf-8")
    r = run(["make"], cwd=ad)
    (ad / "make.stdout.txt").write_text(dec(r["out"]), encoding="utf-8")
    (ad / "make.stderr.txt").write_text(dec(r["err"]), encoding="utf-8")
    results["A_original_makefile"] = {
        "rc": r["rc"],
        "calc_built": (ad / "calc").exists(),
        "evecode_include_exists": Path("/evecode/include").exists(),
        "evecode_libs_exists": Path("/evecode/libs").exists(),
        "stderr_tail": dec(r["err"])[-1200:],
    }

    # ---------------- B. original SINGLE_COMMENT ----------------
    bd = OUT / "初始注释规则_original-comment-rule"
    copy_sources(bd)
    lex = (SRC / "lrlex.l").read_text(encoding="utf-8")
    assert 'SINGLE_COMMENT      ("//".*)' in lex
    bad_lex = lex.replace('SINGLE_COMMENT      ("//".*)', 'SINGLE_COMMENT      ("')
    (bd / "lrlex.l").write_text(bad_lex, encoding="utf-8")
    (bd / "lrlex_original_snippet.txt").write_text(
        "\n".join(bad_lex.splitlines()[14:17]) + "\n", encoding="utf-8"
    )
    rb = run(["flex", "-o", "lex.yy.c", "lrlex.l"], cwd=bd)
    (bd / "flex.stderr.txt").write_text(dec(rb["err"]), encoding="utf-8")
    results["B_original_comment_rule"] = {
        "flex_rc": rb["rc"],
        "stderr": dec(rb["err"]).strip()[-1000:],
    }

    # ---------------- C. old whitespace (no \r) + CRLF input ----------------
    cd = OUT / "不含CR空白_old-whitespace-crlf"
    copy_sources(cd)
    # 还原为不含 \r 的空白规则（SINGLE_COMMENT 已按修复版保留）
    old_ws = lex.replace("[ \\t\\v\\f\\r]\t\t{ count(); }", "[ \\t\\v\\f]\t\t{ count(); }")
    assert old_ws != lex
    (cd / "lrlex.l").write_text(old_ws, encoding="utf-8")
    shutil.copy2(SRC / "Makefile", cd / "Makefile")
    r_make = run(["make"], cwd=cd)
    (cd / "make.stderr.txt").write_text(dec(r_make["err"]), encoding="utf-8")
    original_bytes = (TESTDATA / "01_var_defn2.c").read_bytes()
    crlf_bytes = original_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    lf_bytes = original_bytes.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    crlf_file = cd / "01_var_defn2_crlf.c"
    crlf_file.write_bytes(crlf_bytes)
    lf_file = cd / "01_var_defn2_lf.c"
    lf_file.write_bytes(lf_bytes)
    r_crlf = run([cd / "calc", str(crlf_file)], cwd=cd) if (cd / "calc").exists() else {"rc": None, "out": b"", "err": b""}
    (cd / "crlf.stdout.txt").write_bytes(r_crlf["out"])
    (cd / "crlf.stderr.txt").write_bytes(r_crlf["err"])
    r_lf = run([cd / "calc", str(lf_file)], cwd=cd) if (cd / "calc").exists() else {"rc": None, "out": b"", "err": b""}
    (cd / "lf.stdout.txt").write_bytes(r_lf["out"])
    (cd / "lf.stderr.txt").write_bytes(r_lf["err"])
    results["C_old_whitespace_crlf"] = {
        "make_rc": r_make["rc"],
        "calc_built": (cd / "calc").exists(),
        "testdata_original_is_crlf": b"\r\n" in original_bytes,
        "lf_rc": r_lf["rc"],
        "crlf_rc": r_crlf["rc"],
        "crlf_stdout_empty": r_crlf["out"].strip() == b"",
        "crlf_stderr": dec(r_crlf["err"]).strip(),
    }

    (OUT / "复现结果_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# 初始版本前置缺陷复核\n"]
    lines.append("| 项 | 实际结果 |")
    lines.append("| --- | --- |")
    a = results["A_original_makefile"]
    lines.append(
        "| A 初始 Makefile | exit=%s；calc 生成=%s；/evecode/include 存在=%s；/evecode/libs 存在=%s；stderr 末尾：`%s` |"
        % (a["rc"], a["calc_built"], a["evecode_include_exists"], a["evecode_libs_exists"], a["stderr_tail"].strip().splitlines()[-1][:180] if a["stderr_tail"].strip() else "")
    )
    b = results["B_original_comment_rule"]
    lines.append("| B 初始 SINGLE_COMMENT 规则 | flex exit=%s；`%s` |" % (b["flex_rc"], b["stderr"].replace("\n", " ")[:300]))
    c = results["C_old_whitespace_crlf"]
    lines.append(
        "| C 空白规则不含 \\r + CRLF 输入 | make exit=%s；calc 生成=%s；原始测试数据为 CRLF=%s；LF 输入 exit=%s；CRLF 输入 exit=%s；CRLF stdout 空=%s；stderr=`%s` |"
        % (c["make_rc"], c["calc_built"], c["testdata_original_is_crlf"], c["lf_rc"], c["crlf_rc"], c["crlf_stdout_empty"], c["crlf_stderr"].replace("\n", " ")[:180])
    )
    lines.append("")
    (OUT / "复现结果_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
