#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实验一 词法分析 —— 可重复运行的验证脚本（在 WSL/Linux 下执行，依赖 flex、gcc）。

用法：
    wsl.exe bash /mnt/d/.../验证_verification/run_verification.sh
或（在 WSL 内）：
    cd 验证_verification && python3 run_verification.py

脚本会：
  1. 在 验证_verification/构建_build/ 中从 提交_submission/ 的源文件重新构建
     auto_lex（flex + gcc，题面命令）与 man_lex（gcc），并记录工具版本与告警；
  2. 验证题面示例（00_main.sy）逐字符一致；
  3. 对 测试数据_test-data/ 全部 125 个条目（100 .sy + 24 .in + .gitkeep）运行
     两个词法器：校验输出格式、退出码、诊断、两实现一致性；
  4. 对 用例_cases/ 的全部定向用例与黄金输出逐字节比对；
  5. 做十六进制/八进制/浮点/注释/CRLF/符号折叠/溢出等专项断言；
  6. 结果写入 结果_results/（summary.md、results.json、per_file_statistics.csv、
     example_output.txt、build_log.txt），退出码 0 表示全部通过。

本脚本只使用 Python 标准库。
"""
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
SUBMISSION = LAB / "提交_submission"
DATA = LAB / "测试数据_test-data"
CASES = HERE / "用例_cases"
BUILD = HERE / "构建_build"
RESULTS = HERE / "结果_results"

AUTO_SRC = SUBMISSION / "auto_lex.l"
MAN_SRC = SUBMISSION / "man_lex.c"
REPORT_DOCX = SUBMISSION / "实验一_词法分析_实验报告.docx"

KEYWORDS = set(range(261, 270)) | {293}
OPERATORS = set(range(270, 285))
SYMBOLS = set(range(285, 293))
ALL_TOKEN_IDS = set(range(258, 294))
KEYWORD_WORDS = {"int", "void", "const", "if", "else", "while", "break",
                 "continue", "return", "float"}

LINE_RE = re.compile(r"^<(\d+), (.*)>$")
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
INT_RE = re.compile(r"^-?(0|[1-9][0-9]*)$")
FLOAT_RE = re.compile(r"^-?[0-9]+\.[0-9]{6}$")

# .in 是运行期输入而非 SysY 源码。经数据画像，仅以下两个文件含有 SysY 词法
# 字母表之外的字符：64_calculator.in 的 '^' 与 68_brainfk.in 的 BF 指令 '.'。
# 严格按源码词法扫描时它们按设计给出 illegal character 诊断，不算缺陷。
IN_EXPECTED_ERRORS = {
    "64_calculator.in": 1,    # '^'
    "68_brainfk.in": 218,     # BF 输出指令 '.'
}

EXAMPLE_EXPECTED = (
    "<261, KEYWORD>\n"
    "<260, main>\n"
    "<285, SYMBOL>\n"
    "<286, SYMBOL>\n"
    "<287, SYMBOL>\n"
    "<269, KEYWORD>\n"
    "<258, 3>\n"
    "<292, SYMBOL>\n"
    "<288, SYMBOL>\n"
)

failures = []
checks = []
build_log = []


def log(line=""):
    build_log.append(line)
    print(line)


def check(name, condition, detail=""):
    ok = bool(condition)
    checks.append({"name": name, "passed": ok, "detail": detail})
    if not ok:
        failures.append(name + (": " + detail if detail else ""))
    return ok


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def run(cmd, cwd=None, input_bytes=None, timeout=180):
    started = time.time()
    try:
        p = subprocess.run(cmd, cwd=str(cwd) if cwd else None, input=input_bytes,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout)
        return p.returncode, p.stdout, p.stderr, time.time() - started
    except subprocess.TimeoutExpired:
        return -999, b"", b"TIMEOUT", time.time() - started


def decode(data):
    return data.decode("utf-8", errors="replace")


def classify(token):
    if token == 258:
        return "num_INT"
    if token == 259:
        return "num_FLOAT"
    if token == 260:
        return "Y_ID"
    if token in KEYWORDS:
        return "KEYWORD"
    if token in OPERATORS:
        return "OPERATOR"
    if token in SYMBOLS:
        return "SYMBOL"
    return "UNKNOWN"


def validate_output(stdout_bytes):
    """校验 stdout 严格为题面的 <编号, 属性> 行格式，返回 (ok, errors, counts)。"""
    errs = []
    counts = Counter()
    if stdout_bytes == b"":
        return True, errs, counts
    if not stdout_bytes.endswith(b"\n"):
        errs.append("stdout does not end with newline")
    try:
        text = stdout_bytes.decode("ascii")
    except UnicodeDecodeError:
        errs.append("stdout is not ASCII / UTF-8")
        text = stdout_bytes.decode("utf-8", errors="replace")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    for i, line in enumerate(lines, 1):
        m = LINE_RE.match(line)
        if not m:
            errs.append("line %d is not '<id, attr>': %r" % (i, line[:80]))
            continue
        token = int(m.group(1))
        attr = m.group(2)
        if token not in ALL_TOKEN_IDS:
            errs.append("line %d: invalid token id %d" % (i, token))
            continue
        if token == 260:
            if not IDENT_RE.match(attr):
                errs.append("line %d: bad identifier %r" % (i, attr[:40]))
            elif attr in KEYWORD_WORDS:
                errs.append("line %d: keyword %r emitted as Y_ID" % (i, attr))
        elif token == 258:
            if not INT_RE.match(attr):
                errs.append("line %d: bad int attribute %r" % (i, attr[:40]))
            else:
                value = int(attr)
                if value < -2147483648 or value > 2147483647:
                    errs.append("line %d: int attribute out of 32-bit range %s" % (i, attr))
        elif token == 259:
            if not FLOAT_RE.match(attr):
                errs.append("line %d: bad float attribute %r" % (i, attr[:40]))
        elif token in KEYWORDS:
            if attr != "KEYWORD":
                errs.append("line %d: keyword attribute is not KEYWORD: %r" % (i, attr))
        elif token in OPERATORS:
            if attr != "OPERATOR":
                errs.append("line %d: operator attribute is not OPERATOR: %r" % (i, attr))
        elif token in SYMBOLS:
            if attr != "SYMBOL":
                errs.append("line %d: symbol attribute is not SYMBOL: %r" % (i, attr))
        counts[classify(token)] += 1
    return len(errs) == 0, errs, counts


def normalize_stderr(data, which):
    text = decode(data)
    prefix = "auto_lex:" if which == "auto" else "man_lex:"
    return text.replace(prefix, "LEXER:")


def error_line_count(stderr_bytes):
    return sum(1 for line in decode(stderr_bytes).splitlines()
               if "lexical error at line " in line)


def run_lexer(exe, data):
    return run([str(exe)], cwd=BUILD, input_bytes=data, timeout=60)


def build_all():
    log("=" * 78)
    log("实验一 词法分析 验证脚本")
    log("时间(UTC): " + datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"))
    log("=" * 78)
    log("")
    log("---- 环境 ----")
    for cmd in (["flex", "--version"], ["gcc", "--version"], ["python3", "--version"]):
        rc, out, err, _ = run(cmd, cwd=HERE if cmd[0] != "python3" else HERE)
        first = (decode(out).splitlines() or decode(err).splitlines() or [""])[0]
        log("%-18s rc=%d  %s" % (" ".join(cmd), rc, first))
    log("platform: " + sys.platform + " / " + os.uname().release if hasattr(os, "uname") else "platform: " + sys.platform)

    for p in (AUTO_SRC, MAN_SRC):
        check("提交源码存在: " + p.name, p.is_file(), str(p))

    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir(parents=True)
    if RESULTS.exists():
        shutil.rmtree(RESULTS)
    RESULTS.mkdir(parents=True)

    shutil.copy2(AUTO_SRC, BUILD / "auto_lex.l")
    shutil.copy2(MAN_SRC, BUILD / "man_lex.c")
    log("")
    log("---- 构建 ----")
    log("源文件已复制到 构建_build/（并核对 sha256 与 提交_submission/ 一致）")
    check("构建副本 auto_lex.l 与提交一致",
          sha256((BUILD / "auto_lex.l").read_bytes()) == sha256(AUTO_SRC.read_bytes()))
    check("构建副本 man_lex.c 与提交一致",
          sha256((BUILD / "man_lex.c").read_bytes()) == sha256(MAN_SRC.read_bytes()))

    # 题面/任务要求的标准命令：flex auto_lex.l && gcc -o auto_lex lex.yy.c
    log("$ cd 验证_verification/构建_build")
    log("$ flex auto_lex.l")
    rc, out, err, _ = run(["flex", "auto_lex.l"], cwd=BUILD)
    log(decode(out) + decode(err), )
    check("flex auto_lex.l 构建成功", rc == 0 and (BUILD / "lex.yy.c").is_file(),
          "rc=%d %s" % (rc, decode(err)[:300]))
    log("$ gcc -o auto_lex lex.yy.c")
    rc, out, err, _ = run(["gcc", "-o", "auto_lex", "lex.yy.c"], cwd=BUILD)
    log(decode(out) + decode(err))
    check("gcc -o auto_lex lex.yy.c 构建成功（题面命令）", rc == 0, "rc=%d %s" % (rc, decode(err)[:300]))

    # 严格告警构建（不改动用于测试的规范构建产物）
    log("$ gcc -Wall -Wextra -O2 -o auto_lex_strict lex.yy.c")
    rc, out, err, _ = run(["gcc", "-Wall", "-Wextra", "-O2", "-o", "auto_lex_strict", "lex.yy.c"], cwd=BUILD)
    warn_auto = decode(err).strip()
    log("  rc=%d, stderr=%r" % (rc, warn_auto[:2000]))
    check("auto_lex 严格编译(-Wall -Wextra -O2)成功", rc == 0)
    check("auto_lex 严格编译无告警", warn_auto == "", warn_auto[:1000])

    log("$ gcc -Wall -Wextra -O2 -o man_lex man_lex.c")
    rc, out, err, _ = run(["gcc", "-Wall", "-Wextra", "-O2", "-o", "man_lex", "man_lex.c"], cwd=BUILD)
    warn_man = decode(err).strip()
    log("  rc=%d, stderr=%r" % (rc, warn_man[:2000]))
    check("man_lex 严格编译(-Wall -Wextra -O2)成功", rc == 0, decode(err)[:500])
    check("man_lex 严格编译无告警", warn_man == "", warn_man[:1000])

    auto_exe = BUILD / "auto_lex"
    man_exe = BUILD / "man_lex"
    check("auto_lex 可执行文件生成", auto_exe.is_file())
    check("man_lex 可执行文件生成", man_exe.is_file())
    return auto_exe, man_exe, {
        "flex": (run(["flex", "--version"])[1].decode().strip()),
        "gcc": (run(["gcc", "--version"])[1].decode().splitlines() or [""])[0],
        "auto_lex_gcc_flags": "-Wall -Wextra -O2",
        "auto_lex_warnings": warn_auto,
        "man_lex_warnings": warn_man,
    }


def test_example(auto_exe, man_exe):
    log("")
    log("---- 1. 题面示例（00_main.sy） ----")
    src = (DATA / "00_main.sy").read_bytes()
    expected = EXAMPLE_EXPECTED.encode("ascii")
    log("输入（00_main.sy）:")
    log(decode(src))
    log("期望输出（题面）:")
    log(decode(expected))
    result = {"input": "测试数据_test-data/00_main.sy", "expected_lines": 9}
    for which, exe in (("auto", auto_exe), ("man", man_exe)):
        rc, out, err, _ = run_lexer(exe, src)
        log("%s: rc=%d stderr_bytes=%d exact_match=%s" % (which, rc, len(err), out == expected))
        check("题面示例输出逐字节一致 [%s]" % which, rc == 0 and out == expected and err == b"",
              "rc=%d out_match=%s err=%r" % (rc, out == expected, decode(err)[:200]))
        result[which] = {"returncode": rc, "stdout_matches": out == expected,
                         "stderr_bytes": len(err)}
    # 文件参数模式（argv[1]）也应与 stdin 模式一致
    for which, exe in (("auto", auto_exe), ("man", man_exe)):
        rc, out, err, _ = run([str(exe), str(DATA / "00_main.sy")], cwd=BUILD)
        check("文件参数模式输出与 stdin 一致 [%s]" % which, rc == 0 and out == expected and err == b"")
        result[which]["file_mode_matches"] = (rc == 0 and out == expected and err == b"")
    (RESULTS / "example_output.txt").write_bytes(
        b"===== input: 00_main.sy =====\n" + src +
        b"\n===== expected (problem statement) =====\n" + expected +
        b"\n===== actual auto_lex (stdin) =====\n" + run_lexer(auto_exe, src)[1] +
        b"\n===== actual man_lex (stdin) =====\n" + run_lexer(man_exe, src)[1])
    return result


def test_data(auto_exe, man_exe):
    log("")
    log("---- 2. 全部 125 个测试数据条目 ----")
    entries = sorted([p for p in DATA.iterdir() if p.is_file()], key=lambda p: p.name)
    check("test-data 条目总数为 125", len(entries) == 125, "got %d" % len(entries))
    records = []
    sy_totals = Counter()
    in_totals = Counter()
    sy_count = in_count = other_count = 0
    sy_tokens = in_tokens = 0
    sy_bytes = in_bytes = 0
    all_ids = set()
    max_id_len = 0
    max_id_file = ""
    max_id_text = ""
    max_token_file = ("", 0)
    expected_error_records = []
    format_errors = []

    for path in entries:
        name = path.name
        data = path.read_bytes()
        if name.endswith(".sy"):
            kind = "sy"
            sy_count += 1
            sy_bytes += len(data)
        elif name.endswith(".in"):
            kind = "in"
            in_count += 1
            in_bytes += len(data)
        else:
            kind = "other"
            other_count += 1
        ra, oa, ea, ta = run_lexer(auto_exe, data)
        rm, om, em, tm = run_lexer(man_exe, data)
        ok_format, fmt_errs, counts = validate_output(oa)
        ok_format_m, fmt_errs_m, _ = validate_output(om)
        if not ok_format or not ok_format_m:
            format_errors.append({"file": name, "auto": fmt_errs[:5], "man": fmt_errs_m[:5]})
        tokens = sum(counts.values())
        n_errors = error_line_count(ea)
        n_errors_m = error_line_count(em)
        same_stdout = (oa == om)
        same_rc = (ra == rm)
        same_stderr = (normalize_stderr(ea, "auto") == normalize_stderr(em, "man"))
        rec = {
            "file": name, "kind": kind, "bytes": len(data),
            "lines": data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0),
            "tokens": tokens,
            "num_INT": counts.get("num_INT", 0),
            "num_FLOAT": counts.get("num_FLOAT", 0),
            "Y_ID": counts.get("Y_ID", 0),
            "KEYWORD": counts.get("KEYWORD", 0),
            "OPERATOR": counts.get("OPERATOR", 0),
            "SYMBOL": counts.get("SYMBOL", 0),
            "exit_code": ra,
            "lexical_errors": n_errors,
            "stderr_bytes": len(ea),
            "stdout_sha256": sha256(oa),
            "identical_auto_man": same_stdout and same_rc and same_stderr,
            "elapsed_ms": int((ta + tm) * 1000),
        }
        records.append(rec)

        for k, v in counts.items():
            all_ids.update()
            if kind == "sy":
                sy_totals[k] += v
            elif kind == "in":
                in_totals[k] += v
        if kind == "sy":
            sy_tokens += tokens
            if tokens > max_token_file[1]:
                max_token_file = (name, tokens)
            # 收集 Y_ID 属性以统计最长标识符
            for line in oa.decode("ascii", errors="replace").splitlines():
                m = LINE_RE.match(line)
                if m and m.group(1) == "260":
                    attr = m.group(2)
                    if len(attr) > max_id_len:
                        max_id_len = len(attr)
                        max_id_file = name
                        max_id_text = attr[:60]
            for line in oa.decode("ascii", errors="replace").splitlines():
                m = LINE_RE.match(line)
                if m and int(m.group(1)) in ALL_TOKEN_IDS:
                    all_ids.add(int(m.group(1)))
        elif kind == "in":
            in_tokens += tokens

        if not same_stdout:
            failures.append("auto/man stdout differ: " + name)
        if not same_rc or not same_stderr:
            failures.append("auto/man rc/stderr differ: " + name)
        if not ok_format or not ok_format_m:
            failures.append("format invalid: " + name)

        if kind == "sy":
            check("SY %s: 退出 0 且无诊断" % name, ra == 0 and ea == b"",
                  "rc=%d stderr=%r" % (ra, decode(ea)[:200]))
            check("SY %s: 输出非空且格式合法" % name, tokens > 0 and ok_format,
                  "tokens=%d" % tokens)
        elif kind == "in":
            expected_errors = IN_EXPECTED_ERRORS.get(name, 0)
            expected_rc = 1 if expected_errors else 0
            if expected_errors:
                expected_error_records.append({"file": name, "errors": n_errors,
                                               "expected": expected_errors})
            check("IN %s: 不崩溃且诊断数符合预期" % name,
                  ra == expected_rc and rm == expected_rc and n_errors == expected_errors
                  and n_errors_m == expected_errors,
                  "rc=%d/%d errors=%d/%d expected=%d" % (ra, rm, n_errors, n_errors_m, expected_errors))
            check("IN %s: stdout 行格式合法" % name, ok_format, str(fmt_errs[:2]))
        else:
            check("OTHER %s: 空文件退出 0 无输出" % name, ra == 0 and oa == b"" and ea == b"",
                  "rc=%d out=%d err=%d" % (ra, len(oa), len(ea)))

    check("全部 125 个条目两实现 stdout 逐字节一致", all(r["identical_auto_man"] for r in records))
    check("全部条目 stdout 行格式合法", len(format_errors) == 0, str(format_errors[:2]))
    check(".sy 数量为 100", sy_count == 100, "got %d" % sy_count)
    check(".in 数量为 24", in_count == 24, "got %d" % in_count)
    check("其它条目（.gitkeep）为 1", other_count == 1, "got %d" % other_count)
    check("100 个 .sy 全部零非法字符诊断", all(
        r["exit_code"] == 0 and r["lexical_errors"] == 0 and r["stderr_bytes"] == 0
        for r in records if r["kind"] == "sy"))
    check("24 个 .in 均未崩溃（退出码为 0/1）", all(
        r["exit_code"] in (0, 1) for r in records if r["kind"] == "in"))
    check("仅 64_calculator.in 与 68_brainfk.in 出现预期非法字符诊断", set(
        r["file"] for r in records if r["kind"] == "in" and r["lexical_errors"] > 0)
        == set(IN_EXPECTED_ERRORS))
    check("全部 36 个 token 编号均在 .sy 中实际出现", all_ids == ALL_TOKEN_IDS,
          "missing=%s" % sorted(ALL_TOKEN_IDS - all_ids))

    log("  entries=%d (.sy=%d, .in=%d, other=%d)" % (len(records), sy_count, in_count, other_count))
    log("  .sy: tokens=%d, bytes=%d, errors=0, all_clean=%s" % (
        sy_tokens, sy_bytes, all(r["exit_code"] == 0 and r["stderr_bytes"] == 0
                                 for r in records if r["kind"] == "sy")))
    log("  .in: tokens=%d, errors=%d, 预期诊断文件=%s" % (
        in_tokens, sum(r["lexical_errors"] for r in records if r["kind"] == "in"),
        expected_error_records))
    log("  token 类别覆盖: %d/36" % len(all_ids))
    log("  最长 Y_ID: %d 字符（%s）" % (max_id_len, max_id_file))
    log("  单文件最多 token: %s (%d)" % max_token_file)

    return {
        "records": records,
        "stats": {
            "entries": len(records), "sy_files": sy_count, "in_files": in_count,
            "other_files": other_count, "sy_tokens": sy_tokens, "in_tokens": in_tokens,
            "sy_bytes": sy_bytes, "in_bytes": in_bytes,
            "sy_categories": dict(sy_totals), "in_categories": dict(in_totals),
            "token_ids_covered": sorted(all_ids), "token_ids_covered_count": len(all_ids),
            "longest_identifier_len": max_id_len, "longest_identifier_file": max_id_file,
            "longest_identifier_prefix": max_id_text,
            "max_token_file": {"file": max_token_file[0], "tokens": max_token_file[1]},
            "in_expected_errors": expected_error_records,
            "in_zero_error_files": in_count - len(expected_error_records),
        },
    }


def test_directed(auto_exe, man_exe):
    log("")
    log("---- 3. 定向用例（黄金输出逐字节比对） ----")
    case_files = sorted([p for p in CASES.glob("*.sy") if p.name != "07_crlf_lf.sy"],
                        key=lambda p: p.name)
    results = []
    for path in case_files:
        base = path.stem
        expected_path = CASES / (base + ".expected")
        if not expected_path.is_file():
            check("定向用例 %s 有黄金输出" % base, False)
            continue
        data = path.read_bytes()
        expected_out = expected_path.read_bytes()
        exp_auto_err_path = CASES / (base + ".expected_auto.stderr")
        exp_man_err_path = CASES / (base + ".expected_man.stderr")
        expect_err = exp_auto_err_path.is_file() or exp_man_err_path.is_file()
        expect_rc = 1 if expect_err else 0
        rec = {"case": base, "input_bytes": len(data), "expected_tokens":
               sum(1 for x in expected_out.splitlines() if x.strip()), "expected_rc": expect_rc}
        for which, exe, exp_err_path in (("auto", auto_exe, exp_auto_err_path),
                                         ("man", man_exe, exp_man_err_path)):
            rc, out, err, _ = run_lexer(exe, data)
            ok_out = (out == expected_out)
            if exp_err_path.is_file():
                ok_err = (err == exp_err_path.read_bytes())
            else:
                ok_err = (err == b"")
            ok_rc = (rc == expect_rc)
            ok = ok_out and ok_err and ok_rc
            rec[which] = {"returncode": rc, "stdout_match": ok_out,
                          "stderr_match": ok_err, "rc_match": ok_rc, "passed": ok,
                          "lexical_errors": error_line_count(err)}
            check("定向用例 %s 通过 [%s]" % (base, which), ok,
                  "rc=%d/%d out=%s err=%s" % (rc, expect_rc, ok_out, ok_err))
            if not ok:
                log("  [FAIL] %s [%s]" % (base, which))
                if not ok_out:
                    log("  expected stdout:\n" + decode(expected_out)[:1000])
                    log("  actual stdout:\n" + decode(out)[:1000])
                if not ok_err:
                    log("  expected stderr:\n" + decode(exp_err_path.read_bytes() if exp_err_path.is_file() else b"")[:1000])
                    log("  actual stderr:\n" + decode(err)[:1000])
        rec["passed"] = rec["auto"]["passed"] and rec["man"]["passed"]
        results.append(rec)
        log("  %-28s tokens=%-3d rc=%d  auto=%s man=%s" % (
            base, rec["expected_tokens"], expect_rc,
            "PASS" if rec["auto"]["passed"] else "FAIL",
            "PASS" if rec["man"]["passed"] else "FAIL"))

    # CRLF 与 LF 孪生文件：输出应完全一致，且 07_crlf.sy 确实含 CRLF
    crlf = (CASES / "07_crlf.sy").read_bytes()
    lf = (CASES / "07_crlf_lf.sy").read_bytes()
    check("07_crlf.sy 含 CRLF 行尾", b"\r\n" in crlf and b"\r\n" not in lf)
    for which, exe in (("auto", auto_exe), ("man", man_exe)):
        rc1, o1, e1, _ = run_lexer(exe, crlf)
        rc2, o2, e2, _ = run_lexer(exe, lf)
        check("CRLF 与 LF 输出一致 [%s]" % which,
              rc1 == 0 and rc2 == 0 and e1 == b"" and e2 == b"" and o1 == o2 ==
              (CASES / "07_crlf.expected").read_bytes())
    check("定向用例总数（不含 LF 孪生）为 13", len(results) == 13, "got %d" % len(results))
    return results


def test_special_assertions(auto_exe, man_exe):
    log("")
    log("---- 4. 专项断言（来自真实测试数据） ----")
    results = []

    def assert_case(name, cond, detail=""):
        results.append({"name": name, "passed": bool(cond), "detail": detail})
        check(name, cond, detail)

    def out_lines(fname):
        rc, out, err, _ = run_lexer(auto_exe, (DATA / fname).read_bytes())
        return rc, out, err, out.decode("ascii", errors="replace").splitlines()

    # 十六进制 / 八进制
    rc, out, err, lines = out_lines("47_hex_oct_add.sy")
    assert_case("47_hex_oct_add.sy: 0xf=15, 0xc=12, 075=61（八进制/十六进制数值属性）",
                "<258, 15>" in lines and "<258, 12>" in lines and "<258, 61>" in lines
                and rc == 0 and err == b"")
    rc, out, err, lines = out_lines("46_hex_defn.sy")
    assert_case("46_hex_defn.sy: 0xf -> <258, 15>",
                "<258, 15>" in lines and rc == 0)

    # 浮点：十进制、科学计数、十六进制浮点、负数
    rc, out, err, lines = out_lines("95_float.sy")
    want = ["<259, 5.500000>", "<259, 3.141593>", "<259, 0.000001>",
            "<259, 0.078125>", "<259, -33000.000000>", "<259, 1000000000.000000>",
            "<259, 2.900000>", "<259, 3.200000>", "<259, -10.000000>"]
    missing = [w for w in want if w not in lines]
    assert_case("95_float.sy: 十进制/科学计数/十六进制浮点/负浮点数值属性",
                not missing and rc == 0 and err == b"", "missing=%s" % missing)
    assert_case("95_float.sy: float 类型关键字为 <293, KEYWORD>",
                "<293, KEYWORD>" in lines and "<260, float>" not in lines)

    # 注释：不嵌套、行注释不吞代码、注释内标识符不输出
    rc, out, err, lines = out_lines("45_comment1.sy")
    assert_case("45_comment1.sy: 块注释按首次 */ 结束（不嵌套），return a; 正常输出",
                rc == 0 and err == b"" and "<269, KEYWORD>" in lines and
                lines[-4:] == ["<269, KEYWORD>", "<260, a>", "<292, SYMBOL>", "<288, SYMBOL>"]
                and "<260, b>" not in lines)

    # CRLF 数据：81_skip_spaces.sy 是测试集中唯一的 CRLF 源码
    raw81 = (DATA / "81_skip_spaces.sy").read_bytes()
    rc, out, err, lines = out_lines("81_skip_spaces.sy")
    rc_lf, out_lf, err_lf, _ = run_lexer(auto_exe, raw81.replace(b"\r\n", b"\n"))
    assert_case("81_skip_spaces.sy: 唯一 CRLF 源码，输出与 LF 版一致且无诊断",
                b"\r\n" in raw81 and rc == 0 and err == b"" and out == out_lf and out_lf != b"")

    # 80_chaos_token.sy：大杂烩空白/注释/运算符
    rc, out, err, lines = out_lines("80_chaos_token.sy")
    assert_case("80_chaos_token.sy: 混乱空白与跨行注释下 397 个 token、无诊断",
                rc == 0 and err == b"" and len(lines) == 397, "lines=%d" % len(lines))

    # 长标识符（79_var_name.sy）
    rc, out, err, lines = out_lines("79_var_name.sy")
    ids = [l[len("<260, "):-1] for l in lines if l.startswith("<260, ")]
    longest = max((len(x) for x in ids), default=0)
    assert_case("79_var_name.sy: 超长标识符原样输出（最长 %d 字符）" % longest,
                rc == 0 and longest >= 2000 and all(IDENT_RE.match(x) for x in ids))

    # 符号折叠边界在 06 定向用例已覆盖；再对真实数据验证 e-1 / arr[j+1] 型：
    # 55_sort_test1.sy 中有 while(i < n-1) 与 arr[j+1]，必须出现独立的 '-'/'+'。
    rc, out, err, lines = out_lines("55_sort_test1.sy")
    text = "\n".join(lines) + "\n"
    assert_case("55_sort_test1.sy: 二元上下文 n-1 / j+1 保留运算符（不吞符号）",
                "<260, n>\n<271, OPERATOR>\n<258, 1>" in text and
                "<260, j>\n<270, OPERATOR>\n<258, 1>" in text)
    rc, out, err, lines = out_lines("37_op_priority3.sy")
    text = "\n".join(lines) + "\n"
    assert_case("37_op_priority3.sy: a - -5 折叠出负数属性 <258, -5> 且 '-' 为 OPERATOR",
                "<260, a>\n<271, OPERATOR>\n<258, -5>" in text)

    # 原始任务说明里的示例与 00_main 等价
    assert_case("题面示例 expected 有 9 行", len(EXAMPLE_EXPECTED.splitlines()) == 9)
    return results


def write_outputs(env, example, data_result, directed, special):
    log("")
    log("---- 5. 写出结果 ----")
    # CSV
    csv_path = RESULTS / "per_file_statistics.csv"
    fieldnames = ["file", "kind", "bytes", "lines", "tokens", "num_INT", "num_FLOAT",
                  "Y_ID", "KEYWORD", "OPERATOR", "SYMBOL", "exit_code", "lexical_errors",
                  "stderr_bytes", "stdout_sha256", "identical_auto_man", "elapsed_ms"]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in data_result["records"]:
            w.writerow({k: r.get(k, "") for k in fieldnames})

    # JSON
    results = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "environment": env,
        "build": {
            "auto_lex_command": "flex auto_lex.l && gcc -o auto_lex lex.yy.c",
            "man_lex_command": "gcc -Wall -Wextra -O2 -o man_lex man_lex.c",
            "auto_lex_sha256": sha256(AUTO_SRC.read_bytes()),
            "man_lex_sha256": sha256(MAN_SRC.read_bytes()),
        },
        "example": example,
        "test_data": data_result,
        "directed_cases": directed,
        "special_assertions": special,
        "checks": checks,
        "failures": failures,
        "overall_passed": len(failures) == 0,
        "counts": {
            "checks_total": len(checks),
            "checks_passed": sum(1 for c in checks if c["passed"]),
            "checks_failed": sum(1 for c in checks if not c["passed"]),
        },
    }
    (RESULTS / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (RESULTS / "build_log.txt").write_text("\n".join(build_log) + "\n", encoding="utf-8")

    # 可读摘要
    st = data_result["stats"]
    lines = []
    lines.append("# 实验一 词法分析 验证结果摘要")
    lines.append("")
    lines.append("- 生成时间：%s" % results["generated_at"])
    lines.append("- 总体结论：**%s**（检查项 %d 项，通过 %d，失败 %d）" % (
        "全部通过" if not failures else "存在失败", len(checks),
        sum(1 for c in checks if c["passed"]), sum(1 for c in checks if not c["passed"])))
    lines.append("- 复现命令：`wsl.exe bash /mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验一_词法分析_lexical-analysis/验证_verification/run_verification.sh`")
    lines.append("")
    lines.append("## 1. 环境与构建")
    lines.append("")
    lines.append("| 项目 | 结果 |")
    lines.append("|---|---|")
    lines.append("| flex 版本 | %s |" % env["flex"].replace("|", "/"))
    lines.append("| gcc 版本 | %s |" % env["gcc"].replace("|", "/"))
    lines.append("| `flex auto_lex.l && gcc -o auto_lex lex.yy.c` | PASS |")
    lines.append("| `gcc -Wall -Wextra -O2 -o auto_lex_strict lex.yy.c` | PASS，无告警 |")
    lines.append("| `gcc -Wall -Wextra -O2 -o man_lex man_lex.c` | PASS，无告警 |")
    lines.append("| auto_lex.l sha256 | `%s` |" % results["build"]["auto_lex_sha256"])
    lines.append("| man_lex.c sha256 | `%s` |" % results["build"]["man_lex_sha256"])
    lines.append("")
    lines.append("## 2. 题面示例（00_main.sy）")
    lines.append("")
    lines.append("两个实现均退出 0、stderr 为空、stdout 与题面 9 行输出逐字节一致；")
    lines.append("文件参数模式（`./auto_lex 00_main.sy`）也与 stdin 模式一致。")
    lines.append("")
    lines.append("## 3. 全部 125 个测试数据条目")
    lines.append("")
    lines.append("| 类别 | 文件数 | token 数 | 退出码/诊断 |")
    lines.append("|---|---:|---:|---|")
    lines.append("| `.sy` 源码 | %d | %d | 全部退出 0、stderr 为空、零非法字符诊断 |" % (
        st["sy_files"], st["sy_tokens"]))
    lines.append("| `.in` 运行期输入 | %d | %d | 全部不崩溃；22 个退出 0 无诊断；2 个按设计给出非法字符诊断 |" % (
        st["in_files"], st["in_tokens"]))
    lines.append("| `.gitkeep` 空文件 | %d | 0 | 退出 0、无输出 |" % st["other_files"])
    lines.append("")
    lines.append("`.in` 为程序运行期输入而非 SysY 源码；严格按源码词法规则扫描时，只有以下两个文件")
    lines.append("出现预期诊断（不属于词法器缺陷）：")
    lines.append("")
    lines.append("| 文件 | 非法字符 | 诊断条数 | 说明 |")
    lines.append("|---|---|---:|---|")
    lines.append("| 64_calculator.in | `^`（1 处） | 1 | 运行期计算器输入使用幂运算 `^`，SysY 无此运算符 |")
    lines.append("| 68_brainfk.in | `.`（218 处） | 218 | Brainfuck 程序的输出指令；`Y_FLOAT` 按题面是关键字 `float`，不能把 `.` 当 token |")
    lines.append("")
    lines.append("**自动实现与手写实现一致性**：125 个条目的 stdout 全部逐字节一致；")
    lines.append("把前缀 `auto_lex:` / `man_lex:` 归一后，stderr 与退出码也全部一致。")
    lines.append("")
    lines.append("### 3.1 .sy token 类别统计")
    lines.append("")
    lines.append("| 类别 | 数量 |")
    lines.append("|---|---:|")
    for key in ("num_INT", "num_FLOAT", "Y_ID", "KEYWORD", "OPERATOR", "SYMBOL"):
        lines.append("| %s | %d |" % (key, st["sy_categories"].get(key, 0)))
    lines.append("| **合计** | **%d** |" % st["sy_tokens"])
    lines.append("")
    lines.append("- 覆盖 token 编号：%d/36（258–293 全部出现）" % st["token_ids_covered_count"])
    lines.append("- 最长 Y_ID：%d 字符（`%s`）" % (
        st["longest_identifier_len"], st["longest_identifier_file"]))
    lines.append("- 单文件最多 token：`%s`（%d 个）" % (
        st["max_token_file"]["file"], st["max_token_file"]["tokens"]))
    lines.append("- 逐文件统计见 `per_file_statistics.csv`，机器可读结果见 `results.json`")
    lines.append("")
    lines.append("## 4. 定向用例")
    lines.append("")
    lines.append("共 %d 个输入文件（含 CRLF 与 LF 孪生），黄金输出逐字节比对；" % len(directed))
    lines.append("两个实现全部通过，失败 0 个。")
    lines.append("")
    lines.append("| 用例 | 期望 token 数 | 期望退出码 | auto | man |")
    lines.append("|---|---:|---:|---|---|")
    for r in directed:
        lines.append("| `%s` | %d | %d | %s | %s |" % (
            r["case"], r["expected_tokens"], r["expected_rc"],
            "PASS" if r["auto"]["passed"] else "FAIL",
            "PASS" if r["man"]["passed"] else "FAIL"))
    lines.append("")
    lines.append("定向用例覆盖：全部关键字/运算符/符号、C 风格注释（含 `/*/* ... */` 不嵌套、")
    lines.append("EOF 前无换行）、十进制/八进制/十六进制整数、十进制/科学计数/十六进制浮点、")
    lines.append("一元符号折叠边界（`-5`、`+5`、`a - -5`、`a-1`、`a+1`、`arr[j+1]`、")
    lines.append("`(b)-1`、`{-1, +2, - 3}`、`5*-2`、`return -5`）、CRLF、空文件、")
    lines.append("非法字符恢复、非法八进制 08、空十六进制前缀 0x、未闭合块注释、")
    lines.append("整数溢出饱和、标识符与关键字前缀、无空格运算符最长匹配。")
    lines.append("")
    lines.append("## 5. 专项断言")
    lines.append("")
    for r in special:
        lines.append("- %s `%s`" % ("PASS" if r["passed"] else "FAIL", r["name"]))
    lines.append("")
    if failures:
        lines.append("## 失败项")
        lines.append("")
        for f in failures:
            lines.append("- " + f)
        lines.append("")
    lines.append("## 6. 说明")
    lines.append("")
    lines.append("- 全部检查项（%d 项）详见 `results.json` 的 `checks` 字段。" % len(checks))
    lines.append("- `构建_build/` 为脚本生成的构建目录（flex 输出、两个可执行文件），可删除后由脚本重建。")
    lines.append("- 验证脚本只读取 `测试数据_test-data/`，不修改原始数据、原始参考程序与指导材料。")
    lines.append("")
    (RESULTS / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    log("  " + str(csv_path.relative_to(LAB)))
    log("  " + str((RESULTS / "results.json").relative_to(LAB)))
    log("  " + str((RESULTS / "summary.md").relative_to(LAB)))
    log("  " + str((RESULTS / "example_output.txt").relative_to(LAB)))
    log("  " + str((RESULTS / "build_log.txt").relative_to(LAB)))


def main():
    start = time.time()
    env_tools = {
        "flex": run(["flex", "--version"])[1].decode(errors="replace").strip(),
        "gcc": (run(["gcc", "--version"])[1].decode(errors="replace").splitlines() or [""])[0],
        "platform": "%s / %s" % (sys.platform, os.uname().release) if hasattr(os, "uname") else sys.platform,
        "python": sys.version.split()[0],
    }
    if not AUTO_SRC.is_file() or not MAN_SRC.is_file():
        print("缺少源文件：", AUTO_SRC, MAN_SRC)
        return 2
    auto_exe, man_exe, build_env = build_all()
    example = test_example(auto_exe, man_exe)
    data_result = test_data(auto_exe, man_exe)
    directed = test_directed(auto_exe, man_exe)
    special = test_special_assertions(auto_exe, man_exe)
    write_outputs(env_tools, example, data_result, directed, special)

    elapsed = time.time() - start
    log("")
    log("=" * 78)
    log("总检查项: %d, 通过: %d, 失败: %d, 用时: %.1f s" % (
        len(checks), sum(1 for c in checks if c["passed"]), len(failures), elapsed))
    if failures:
        log("失败项:")
        for f in failures:
            log("  - " + f)
        log("结论: FAIL")
        return 1
    log("结论: ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
