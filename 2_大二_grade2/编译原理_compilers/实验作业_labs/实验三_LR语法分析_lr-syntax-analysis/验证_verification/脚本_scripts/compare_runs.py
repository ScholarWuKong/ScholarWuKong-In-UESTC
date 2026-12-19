#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对比两次 run_batch.py 的结果（参考实现基线 vs 最终实现）。

用法:
    python3 compare_runs.py --results ../结果_results --a reference_baseline --b final

输出:
    <results>/对比_compare_<a>_vs_<b>.md
    <results>/对比_compare_<a>_vs_<b>.json
"""
from __future__ import annotations

import argparse
import difflib
import json
from collections import Counter
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True, help="结果_results 根目录")
    ap.add_argument("--a", default="reference_baseline", help="基线标签（参考实现）")
    ap.add_argument("--b", default="final", help="对比标签（最终实现）")
    ap.add_argument("--max-diff-lines", type=int, default=12)
    args = ap.parse_args()

    root = Path(args.results).resolve()
    ra = root / args.a
    rb = root / args.b
    sa = json.loads((ra / "summary.json").read_text(encoding="utf-8"))
    sb = json.loads((rb / "summary.json").read_text(encoding="utf-8"))
    recs_a = {r["file"]: r for r in map(json.loads, (ra / "records.jsonl").read_text(encoding="utf-8").splitlines()) if r}
    recs_b = {r["file"]: r for r in map(json.loads, (rb / "records.jsonl").read_text(encoding="utf-8").splitlines()) if r}
    files = sorted(set(recs_a) | set(recs_b))

    same_ok = []
    changed_ok = []
    fixed = []
    regressions = []
    still_bad = []
    details = {}
    for f in files:
        a = recs_a.get(f)
        b = recs_b.get(f)
        if a is None or b is None:
            continue
        if a["status"] == "OK" and b["status"] == "OK":
            oa = (ra / "stdout" / (Path(f).stem + ".out")).read_text(encoding="utf-8", errors="replace")
            ob = (rb / "stdout" / (Path(f).stem + ".out")).read_text(encoding="utf-8", errors="replace")
            if oa == ob:
                same_ok.append(f)
            else:
                changed_ok.append(f)
                diff = list(difflib.unified_diff(
                    oa.splitlines(), ob.splitlines(),
                    fromfile=f"{args.a}/{f}", tofile=f"{args.b}/{f}", lineterm="", n=1))
                details[f] = {"added": sum(1 for l in diff if l.startswith("+") and not l.startswith("+++")),
                              "removed": sum(1 for l in diff if l.startswith("-") and not l.startswith("---")),
                              "diff_preview": diff[: args.max_diff_lines]}
        elif a["status"] != "OK" and b["status"] == "OK":
            fixed.append({"file": f, "from": a["status"], "from_rc": a["returncode"],
                          "from_signal": a["signal"], "stderr": a["stderr_excerpt"][:120]})
        elif a["status"] == "OK" and b["status"] != "OK":
            regressions.append({"file": f, "to": b["status"], "to_rc": b["returncode"],
                                "stderr": b["stderr_excerpt"][:200]})
        else:
            still_bad.append({"file": f, "a": a["status"], "b": b["status"]})

    out = {
        "a": args.a, "b": args.b,
        "a_status_counts": sa["status_counts"], "b_status_counts": sb["status_counts"],
        "both_ok": len(same_ok) + len(changed_ok),
        "both_ok_identical": len(same_ok),
        "both_ok_changed": len(changed_ok),
        "fixed": fixed, "regressions": regressions, "still_bad": still_bad,
        "changed_details": details,
        "not_implemented_a": sa.get("not_implemented_total", 0),
        "not_implemented_b": sb.get("not_implemented_total", 0),
    }
    (root / f"对比_compare_{args.a}_vs_{args.b}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = []
    md.append(f"# 参考实现基线 vs 最终实现 批量结果对比\n")
    md.append(f"- 基线：`{args.a}`；最终：`{args.b}`\n")
    md.append("## 状态迁移\n")
    md.append("| 指标 | 参考实现基线 | 最终实现 |")
    md.append("|---|---:|---:|")
    for st in ["OK", "SYNTAX_ERROR", "CRASH", "TIMEOUT", "EMPTY_OUTPUT", "EXIT_ERROR"]:
        md.append(f"| {st} | {sa['status_counts'].get(st, 0)} | {sb['status_counts'].get(st, 0)} |")
    md.append(f"| NOT Implemented 兜底行 | {out['not_implemented_a']} | {out['not_implemented_b']} |")
    md.append("")
    md.append(f"- 两者都 OK 的用例：{out['both_ok']} 个；其中输出逐字节一致 {out['both_ok_identical']} 个，"
              f"有差异 {out['both_ok_changed']} 个。")
    md.append(f"- 基线失败、最终成功（修复）的用例：{len(fixed)} 个。")
    md.append(f"- 基线成功、最终失败（回归）：{len(regressions)} 个。")
    md.append(f"- 两者都失败的用例：{len(still_bad)} 个。\n")

    md.append("## 基线失败 → 最终成功（修复清单）\n")
    if fixed:
        md.append("| 文件 | 基线状态 | 基线返回码/信号 | 基线 stderr 摘要 |")
        md.append("|---|---|---|---|")
        for x in fixed:
            md.append(f"| {x['file']} | {x['from']} | {x['from_rc']} {x['from_signal']} | "
                      f"{x['stderr'].replace(chr(10), ' ').replace('|', '/')[:100]} |")
    else:
        md.append("（无）")
    md.append("\n## 基线成功 → 最终失败（回归）\n")
    if regressions:
        for x in regressions:
            md.append(f"- {x['file']}: {x}")
    else:
        md.append("（无）")

    md.append("\n## 两者都 OK 但输出有差异的用例\n")
    if changed_ok:
        md.append("| 文件 | 新增行 | 删除行 | 说明 |")
        md.append("|---|---:|---:|---|")
        for f, d in details.items():
            md.append(f"| {f} | {d['added']} | {d['removed']} | 见下方 diff 预览 |")
        md.append("")
        for f, d in details.items():
            md.append(f"### {f}\n")
            md.append("```diff")
            md.extend(d["diff_preview"])
            md.append("```\n")
    else:
        md.append("（无）")
    md.append("\n## 两者都失败的用例\n")
    if still_bad:
        md.append(", ".join(f"{x['file']}({x['a']}/{x['b']})" for x in still_bad))
    else:
        md.append("（无）")
    md.append("")
    (root / f"对比_compare_{args.a}_vs_{args.b}.md").write_text("\n".join(md), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ["a_status_counts", "b_status_counts", "both_ok",
                                         "both_ok_identical", "both_ok_changed",
                                         "fixed", "regressions", "still_bad"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
