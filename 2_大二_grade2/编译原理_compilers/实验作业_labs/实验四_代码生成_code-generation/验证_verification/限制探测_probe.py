#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验四 已知限制/边界能力探测（不是任务必做项，用于报告如实说明“未支持”）。

对每个小样例：
  - 用 calc 生成 IR，检查 calc 退出码、opt/llvm-as 校验；
  - 链接 runtime_putint.bc 后用 lli 执行（若 IR 有效）；
  - 用 clang 编译同一 C 源码得到参考退出码/stdout；
  - 判定：通过 / 语义不一致 / 编译期拒绝 / 生成 IR 无效。
结果写入 验证_verification/输出_outputs/已知限制_probe/。
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
SUBMISSION = LAB / "提交_submission"
CALC = SUBMISSION / "calc"
RUNTIME_C = HERE / "runtime_putint.c"
RUNTIME_H = HERE / "runtime_putint.h"
OUT = HERE / "输出_outputs" / "已知限制_probe"

CASES = [
    {
        "id": "break_while",
        "dir": "循环break_break-while",
        "title": "while 内 break",
        "source": "int main() {\n  int i;\n  i = 0;\n  while (i < 10) {\n    i = i + 1;\n    if (i == 5)\n      break;\n  }\n  return i;\n}\n",
        "expect": "C 语义应返回 5（break 提前结束循环）",
    },
    {
        "id": "continue_while",
        "dir": "循环continue_continue-while",
        "title": "while 内 continue",
        "source": "int main() {\n  int i;\n  int s;\n  i = 0;\n  s = 0;\n  while (i < 6) {\n    i = i + 1;\n    if (i == 3)\n      continue;\n    s = s + i;\n  }\n  return s;\n}\n",
        "expect": "C 语义应返回 18（跳过 i==3 的累加）",
    },
    {
        "id": "local_array",
        "dir": "局部数组_local-array",
        "title": "局部数组定义与访问",
        "source": "int main() {\n  int a[3];\n  a[0] = 7;\n  return a[0];\n}\n",
        "expect": "C 语义应返回 7",
    },
    {
        "id": "relational_in_return",
        "dir": "关系返回_relational-return",
        "title": "关系表达式直接作为 return 表达式",
        "source": "int main() {\n  int a;\n  int b;\n  a = 1;\n  b = 2;\n  return a < b;\n}\n",
        "expect": "C 语义应返回 1；当前文法仅允许关系/逻辑表达式出现在 if/while 的 Cond 中",
    },
    {
        "id": "logical_in_return",
        "dir": "逻辑返回_logical-return",
        "title": "逻辑表达式直接作为 return 表达式",
        "source": "int main() {\n  return 1 && 0;\n}\n",
        "expect": "C 语义应返回 0；当前文法未把 LOrExp 接入普通 Exp",
    },
    {
        "id": "void_call_stmt",
        "dir": "空返回调用_void-call",
        "title": "调用 void 函数作为表达式语句",
        "source": "void f() {\n  putint(7);\n  return;\n}\nint main() {\n  f();\n  return 0;\n}\n",
        "expect": "C 语义应输出 7 并返回 0",
    },
    {
        "id": "global_hex_init",
        "dir": "全局十六进制_global-hex",
        "title": "全局变量用十六进制字面量初始化",
        "source": "int a = 0x10;\nint main() {\n  return a;\n}\n",
        "expect": "C 语义应返回 16",
    },
    {
        "id": "global_oct_init",
        "dir": "全局八进制_global-octal",
        "title": "全局变量用八进制字面量初始化",
        "source": "int a = 010;\nint main() {\n  return a;\n}\n",
        "expect": "C 语义应返回 8",
    },
    {
        "id": "global_array_write",
        "dir": "全局数组写_global-array-write",
        "title": "全局数组下标写入与读取",
        "source": "int a[3];\nint main() {\n  a[1] = 7;\n  return a[1];\n}\n",
        "expect": "C 语义应返回 7",
    },
]


def run(cmd, timeout=20, stdin_bytes=None):
    p = subprocess.run(
        [str(c) for c in cmd],
        input=stdin_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
    )
    return {"rc": p.returncode, "out": p.stdout, "err": p.stderr}


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    rt_bc = OUT / "runtime_putint.bc"
    r = run(["clang", "-O0", "-emit-llvm", "-c", str(RUNTIME_C), "-o", str(rt_bc)])
    assert r["rc"] == 0, r["err"]
    results = []
    for case in CASES:
        cid = case["id"]
        cd = OUT / case["dir"]
        cd.mkdir()
        cfile = cd / ("probe_%s.c" % cid)
        cfile.write_bytes(case["source"].encode("utf-8"))
        r_calc = run([CALC, str(cfile)])
        ll = cd / ("probe_%s.ll" % cid)
        ll.write_bytes(r_calc["out"])
        (cd / "calc.stderr.txt").write_bytes(r_calc["err"])

        r_opt = run(["opt", "-passes=verify", "-disable-output", str(ll)]) if r_calc["rc"] == 0 else {"rc": None, "out": b"", "err": b""}
        r_as = run(["llvm-as", str(ll), "-o", str(cd / "probe.bc")]) if r_calc["rc"] == 0 else {"rc": None, "out": b"", "err": b""}
        ir_valid = r_calc["rc"] == 0 and r_opt["rc"] == 0 and r_as["rc"] == 0
        ir_err = (r_opt["err"] + r_as["err"]).decode("utf-8", "replace").strip() if r_calc["rc"] == 0 else ""

        lli_rc = None
        lli_out = b""
        if ir_valid:
            r_link = run(["llvm-link", str(cd / "probe.bc"), str(rt_bc), "-o", str(cd / "linked.bc")])
            if r_link["rc"] == 0:
                r_lli = run(["lli", str(cd / "linked.bc")])
                lli_rc = r_lli["rc"]
                lli_out = r_lli["out"]
                (cd / "lli.stderr.txt").write_bytes(r_lli["err"])

        ref_exe = cd / "c_ref"
        r_cc = run(["clang", "-std=gnu11", "-O0", "-w", "-include", str(RUNTIME_H), str(cfile), str(RUNTIME_C), "-o", str(ref_exe)])
        ref_rc = None
        ref_out = b""
        if r_cc["rc"] == 0:
            r_ref = run([ref_exe])
            ref_rc = r_ref["rc"]
            ref_out = r_ref["out"]

        if r_calc["rc"] != 0:
            verdict = "编译期拒绝（语法/语义错误）"
        elif not ir_valid:
            verdict = "生成 IR 无效（LLVM verifier 拒绝）"
        elif lli_rc is None:
            verdict = "链接/执行失败"
        elif lli_rc == ref_rc and lli_out == ref_out:
            verdict = "通过"
        else:
            verdict = "语义不一致（静默错误）"

        row = {
            "id": cid,
            "title": case["title"],
            "expect": case["expect"],
            "calc_rc": r_calc["rc"],
            "calc_stderr": r_calc["err"].decode("utf-8", "replace").strip(),
            "ir_valid": ir_valid,
            "ir_error": ir_err,
            "lli_rc": lli_rc,
            "lli_stdout": lli_out.decode("utf-8", "replace"),
            "ref_rc": ref_rc,
            "ref_stdout": ref_out.decode("utf-8", "replace"),
            "verdict": verdict,
            "source": str(cfile.relative_to(OUT)),
        }
        results.append(row)

    (OUT / "限制探测_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# 实验四 已知限制探测（非必做样例）\n", "生成时间：%s\n" % time.strftime("%Y-%m-%d %H:%M:%S %z")]
    md.append("| 用例 | 预期 C 语义 | calc退出 | IR有效 | lli退出/输出 | 参考C退出/输出 | 判定 |")
    md.append("| --- | --- | --- | --- | --- | --- | --- |")
    for r in results:
        md.append(
            "| %s | %s | %s | %s | %s / `%s` | %s / `%s` | %s |"
            % (
                r["title"],
                r["expect"],
                r["calc_rc"],
                "是" if r["ir_valid"] else "否",
                r["lli_rc"] if r["lli_rc"] is not None else "—",
                r["lli_stdout"].replace("\n", "\\n"),
                r["ref_rc"] if r["ref_rc"] is not None else "—",
                r["ref_stdout"].replace("\n", "\\n"),
                r["verdict"],
            )
        )
    md.append("")
    for r in results:
        if r["verdict"] != "通过":
            extra = r["calc_stderr"] or r["ir_error"] or ""
            md.append("- **%s**：%s%s" % (r["title"], r["verdict"], ("；证据：`" + extra.splitlines()[0][:200] + "`") if extra else ""))
    md.append("")
    (OUT / "限制探测_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
