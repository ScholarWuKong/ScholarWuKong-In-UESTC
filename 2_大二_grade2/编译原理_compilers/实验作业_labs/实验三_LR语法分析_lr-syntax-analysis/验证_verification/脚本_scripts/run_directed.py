#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""运行定向用例（正向 P*.sy + 负向 N*.sy），保存真实输出并与期望比对。

正向用例：退出码 0、stderr 为空、stdout 与 期望_expected/<name>.out 逐字节相同。
负向用例：退出码 1、stdout 为空、stderr 包含 NEG_EXPECT 中列出的关键片段。

用法（WSL）:
    python3 run_directed.py --parser /path/to/lrparser
    python3 run_directed.py --parser /path/to/lrparser --update-expected   # 首次快照期望输出
"""
from __future__ import annotations

import argparse
import difflib
import json
import subprocess
import sys
import time
from pathlib import Path

# 负向用例的 stderr 期望片段（同时验证错误信息带行号/原因，而不只是“失败了”）
NEG_EXPECT = {
    "N01_empty_input.sy": ["syntax error", "end of file"],
    "N02_missing_semicolon.sy": ["syntax error", "at line 3"],
    "N03_bad_character.sy": ["lexical error", "unexpected character '@'", "at line 2"],
    "N04_unterminated_comment.sy": ["unterminated block comment at line 5"],
    "N05_unexpected_else.sy": ["syntax error", "at line 2"],
    "N06_missing_rbrace.sy": ["syntax error", "end of file"],
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parser", required=True)
    ap.add_argument("--cases-dir", default=str(Path(__file__).resolve().parent.parent / "测试用例_test_cases"))
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parent.parent / "结果_results" / "directed"))
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--update-expected", action="store_true",
                    help="把正向用例的实际 stdout 写为期望（只在人工确认后使用）")
    args = ap.parse_args()

    parser = Path(args.parser).resolve()
    cases = Path(args.cases_dir).resolve()
    out = Path(args.out_dir).resolve()
    exp = cases / "期望_expected"
    (out / "标准输出_stdout").mkdir(parents=True, exist_ok=True)
    (out / "错误输出_stderr").mkdir(parents=True, exist_ok=True)
    exp.mkdir(parents=True, exist_ok=True)

    files = sorted(cases.glob("[PN]*.sy"))
    results = []
    any_fail = False
    for src in files:
        name = src.name
        stem = src.stem
        positive = name.startswith("P")
        t0 = time.time()
        timed_out = False
        try:
            with open(src, "rb") as fin:
                proc = subprocess.run([str(parser)], stdin=fin, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, timeout=args.timeout)
            rc = proc.returncode
            so = proc.stdout.decode("utf-8", errors="replace")
            se = proc.stderr.decode("utf-8", errors="replace")
        except subprocess.TimeoutExpired as e:
            timed_out = True
            rc = -999
            so = (e.stdout or b"").decode("utf-8", errors="replace")
            se = (e.stderr or b"").decode("utf-8", errors="replace") + "\n[TIMEOUT]\n"
        elapsed = round(time.time() - t0, 3)
        (out / "标准输出_stdout" / (stem + ".out")).write_text(so, encoding="utf-8")
        (out / "错误输出_stderr" / (stem + ".err")).write_text(se, encoding="utf-8")

        detail = ""
        if positive:
            exp_file = exp / (stem + ".out")
            if args.update_expected:
                if rc == 0 and se == "":
                    exp_file.write_text(so, encoding="utf-8")
                else:
                    detail = "cannot snapshot: non-zero rc or non-empty stderr"
            if timed_out:
                ok = False
                detail = "TIMEOUT"
            elif rc != 0:
                ok = False
                detail = f"rc={rc}, stderr={se.strip()[:200]}"
            elif se != "":
                ok = False
                detail = f"unexpected stderr: {se.strip()[:200]}"
            elif not exp_file.exists():
                ok = False
                detail = "expected file missing"
            else:
                expected = exp_file.read_text(encoding="utf-8")
                if so == expected:
                    ok = True
                else:
                    ok = False
                    diff = list(difflib.unified_diff(expected.splitlines(), so.splitlines(),
                                                     fromfile="expected", tofile="actual", lineterm="", n=1))
                    detail = "stdout differs: " + " | ".join(diff[:8])
        else:
            missing = [s for s in NEG_EXPECT.get(name, []) if s not in se]
            if timed_out:
                ok = False
                detail = "TIMEOUT"
            elif rc != 1:
                ok = False
                detail = f"expected rc=1, got rc={rc}"
            elif so != "":
                ok = False
                detail = f"expected empty stdout, got {len(so)} chars"
            elif missing:
                ok = False
                detail = f"stderr missing {missing}; got: {se.strip()[:200]}"
            else:
                ok = True
        if not ok:
            any_fail = True
        results.append({"file": name, "kind": "positive" if positive else "negative",
                        "pass": ok, "rc": rc, "elapsed_s": elapsed,
                        "stdout_lines": so.count("\n"), "stderr_excerpt": se.strip()[:300],
                        "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} {name:36s} rc={rc:4d} out={so.count(chr(10)):4d} lines"
              + (f"  [{detail}]" if detail else ""), flush=True)

    npass = sum(1 for r in results if r["pass"])
    summary = {
        "parser": str(parser),
        "cases_dir": str(cases),
        "positive": sum(1 for r in results if r["kind"] == "positive"),
        "negative": sum(1 for r in results if r["kind"] == "negative"),
        "passed": npass,
        "failed": len(results) - npass,
        "results": results,
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (out / "results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = [f"# 定向用例运行结果（{summary['generated_at']}）\n",
          f"- 分析器：`{parser}`",
          f"- 正向用例 {summary['positive']} 个（精确比对 stdout）、负向用例 {summary['negative']} 个（退出码/stderr 断言）",
          f"- 通过 **{npass}/{len(results)}**，失败 {len(results) - npass}\n",
          "| 用例 | 类型 | 结果 | 退出码 | stdout 行数 | 说明 |",
          "|---|---|---|---:|---:|---|"]
    for r in results:
        d = r["detail"].replace("|", "/")[:160]
        md.append(f"| {r['file']} | {'正向' if r['kind'] == 'positive' else '负向'} | {'PASS' if r['pass'] else 'FAIL'} | "
                  f"{r['rc']} | {r['stdout_lines']} | {d} |")
    md.append("")
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\n=== {npass}/{len(results)} passed ===")
    return 0 if not any_fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
