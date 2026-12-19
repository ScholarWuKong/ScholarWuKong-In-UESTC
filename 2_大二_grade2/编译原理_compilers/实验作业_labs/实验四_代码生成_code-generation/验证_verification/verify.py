#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验四「代码生成」可重复验证脚本（在 WSL Ubuntu 中运行）。

做的事情：
  1. 在 提交_submission/ 中用 Makefile 构建 calc。
  2. 对 测试数据_test-data/ 中全部 25 个 .c 样例运行 calc，检查生成的 LLVM IR：
       - opt -passes=verify 与 llvm-as 语法/验证器检查；
       - 与验证目录内 runtime_putint.c 链接后用 lli 执行；
       - 用 clang 编译原 C 样例（注入 putint 声明并链接同一 runtime）得到参考语义；
       - 比较 lli 与原 C 的退出码和 stdout；
       - 与原始期望 .ll 做规范化文本比较并保存 unified diff；
       - 单独校验原始期望 .ll 能否通过 llvm-as（诚实记录期望文件本身的问题）。
  3. 健壮性测试：CRLF、注释、空白、stdin/文件参数、非法字符与未终止结构诊断等。
  4. 只读校验：记录测试数据 SHA-256，运行前后必须一致。
  5. 生成机器可读 JSON/TSV 与中文 Markdown 摘要。

用法（在实验目录或任意目录均可）：
    bash 验证_verification/verify.sh
    bash 验证_verification/verify.sh --out 验证_verification/输出_outputs/基线_baseline --label 基线
"""
import argparse
import difflib
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
SUBMISSION = LAB / "提交_submission"
TESTDATA = LAB / "测试数据_test-data"
RUNTIME_C = HERE / "runtime_putint.c"
RUNTIME_H = HERE / "runtime_putint.h"

REQUIRED_API = [
    "genArithmeticExpr",
    "genLogicExpr",
    "genAssignStmt",
    "genIfStmt",
    "genWhileStmt",
]


def run(cmd, cwd=None, timeout=60, stdin_bytes=None):
    """Run a command, never raise on non-zero exit; return rc/out/err bytes."""
    try:
        p = subprocess.run(
            [str(c) for c in cmd],
            cwd=str(cwd) if cwd else None,
            input=stdin_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        return {"rc": p.returncode, "out": p.stdout, "err": p.stderr}
    except subprocess.TimeoutExpired as exc:
        return {
            "rc": 124,
            "out": exc.stdout or b"",
            "err": (exc.stderr or b"") + b"\n[TIMEOUT]",
        }
    except FileNotFoundError as exc:
        return {"rc": 127, "out": b"", "err": ("[not found] %s\n" % exc).encode()}


def dec(data):
    return data.decode("utf-8", "replace")


def first_line(data):
    s = dec(data).strip()
    return s.splitlines()[0] if s else ""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tool_version(cmd):
    r = run(cmd + ["--version"], timeout=15)
    return first_line(r["out"] + r["err"]) or "(not available)"


def norm_ir_lines(data):
    """Normalize only line endings / trailing spaces / trailing blank lines."""
    text = dec(data).replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.rstrip() for ln in text.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def one_line(data, limit=80):
    s = dec(data).strip().replace("\n", "\\n").replace("\r", "\\r")
    if not s:
        return "(空)"
    return s if len(s) <= limit else s[: limit - 1] + "…"


def main():
    ap = argparse.ArgumentParser(description="实验四 代码生成 验证脚本")
    ap.add_argument(
        "--out",
        default=str(HERE / "输出_outputs" / "最终_final"),
        help="结果输出目录（默认：验证_verification/输出_outputs/最终_final）",
    )
    ap.add_argument("--label", default="最终_final", help="本次运行标签")
    ap.add_argument("--skip-build", action="store_true", help="跳过 make，直接使用已有 calc")
    ap.add_argument("--baseline-json", default="", help="基线 汇总_summary.json，用于对比")
    ap.add_argument("--summary", default="", help="额外写一份摘要 Markdown 到该路径")
    args = ap.parse_args()

    out = Path(args.out)
    if not out.is_absolute():
        out = (Path.cwd() / out).resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    samples_dir = out / "样例_samples"
    expected_dir = out / "预期校验_expected-check"
    diff_dir = out / "差异_diffs"
    runtime_dir = out / "运行时_runtime"
    robust_dir = out / "健壮性_robustness"
    for d in (samples_dir, expected_dir, diff_dir, runtime_dir, robust_dir):
        d.mkdir(parents=True, exist_ok=True)

    started = time.strftime("%Y-%m-%d %H:%M:%S %z")
    report = {
        "label": args.label,
        "started": started,
        "lab_dir": str(LAB),
        "out_dir": str(out),
        "tools": {},
        "build": {},
        "expected_ir": {},
        "samples": [],
        "robustness": [],
        "testdata_integrity": {},
    }

    # ------------------------------------------------------------------ tools
    tool_cmds = {
        "make": ["make"],
        "gcc": ["gcc"],
        "flex": ["flex"],
        "bison": ["bison"],
        "clang": ["clang"],
        "opt": ["opt"],
        "llvm-as": ["llvm-as"],
        "llvm-link": ["llvm-link"],
        "lli": ["lli"],
        "nm": ["nm"],
    }
    for name, cmd in tool_cmds.items():
        report["tools"][name] = tool_version(cmd)

    # ---------------------------------------------------- test data hash (read-only)
    testdata_files = sorted(p for p in TESTDATA.iterdir() if p.is_file())
    before_hashes = {p.name: sha256(p) for p in testdata_files}
    crlf_files = [p.name for p in testdata_files if b"\r\n" in p.read_bytes()]
    report["testdata_format"] = {
        "file_count": len(testdata_files),
        "crlf_file_count": len(crlf_files),
        "all_crlf": len(crlf_files) == len(testdata_files),
    }
    (expected_dir / "测试数据_sha256_before.txt").write_text(
        "\n".join("%s  %s" % (h, n) for n, h in before_hashes.items()) + "\n",
        encoding="utf-8",
    )

    # ------------------------------------------------------------------ build
    if not args.skip_build:
        clean = run(["make", "-C", str(SUBMISSION), "clean"], timeout=60)
        build = run(["make", "-C", str(SUBMISSION)], timeout=300)
        (out / "构建日志_build.log").write_text(
            "$ make -C 提交_submission clean\n"
            + dec(clean["out"] + clean["err"])
            + "\n$ make -C 提交_submission\n"
            + dec(build["out"] + build["err"]),
            encoding="utf-8",
        )
    else:
        build = {"rc": 0, "out": b"", "err": b""}
        (out / "构建日志_build.log").write_text("(skipped build)\n", encoding="utf-8")
    report["build"] = {
        "command": "make -C 提交_submission clean && make -C 提交_submission",
        "exit": build["rc"],
        "calc_exists": (SUBMISSION / "calc").exists(),
        "log": str(out / "构建日志_build.log"),
    }
    if build["rc"] != 0 or not (SUBMISSION / "calc").exists():
        print("[FAIL] build failed; see", out / "构建日志_build.log")
        (out / "汇总_summary.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return 1
    calc = SUBMISSION / "calc"

    # ------------------------------------------------------------- runtime
    rt_bc = runtime_dir / "runtime_putint.bc"
    rt_ll = runtime_dir / "runtime_putint.ll"
    r_rt = run(
        ["clang", "-O0", "-emit-llvm", "-S", str(RUNTIME_C), "-o", str(rt_ll)],
        timeout=60,
    )
    r_rt2 = run(["clang", "-O0", "-emit-llvm", "-c", str(RUNTIME_C), "-o", str(rt_bc)], timeout=60)
    if r_rt["rc"] != 0 or r_rt2["rc"] != 0:
        print("[FAIL] runtime compile failed")
        print(dec(r_rt["err"]) + dec(r_rt2["err"]))
        return 1

    c_files = sorted(TESTDATA.glob("*.c"))
    names = [p.stem for p in c_files]

    # --------------------------------------------- expected .ll validation
    expected_summary = {}
    for name in names:
        exp_path = TESTDATA / (name + ".ll")
        r_opt = run(["opt", "-passes=verify", "-disable-output", str(exp_path)], timeout=30)
        r_as = run(["llvm-as", str(exp_path), "-o", str(expected_dir / (name + ".bc"))], timeout=30)
        err = dec(r_opt["err"]) + dec(r_as["err"])
        valid = r_opt["rc"] == 0 and r_as["rc"] == 0
        expected_summary[name] = {"valid": valid, "error": err.strip()}
        (expected_dir / (name + ".stderr")).write_text(err, encoding="utf-8")
    report["expected_ir"] = expected_summary

    # -------------------------------------------------------- sample loop
    details = []
    for cfile in c_files:
        name = cfile.stem
        exp_path = TESTDATA / (name + ".ll")
        exp_bytes = exp_path.read_bytes()
        c_src = cfile.read_bytes()

        r_calc = run([calc, str(cfile)], timeout=30)
        gen_path = samples_dir / (name + ".ll")
        gen_path.write_bytes(r_calc["out"])
        (samples_dir / (name + ".stderr")).write_bytes(r_calc["err"])
        gen_bytes = r_calc["out"]

        r_opt = run(["opt", "-passes=verify", "-disable-output", str(gen_path)], timeout=30)
        r_as = run(["llvm-as", str(gen_path), "-o", str(samples_dir / (name + ".bc"))], timeout=30)
        ir_err = dec(r_opt["err"]) + dec(r_as["err"])
        (samples_dir / (name + ".ir-check.stderr")).write_text(ir_err, encoding="utf-8")
        ir_valid = r_opt["rc"] == 0 and r_as["rc"] == 0

        linked_bc = samples_dir / (name + ".linked.bc")
        r_link = {"rc": None, "out": b"", "err": b""}
        r_lli = {"rc": None, "out": b"", "err": b""}
        if ir_valid:
            r_link = run(
                ["llvm-link", str(samples_dir / (name + ".bc")), str(rt_bc), "-o", str(linked_bc)],
                timeout=30,
            )
            if r_link["rc"] == 0:
                r_lli = run(["lli", str(linked_bc)], timeout=20)

        # reference semantics: compile original C with putint declared + same runtime
        ref_exe = samples_dir / (name + ".c-ref")
        r_cc = run(
            [
                "clang",
                "-std=gnu11",
                "-O0",
                "-w",
                "-include",
                str(RUNTIME_H),
                str(cfile),
                str(RUNTIME_C),
                "-o",
                str(ref_exe),
            ],
            timeout=60,
        )
        r_ref = {"rc": None, "out": b"", "err": b""}
        if r_cc["rc"] == 0:
            r_ref = run([ref_exe], timeout=20)

        exp_lines = norm_ir_lines(exp_bytes)
        gen_lines = norm_ir_lines(gen_bytes)
        text_equal = exp_lines == gen_lines
        diff_lines = list(
            difflib.unified_diff(
                exp_lines,
                gen_lines,
                fromfile="expected/%s.ll" % name,
                tofile="generated/%s.ll" % name,
                lineterm="",
            )
        )
        added = sum(1 for l in diff_lines if l.startswith("+") and not l.startswith("+++"))
        removed = sum(1 for l in diff_lines if l.startswith("-") and not l.startswith("---"))
        diff_path = diff_dir / (name + ".diff")
        diff_path.write_text("\n".join(diff_lines) + ("\n" if diff_lines else ""), encoding="utf-8")

        uses_putint = b"putint" in c_src
        has_decl = b"declare i32 @putint(i32)" in gen_bytes
        exp_has_decl = b"declare i32 @putint(i32)" in exp_bytes

        semantic_ok = (
            r_lli["rc"] is not None
            and r_ref["rc"] is not None
            and r_lli["rc"] == r_ref["rc"]
            and r_lli["out"] == r_ref["out"]
        )

        detail = {
            "name": name,
            "calc_rc": r_calc["rc"],
            "calc_stderr": dec(r_calc["err"]).strip(),
            "ir_opt_rc": r_opt["rc"],
            "ir_as_rc": r_as["rc"],
            "ir_valid": ir_valid,
            "ir_error": ir_err.strip(),
            "link_rc": r_link["rc"],
            "lli_rc": r_lli["rc"],
            "lli_stdout": dec(r_lli["out"]),
            "lli_stderr": dec(r_lli["err"]).strip(),
            "cc_rc": r_cc["rc"],
            "ref_rc": r_ref["rc"],
            "ref_stdout": dec(r_ref["out"]),
            "semantic_ok": semantic_ok,
            "expected_ir_valid": expected_summary[name]["valid"],
            "text_equal": text_equal,
            "diff_added": added,
            "diff_removed": removed,
            "uses_putint": uses_putint,
            "generated_has_putint_decl": has_decl,
            "expected_has_putint_decl": exp_has_decl,
            "diff_file": str(diff_path.relative_to(out)),
        }
        details.append(detail)

    report["samples"] = details

    # ------------------------------------------------------ robustness tests
    robust = []

    def add_robust(case_id, goal, passed, detail, extra=None):
        row = {"id": case_id, "goal": goal, "passed": bool(passed), "detail": detail}
        if extra:
            row.update(extra)
        robust.append(row)

    # R1: the original 25 .c files are CRLF; normalizing them to LF must produce
    # byte-identical IR.  (The LF copy is written next to the CRLF original.)
    lf_dir = robust_dir / "换行_lf"
    lf_dir.mkdir(exist_ok=True)
    lf_same = 0
    lf_bad = []
    for cfile in c_files:
        name = cfile.stem
        data = cfile.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        cp = lf_dir / (name + ".lf.c")
        cp.write_bytes(data)
        r = run([calc, str(cp)], timeout=30)
        gen_crlf = (samples_dir / (name + ".ll")).read_bytes()
        if r["rc"] == 0 and r["out"] == gen_crlf:
            lf_same += 1
        else:
            lf_bad.append(name + "(rc=%d)" % r["rc"])
    add_robust(
        "CRLF-LF_全部25样例",
        "原始 25 个 CRLF 样例与统一为 LF 的等价输入生成 IR 逐字节一致",
        lf_same == len(names),
        "%d/%d 一致%s" % (lf_same, len(names), ("; 异常: " + ", ".join(lf_bad)) if lf_bad else ""),
    )

    # R2: comments (line comment at EOF without newline, multi-line block comment)
    comment_src = (
        b"// leading line comment\n"
        b"int main() { /* block comment\n"
        b"   with a second line */\n"
        b"    int a = 3; // trailing comment\n"
        b"    /* inline */ return a + 4;\n"
        b"} // eof comment without newline"
    )
    cp = robust_dir / "注释_comment.c"
    cp.write_bytes(comment_src)
    r = run([calc, str(cp)], timeout=20)
    comment_ll = robust_dir / "注释_comment.c.ll"
    comment_ll.write_bytes(r["out"])
    r_opt = run(["opt", "-passes=verify", "-disable-output", str(comment_ll)], timeout=20)
    r_lli = run(["lli", str(comment_ll)], timeout=20) if r_opt["rc"] == 0 else {"rc": None, "out": b"", "err": b""}
    comment_ok = r["rc"] == 0 and r_opt["rc"] == 0 and r_lli["rc"] == 7
    add_robust(
        "注释_line-block-EOF",
        "//、跨行 /* */、行尾/EOF 注释；应返回 7",
        comment_ok,
        "calc_rc=%s, verify_rc=%s, lli_rc=%s" % (r["rc"], r_opt["rc"], r_lli["rc"]),
    )

    # R3: whitespace incl. tab / VT / FF / CRLF / blank lines
    ws_src = b"\tint\tmain( )\r\n{\r\n\v\f  int\ta=2;\r\n\r\n\treturn\t a + 3 ;\r\n}\r\n"
    cp = robust_dir / "空白_whitespace.c"
    cp.write_bytes(ws_src)
    r = run([calc, str(cp)], timeout=20)
    ws_ll = robust_dir / "空白_whitespace.c.ll"
    ws_ll.write_bytes(r["out"])
    r_opt = run(["opt", "-passes=verify", "-disable-output", str(ws_ll)], timeout=20)
    r_lli = run(["lli", str(ws_ll)], timeout=20) if r_opt["rc"] == 0 else {"rc": None, "out": b"", "err": b""}
    ws_ok = r["rc"] == 0 and r_opt["rc"] == 0 and r_lli["rc"] == 5
    add_robust(
        "空白_tab-VT-FF-CRLF",
        "tab/垂直制表/换页/CRLF/空行；应返回 5",
        ws_ok,
        "calc_rc=%s, verify_rc=%s, lli_rc=%s" % (r["rc"], r_opt["rc"], r_lli["rc"]),
    )

    # R4: stdin mode equals file mode (00)
    r_stdin = run([calc], stdin_bytes=(TESTDATA / "00_main.c").read_bytes(), timeout=20)
    file_00 = (samples_dir / "00_main.ll").read_bytes()
    add_robust(
        "stdin_00_main",
        "无参数从 stdin 读入，输出与文件参数模式一致",
        r_stdin["rc"] == 0 and r_stdin["out"] == file_00,
        "calc_rc=%s, stdout_equal=%s" % (r_stdin["rc"], r_stdin["out"] == file_00),
    )

    # R5: stdin mode equals file mode (25, putint declaration present)
    r_stdin25 = run([calc], stdin_bytes=(TESTDATA / "25_while_if.c").read_bytes(), timeout=20)
    file_25 = (samples_dir / "25_while_if.ll").read_bytes()
    add_robust(
        "stdin_25_while_if",
        "stdin 模式同样生成 putint 声明并与文件模式一致",
        r_stdin25["rc"] == 0 and r_stdin25["out"] == file_25,
        "calc_rc=%s, stdout_equal=%s" % (r_stdin25["rc"], r_stdin25["out"] == file_25),
    )

    # R6: illegal character diagnostic with line number (after a multi-line block comment)
    bad_src = b"/* line1\nline2 */\nint main() {\n    int a;\n    a = 1 @ 2;\n    return a;\n}\n"
    cp = robust_dir / "非法字符_illegal-char.c"
    cp.write_bytes(bad_src)
    r = run([calc, str(cp)], timeout=20)
    err_text = dec(r["err"])
    r6_ok = (
        r["rc"] != 0
        and r["out"].strip() == b""
        and "Lexical error at line 5" in err_text
        and "0x40" in err_text
        and "Syntax error" in err_text
    )
    add_robust(
        "非法字符_行号",
        "含跨行块注释后第 5 行出现 @：非零退出、stdout 为空、stderr 定位 line 5 / 0x40",
        r6_ok,
        "calc_rc=%s, stdout_empty=%s, stderr=%s"
        % (r["rc"], r["out"].strip() == b"", one_line(r["err"], 150)),
    )

    # R7: illegal character line number with CRLF line endings
    bad_crlf = b"int main() {\r\n  int a;\r\n  a = 1 @ 2;\r\n  return a;\r\n}\r\n"
    cp = robust_dir / "非法字符_CRLF-illegal-char.crlf.c"
    cp.write_bytes(bad_crlf)
    r = run([calc, str(cp)], timeout=20)
    err_text = dec(r["err"])
    r7_ok = r["rc"] != 0 and "Lexical error at line 3" in err_text and "0x40" in err_text
    add_robust(
        "非法字符_CRLF行号",
        "CRLF 输入第 3 行出现 @：stderr 定位 line 3",
        r7_ok,
        "calc_rc=%s, stderr=%s" % (r["rc"], one_line(r["err"], 120)),
    )

    # R8: unterminated string literal
    bad_str = b'int main() {\n    return "abc;\n}\n'
    cp = robust_dir / "未终止字符串_unterminated-string.c"
    cp.write_bytes(bad_str)
    r = run([calc, str(cp)], timeout=20)
    err_text = dec(r["err"])
    r8_ok = (
        r["rc"] != 0
        and "Unterminated string constant" in err_text
        and "Lexical error at line 2" in err_text
    )
    add_robust(
        "未终止字符串",
        "未闭合字符串：非零退出并给出 line 2 诊断",
        r8_ok,
        "calc_rc=%s, stderr=%s" % (r["rc"], one_line(r["err"], 120)),
    )

    # R9: unterminated block comment
    bad_cmt = b"int main() {\n  /* never closed\n  return 0;\n}\n"
    cp = robust_dir / "未终止块注释_unterminated-comment.c"
    cp.write_bytes(bad_cmt)
    r = run([calc, str(cp)], timeout=20)
    err_text = dec(r["err"])
    r9_ok = (
        r["rc"] != 0
        and "Unterminated block comment" in err_text
        and "Lexical error at line 2" in err_text
    )
    add_robust(
        "未终止块注释",
        "未闭合 /*：非零退出并给出起始行 line 2 诊断",
        r9_ok,
        "calc_rc=%s, stderr=%s" % (r["rc"], one_line(r["err"], 120)),
    )

    # R10: missing file
    r = run([calc, str(robust_dir / "不存在_does-not-exist.c")], timeout=20)
    add_robust(
        "缺失文件",
        "文件参数不存在：退出码 2 且 stderr 提示无法打开",
        r["rc"] == 2 and "cannot open input file" in dec(r["err"]),
        "calc_rc=%s, stderr=%s" % (r["rc"], one_line(r["err"], 100)),
    )

    # R11: too many arguments
    r = run([calc, str(TESTDATA / "00_main.c"), "extra.c"], timeout=20)
    add_robust(
        "多余参数",
        "多于一个文件参数：退出码 2 且打印 Usage",
        r["rc"] == 2 and "Usage:" in dec(r["err"]),
        "calc_rc=%s, stderr=%s" % (r["rc"], one_line(r["err"], 100)),
    )

    # R12: --help
    r = run([calc, "--help"], timeout=20)
    add_robust(
        "--help",
        "帮助选项退出码 0 并打印用法",
        r["rc"] == 0 and "Usage:" in dec(r["err"]),
        "calc_rc=%s" % r["rc"],
    )

    # R13: empty input
    r = run([calc], stdin_bytes=b"", timeout=20)
    add_robust(
        "空输入",
        "空输入：非零退出、stdout 为空、stderr 给出语法错误",
        r["rc"] != 0 and r["out"].strip() == b"" and "Syntax error" in dec(r["err"]),
        "calc_rc=%s, stderr=%s" % (r["rc"], one_line(r["err"], 100)),
    )

    # R14: required public API symbols exported by calc
    r = run(["nm", "-g", "--defined-only", str(calc)], timeout=20)
    nm_text = dec(r["out"])
    missing_api = [s for s in REQUIRED_API if (" %s\n" % s) not in nm_text + "\n"]
    add_robust(
        "五个必做接口符号",
        "calc 导出 genArithmeticExpr/genLogicExpr/genAssignStmt/genIfStmt/genWhileStmt",
        r["rc"] == 0 and not missing_api,
        "missing=%s" % (missing_api or "无"),
    )

    report["robustness"] = robust

    # --------------------------------------------------- integrity re-check
    after_hashes = {p.name: sha256(p) for p in sorted(TESTDATA.iterdir()) if p.is_file()}
    unchanged = before_hashes == after_hashes
    report["testdata_integrity"] = {
        "file_count": len(before_hashes),
        "unchanged": unchanged,
        "sha256_file": str(expected_dir / "测试数据_sha256_before.txt"),
    }
    (out / "测试数据校验_testdata-sha256-after.txt").write_text(
        "\n".join("%s  %s" % (h, n) for n, h in after_hashes.items()) + "\n",
        encoding="utf-8",
    )

    # ------------------------------------------------------------ statistics
    total = len(details)
    stats = {
        "total": total,
        "calc_ok": sum(1 for d in details if d["calc_rc"] == 0),
        "ir_valid": sum(1 for d in details if d["ir_valid"]),
        "semantic_ok": sum(1 for d in details if d["semantic_ok"]),
        "text_equal": sum(1 for d in details if d["text_equal"]),
        "expected_ir_valid": sum(1 for d in details if d["expected_ir_valid"]),
        "expected_invalid": [d["name"] for d in details if not d["expected_ir_valid"]],
        "text_different": [d["name"] for d in details if not d["text_equal"]],
        "putint_samples": [
            {
                "name": d["name"],
                "generated_has_decl": d["generated_has_putint_decl"],
                "expected_has_decl": d["expected_has_putint_decl"],
                "ir_valid": d["ir_valid"],
                "semantic_ok": d["semantic_ok"],
                "lli_stdout": d["lli_stdout"],
                "ref_stdout": d["ref_stdout"],
            }
            for d in details
            if d["uses_putint"]
        ],
        "robust_total": len(robust),
        "robust_passed": sum(1 for r in robust if r["passed"]),
        "testdata_unchanged": unchanged,
    }
    report["stats"] = stats

    baseline = None
    if args.baseline_json:
        bp = Path(args.baseline_json)
        if not bp.is_absolute():
            bp = (Path.cwd() / bp).resolve()
        if bp.exists():
            baseline = json.loads(bp.read_text(encoding="utf-8"))
            report["baseline"] = {
                "path": str(bp),
                "label": baseline.get("label", ""),
                "stats": baseline.get("stats", {}),
            }

    # ------------------------------------------------------------ machine output
    (out / "汇总_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    tsv = ["样例\tcalc退出\tIR有效\tlli退出\t参考C退出\tlli输出\t参考C输出\t语义一致\t期望IR有效\t文本一致\tdiff新增\tdiff删除\tputint\t生成declare\t备注"]
    for d in details:
        notes = []
        if d["uses_putint"]:
            notes.append("putint")
        if not d["expected_ir_valid"]:
            notes.append("原始期望IR无效")
        if not d["ir_valid"]:
            notes.append("生成IR无效")
        if not d["semantic_ok"]:
            notes.append("语义不一致")
        if d["text_equal"]:
            notes.append("文本完全一致")
        tsv.append(
            "\t".join(
                [
                    d["name"],
                    str(d["calc_rc"]),
                    "是" if d["ir_valid"] else "否",
                    str(d["lli_rc"]),
                    str(d["ref_rc"]),
                    one_line(d["lli_stdout"].encode(), 40),
                    one_line(d["ref_stdout"].encode(), 40),
                    "是" if d["semantic_ok"] else "否",
                    "是" if d["expected_ir_valid"] else "否",
                    "是" if d["text_equal"] else "否",
                    str(d["diff_added"]),
                    str(d["diff_removed"]),
                    "是" if d["uses_putint"] else "否",
                    "是" if d["generated_has_putint_decl"] else "否",
                    "; ".join(notes),
                ]
            )
        )
    (out / "汇总_summary.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")

    # ------------------------------------------------------------ markdown summary
    L = []
    L.append("# 实验四 代码生成 — 验证结果摘要（%s）\n" % report["label"])
    L.append("- 生成时间：%s" % started)
    L.append("- 实验目录：`%s`" % LAB)
    L.append("- 输出目录：`%s`" % out)
    L.append("- 复现命令：`bash 验证_verification/verify.sh`（本次输出目录 `%s`）" % out)
    L.append("")
    L.append("## 1. 环境与构建\n")
    L.append("| 工具 | 版本 |")
    L.append("| --- | --- |")
    for k, v in report["tools"].items():
        L.append("| %s | %s |" % (k, md_cell(v)))
    L.append("")
    L.append("- 构建命令：`%s`" % report["build"]["command"])
    L.append("- 构建退出码：**%s**（0 为成功）；构建日志：`%s`" % (report["build"]["exit"], report["build"]["log"]))
    L.append("")
    L.append("## 2. 公开样例统计（25 对 .c/.ll）\n")
    L.append("| 指标 | 结果 |")
    L.append("| --- | --- |")
    L.append("| calc 编译成功（exit 0） | **%d / %d** |" % (stats["calc_ok"], total))
    L.append("| 生成 IR 通过 `opt -passes=verify` + `llvm-as` | **%d / %d** |" % (stats["ir_valid"], total))
    L.append("| 生成 IR 链接 runtime 后 `lli` 执行成功 | **%d / %d** |" % (sum(1 for d in details if d["lli_rc"] is not None), total))
    L.append("| 与 clang 编译的参考 C 语义一致（退出码+stdout） | **%d / %d** |" % (stats["semantic_ok"], total))
    L.append("| 与原始期望 .ll 规范化文本完全一致 | **%d / %d** |" % (stats["text_equal"], total))
    L.append("| 原始期望 .ll 自身通过 `llvm-as` | **%d / %d** |" % (stats["expected_ir_valid"], total))
    L.append("| 测试数据 SHA-256 运行前后一致（只读） | **%s** |" % ("是" if unchanged else "否"))
    L.append("")
    L.append(
        "> 测试数据原始行尾：%d/%d 个文件为 CRLF（含 .c 与 .ll）。验证直接读取原始 CRLF 文件，不修改测试数据；"
        "另有 LF 等价输入对照（见第 3 节）。"
        % (len(crlf_files), len(testdata_files))
    )
    L.append("")
    L.append("### 2.1 逐样例结果\n")
    L.append("| 样例 | 编译 | IR有效 | lli退出 | 参考C退出 | lli输出 | 语义一致 | 期望IR有效 | 文本一致 | diff ± | 备注 |")
    L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for d in details:
        notes = []
        if d["uses_putint"]:
            notes.append("putint")
        if d["text_equal"]:
            notes.append("文本完全一致")
        if not d["expected_ir_valid"]:
            notes.append("原始期望IR无效")
        if not d["semantic_ok"]:
            notes.append("语义不一致")
        L.append(
            "| %s | %s | %s | %s | %s | %s | %s | %s | %s | +%d/-%d | %s |"
            % (
                d["name"],
                "0" if d["calc_rc"] == 0 else str(d["calc_rc"]),
                "是" if d["ir_valid"] else "否",
                d["lli_rc"] if d["lli_rc"] is not None else "—",
                d["ref_rc"] if d["ref_rc"] is not None else "—",
                md_cell(one_line(d["lli_stdout"].encode(), 30)),
                "是" if d["semantic_ok"] else "否",
                "是" if d["expected_ir_valid"] else "否",
                "是" if d["text_equal"] else "否",
                d["diff_added"],
                d["diff_removed"],
                "；".join(notes) or "—",
            )
        )
    L.append("")
    L.append("### 2.2 putint 用例与原始期望文件问题\n")
    for p in stats["putint_samples"]:
        L.append(
            "- `%s`：生成 IR 含 `declare i32 @putint(i32)` = **%s**；期望 .ll 含声明 = **%s**；生成 IR 有效 = %s；语义一致 = %s；lli 输出 `%s`，参考 C 输出 `%s`。"
            % (
                p["name"],
                "是" if p["generated_has_decl"] else "否",
                "是" if p["expected_has_decl"] else "否",
                "是" if p["ir_valid"] else "否",
                "是" if p["semantic_ok"] else "否",
                one_line(p["lli_stdout"].encode(), 30),
                one_line(p["ref_stdout"].encode(), 30),
            )
        )
    L.append("")
    if stats["expected_invalid"]:
        L.append("原始期望 .ll 无法通过 `llvm-as` 的样例：%s。错误摘录：" % "、".join("`%s`" % n for n in stats["expected_invalid"]))
        L.append("")
        for n in stats["expected_invalid"]:
            err = expected_summary[n]["error"]
            L.append("- `%s.ll`：`%s`" % (n, md_cell(one_line(err.encode(), 260))))
        L.append("")
    if stats["text_different"]:
        L.append("规范化后与期望文本不一致的样例：%s（逐样例 unified diff 见 `差异_diffs/`）。" % "、".join(stats["text_different"]))
    else:
        L.append("全部样例的规范化文本与期望文本一致。")
    L.append("")
    L.append("> 文本比较口径：仅统一换行符、去掉行尾空白与文件末尾空行；不忽略寄存器编号、alloca 顺序、空行等。文本不一致不一定代表语义错误，逐样例判断见上表。")
    L.append("")
    L.append("## 3. 健壮性与接口检查\n")
    L.append("| 用例 | 目的 | 结果 | 证据 |")
    L.append("| --- | --- | --- | --- |")
    for r in robust:
        L.append(
            "| %s | %s | %s | %s |"
            % (md_cell(r["id"]), md_cell(r["goal"]), "通过" if r["passed"] else "**未通过**", md_cell(r["detail"]))
        )
    L.append("")
    L.append("- 健壮性通过：**%d / %d**" % (stats["robust_passed"], stats["robust_total"]))
    L.append("")
    if baseline:
        b = baseline.get("stats", {})
        L.append("## 4. 基线对比\n")
        L.append("| 指标 | 基线（%s） | 本次（%s） |" % (baseline.get("label", ""), report["label"]))
        L.append("| --- | --- | --- |")
        for key, title in [
            ("ir_valid", "生成 IR 有效"),
            ("semantic_ok", "语义一致"),
            ("text_equal", "文本完全一致"),
            ("calc_ok", "calc 编译成功"),
        ]:
            L.append("| %s | %s / %s | %s / %s |" % (title, b.get(key, "—"), b.get("total", "—"), stats[key], total))
        L.append("")
    L.append("## 5. 输出物索引\n")
    L.append("- `样例_samples/`：每个样例生成的 `.ll`、`.stderr`、`.bc`、链接后的 `.linked.bc`、参考 C 可执行文件与 IR 校验 stderr。")
    L.append("- `预期校验_expected-check/`：原始期望 `.ll` 的 `opt`/`llvm-as` 校验结果。")
    L.append("- `差异_diffs/`：生成 IR 与原始期望的 unified diff。")
    L.append("- `健壮性_robustness/`：CRLF、注释、空白、错误诊断等测试输入与输出。")
    L.append("- `汇总_summary.json` / `汇总_summary.tsv`：完整机器可读结果。")
    L.append("- `测试数据校验_testdata-sha256-*.txt`：测试数据只读哈希。")
    L.append("")

    summary_md = "\n".join(L) + "\n"
    (out / "验证摘要_summary.md").write_text(summary_md, encoding="utf-8")
    if args.summary:
        sp = Path(args.summary)
        if not sp.is_absolute():
            sp = (Path.cwd() / sp).resolve()
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(summary_md, encoding="utf-8")

    # ------------------------------------------------------------- console
    print("=" * 72)
    print("实验四 代码生成 验证结果（%s）" % report["label"])
    print("=" * 72)
    print("构建: %s" % ("OK" if report["build"]["exit"] == 0 else "FAIL"))
    print(
        "样例: calc %d/%d | IR有效 %d/%d | 语义一致 %d/%d | 文本一致 %d/%d | 期望IR有效 %d/%d"
        % (
            stats["calc_ok"],
            total,
            stats["ir_valid"],
            total,
            stats["semantic_ok"],
            total,
            stats["text_equal"],
            total,
            stats["expected_ir_valid"],
            total,
        )
    )
    print("健壮性: %d/%d | 测试数据只读: %s" % (stats["robust_passed"], stats["robust_total"], "OK" if unchanged else "CHANGED"))
    for r in robust:
        if not r["passed"]:
            print("  [FAIL] %s: %s" % (r["id"], r["detail"]))
    for d in details:
        if not d["semantic_ok"] or not d["ir_valid"]:
            print(
                "  [FAIL] %s: ir_valid=%s semantic_ok=%s ir_err=%s"
                % (d["name"], d["ir_valid"], d["semantic_ok"], one_line(d["ir_error"].encode(), 200))
            )
    print("结果目录:", out)
    print("摘要:", out / "验证摘要_summary.md")
    return 0 if (
        stats["calc_ok"] == total
        and stats["ir_valid"] == total
        and stats["semantic_ok"] == total
        and stats["robust_passed"] == stats["robust_total"]
        and unchanged
    ) else 1


def md_cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    sys.exit(main())
