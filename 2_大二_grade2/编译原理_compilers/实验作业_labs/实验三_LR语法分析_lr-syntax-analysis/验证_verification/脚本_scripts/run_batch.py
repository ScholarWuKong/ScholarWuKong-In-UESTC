#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验三 LR 语法分析：对实验一测试数据批量运行语法分析器并真实统计结果。

用法（在 WSL Ubuntu 中执行，路径可为相对路径）:
    python3 run_batch.py --parser ../提交_submission/lrparser \
        --data-dir "../../实验一_词法分析_lexical-analysis/测试数据_test-data" \
        --out-dir ../结果_results --label final --timeout 10

说明:
  * 只读取实验一目录，绝不修改；所有输出写到 --out-dir/<label>/ 下。
  * 每个 .sy 单独启动一个进程，设置超时；记录退出码/信号（负值表示被信号杀死）。
  * 分类规则:
      OK             退出码 0、无 stderr 诊断、stdout 非空
      SYNTAX_ERROR   退出码为非 0，或 stderr 出现 syntax error / error: / lexical error
      CRASH          被信号终止（如 SIGSEGV -> returncode = -11）
      TIMEOUT        超过 --timeout 秒
      EMPTY_OUTPUT   退出码 0 但没有 AST 输出
      EXIT_ERROR     其他非 0 退出码
  * 同时统计 stdout 中 "NOT Implemented" 兜底行数量（参考 showAst 对未支持结点类型的输出），
    它表示“语法分析成功但该结点类型未被 showAst 实现”，单独列在 not_implemented 字段。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path


def classify(returncode: int, stdout: str, stderr: str, timed_out: bool) -> str:
    if timed_out:
        return "TIMEOUT"
    if returncode < 0:
        return "CRASH"
    if re.search(r"syntax error|error:|lexical error|unrecognized", stderr, re.I):
        return "SYNTAX_ERROR"
    if returncode != 0:
        return "EXIT_ERROR"
    if not stdout.strip():
        return "EMPTY_OUTPUT"
    return "OK"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parser", required=True, help="lrparser 可执行文件路径")
    ap.add_argument("--data-dir", required=True, help="实验一 测试数据_test-data 目录")
    ap.add_argument("--out-dir", required=True, help="结果输出根目录")
    ap.add_argument("--label", default="final", help="本次运行的标签（子目录名）")
    ap.add_argument("--timeout", type=float, default=10.0, help="单用例超时秒数")
    ap.add_argument("--pattern", default="*.sy", help="测试文件通配符，默认 *.sy")
    ap.add_argument("--max-stderr", type=int, default=4000)
    args = ap.parse_args()

    parser = Path(args.parser).resolve()
    data_dir = Path(args.data_dir).resolve()
    out_root = Path(args.out_dir).resolve() / args.label
    out_stdout = out_root / "stdout"
    out_stderr = out_root / "stderr"
    out_stdout.mkdir(parents=True, exist_ok=True)
    out_stderr.mkdir(parents=True, exist_ok=True)

    if not parser.is_file():
        print(f"parser not found: {parser}", file=sys.stderr)
        return 2
    if not data_dir.is_dir():
        print(f"data dir not found: {data_dir}", file=sys.stderr)
        return 2

    all_files = sorted(data_dir.iterdir())
    sy_files = sorted(p for p in data_dir.glob(args.pattern) if p.is_file())
    records = []
    t_start = time.time()
    for idx, src in enumerate(sy_files, 1):
        out_path = out_stdout / (src.stem + ".out")
        err_path = out_stderr / (src.stem + ".err")
        t0 = time.time()
        timed_out = False
        try:
            with open(src, "rb") as fin:
                proc = subprocess.run(
                    [str(parser)],
                    stdin=fin,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=args.timeout,
                )
            rc = proc.returncode
            raw_out = proc.stdout
            raw_err = proc.stderr
        except subprocess.TimeoutExpired as e:
            timed_out = True
            rc = -999
            raw_out = e.stdout or b""
            raw_err = (e.stderr or b"") + f"\n[TIMEOUT after {args.timeout}s]".encode()
        elapsed = time.time() - t0
        stdout = raw_out.decode("utf-8", errors="replace")
        stderr = raw_err.decode("utf-8", errors="replace")
        status = classify(rc, stdout, stderr, timed_out)
        out_path.write_text(stdout, encoding="utf-8")
        err_path.write_text(stderr, encoding="utf-8")
        signal_name = ""
        if rc < 0 and not timed_out:
            try:
                signal_name = signal.Signals(-rc).name
            except Exception:
                signal_name = f"SIG{-rc}"
        rec = {
            "file": src.name,
            "status": status,
            "returncode": rc,
            "signal": signal_name,
            "elapsed_s": round(elapsed, 3),
            "stdout_bytes": len(raw_out),
            "stdout_lines": stdout.count("\n"),
            "stderr_excerpt": stderr[: args.max_stderr].strip(),
            "not_implemented": stdout.count("NOT Implemented"),
        }
        records.append(rec)
        print(
            f"[{idx:3d}/{len(sy_files)}] {src.name:32s} {status:12s} "
            f"rc={rc:4d} {elapsed:6.2f}s out={rec['stdout_lines']:7d} lines",
            flush=True,
        )

    counts = Counter(r["status"] for r in records)
    total = len(records)
    summary = {
        "label": args.label,
        "parser": str(parser),
        "data_dir": str(data_dir),
        "pattern": args.pattern,
        "timeout_s": args.timeout,
        "total_files_in_data_dir": len(all_files),
        "sy_files": total,
        "extension_breakdown": dict(Counter(p.suffix or "(none)" for p in all_files)),
        "status_counts": dict(counts),
        "ok": counts.get("OK", 0),
        "problem_files": [
            {"file": r["file"], "status": r["status"], "returncode": r["returncode"],
             "signal": r["signal"], "stderr": r["stderr_excerpt"][:300]}
            for r in records if r["status"] != "OK"
        ],
        "not_implemented_total": sum(r["not_implemented"] for r in records),
        "not_implemented_files": [
            {"file": r["file"], "count": r["not_implemented"]}
            for r in records if r["not_implemented"]
        ],
        "slowest": sorted(
            [{"file": r["file"], "elapsed_s": r["elapsed_s"]} for r in records],
            key=lambda x: -x["elapsed_s"],
        )[:10],
        "total_elapsed_s": round(time.time() - t_start, 2),
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (out_root / "records.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8"
    )
    (out_root / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Markdown 摘要
    md = []
    md.append(f"# 批量测试摘要：{args.label}\n")
    md.append(f"- 生成时间：{summary['generated_at']}")
    md.append(f"- 分析器：`{parser}`")
    md.append(f"- 数据目录：`{data_dir}`（只读）")
    md.append(f"- 目录内文件总数：{len(all_files)}，扩展名分布：{summary['extension_breakdown']}")
    md.append(f"- 实际批跑源程序（{args.pattern}）：{total} 个；超时阈值 {args.timeout:g}s/个")
    md.append(f"- 总耗时：{summary['total_elapsed_s']}s\n")
    md.append("## 状态统计\n")
    md.append("| 状态 | 数量 | 占比 |")
    md.append("|---|---:|---:|")
    for st in ["OK", "SYNTAX_ERROR", "CRASH", "TIMEOUT", "EMPTY_OUTPUT", "EXIT_ERROR"]:
        n = counts.get(st, 0)
        if n:
            md.append(f"| {st} | {n} | {n * 100.0 / total:.1f}% |")
    md.append(f"| **合计** | **{total}** | 100.0% |\n")
    md.append(f"“OK” 指语法分析正常结束且输出了 AST（不表示语义正确）；"
              f"其中含 `NOT Implemented` 兜底行的用例数：{len(summary['not_implemented_files'])}\n")
    md.append("## 非 OK 用例\n")
    if summary["problem_files"]:
        md.append("| 文件 | 状态 | 返回码/信号 | stderr 摘要 |")
        md.append("|---|---|---|---|")
        for p in summary["problem_files"]:
            se = p["stderr"].replace("\n", " / ").replace("|", "\\|")[:180]
            md.append(f"| {p['file']} | {p['status']} | {p['returncode']} {p['signal']} | {se} |")
    else:
        md.append("（无）")
    md.append("\n## 含 NOT Implemented 兜底输出的用例（若有）\n")
    if summary["not_implemented_files"]:
        md.append("| 文件 | 行数 |")
        md.append("|---|---:|")
        for p in summary["not_implemented_files"]:
            md.append(f"| {p['file']} | {p['count']} |")
    else:
        md.append("（无）")
    md.append("\n## 最慢的 10 个用例\n")
    md.append("| 文件 | 耗时(s) |")
    md.append("|---|---:|")
    for p in summary["slowest"]:
        md.append(f"| {p['file']} | {p['elapsed_s']} |")
    md.append("")
    (out_root / "summary.md").write_text("\n".join(md), encoding="utf-8")

    print("\n=== summary ===")
    print(json.dumps({k: summary[k] for k in
                      ["total_files_in_data_dir", "sy_files", "extension_breakdown",
                       "status_counts", "not_implemented_total", "total_elapsed_s"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
