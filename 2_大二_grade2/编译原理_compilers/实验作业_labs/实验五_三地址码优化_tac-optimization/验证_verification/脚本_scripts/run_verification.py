#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验五 三地址码优化：自动化验证脚本（仅依赖 Python 标准库）。

执行内容：
  1. 重新生成 33 个静态自测用例（make_selftests.py）；
  2. 用 gcc（-O2 -std=c11 -Wall -Wextra -Wpedantic -Werror）构建优化器到课程外
     D:/ScholarWuKong/.compilers-work/lab5-tac/（不在提交目录留产物）；
  3. 4 个公开样例：与 .out 逐字节比较、幂等性、参考模型一致性、结构约束；
  4. 33 个静态自测：同上；
  5. 1000 个随机合法程序：与 Python 参考模型差分、幂等性、结构约束、在 3 组
     随机初值下的解释执行语义等价；
  6. 3 个 3000 行压力用例：性能、轮数、幂等性；
  7. 写出 JSON 统计、Markdown 汇总、实际输出、逐轮 trace、随机用例与压力用例。

用法（在任意目录均可）：
    python run_verification.py [--random-cases 1000] [--skip-stress]
可选环境变量：TAC_CC 指定 C 编译器；TAC_WORK_DIR 指定构建目录。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True  # 避免在验证目录生成 __pycache__（纯英文子目录）

SCRIPT_DIR = Path(__file__).resolve().parent
VER_DIR = SCRIPT_DIR.parent
LAB_ROOT = VER_DIR.parent
SUBMISSION_DIR = LAB_ROOT / "提交_submission"
PUBLIC_DIR = LAB_ROOT / "测试数据_test-data" / "公开样例_public-samples"
CASES_DIR = VER_DIR / "测试用例_test-cases"
RESULTS_DIR = VER_DIR / "结果_results"
ACTUAL_DIR = RESULTS_DIR / "实际输出_actual"
TRACE_DIR = RESULTS_DIR / "逐轮轨迹_traces"
RANDOM_DIR = RESULTS_DIR / "随机差分_random-diff"
STRESS_DIR = RESULTS_DIR / "压力用例_stress"

sys.path.insert(0, str(SCRIPT_DIR))
import reference_model as rm  # noqa: E402
import make_selftests  # noqa: E402


def configure_stdout():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def find_compiler() -> str:
    env = os.environ.get("TAC_CC")
    candidates = []
    if env:
        candidates.append(env)
    if os.name == "nt":
        candidates += [
            r"D:\mingw64\bin\gcc.exe",
            shutil.which("gcc") or "",
            shutil.which("x86_64-w64-mingw32-gcc") or "",
        ]
    else:
        candidates += [shutil.which("gcc") or "", "/usr/bin/gcc", shutil.which("cc") or ""]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise SystemExit("找不到 C 编译器；可用环境变量 TAC_CC 指定 gcc 路径")


def find_work_dir() -> Path:
    env = os.environ.get("TAC_WORK_DIR")
    if env:
        p = Path(env)
    else:
        # .../实验五_... -> 实验作业_labs -> 编译原理_compilers -> 2_大二_grade2 -> 仓库 -> ScholarWuKong
        p = LAB_ROOT.parents[4] / ".compilers-work" / "lab5-tac"
    p.mkdir(parents=True, exist_ok=True)
    return p


def compiler_version(cc: str) -> str:
    try:
        r = subprocess.run([cc, "--version"], capture_output=True, timeout=20)
        txt = (r.stdout or b"").decode("utf-8", errors="replace")
        return txt.splitlines()[0].strip() if txt.strip() else "(unknown)"
    except Exception as exc:  # pragma: no cover
        return "unknown: %r" % (exc,)


def build(cc: str, work_dir: Path):
    exe = work_dir / ("tac_optimizer.exe" if os.name == "nt" else "tac_optimizer")
    src = SUBMISSION_DIR / "tac_optimizer.c"
    cmd = [cc, "-O2", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
           "-o", str(exe), str(src)]
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, timeout=120)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    log = {
        "command": cmd,
        "returncode": proc.returncode,
        "elapsed_ms": round(elapsed_ms, 2),
        "stdout": (proc.stdout or b"").decode("utf-8", errors="replace"),
        "stderr": (proc.stderr or b"").decode("utf-8", errors="replace"),
    }
    if proc.returncode != 0 or not exe.exists():
        print(json.dumps(log, ensure_ascii=False, indent=2))
        raise SystemExit("C 程序编译失败")
    return exe, log


ROUND_RE = re.compile(
    r"\[trace\] round (\d+): const_prop=(\d+) copy_prop=(\d+) const_fold=(\d+) "
    r"algebraic=(\d+) dce=(\d+) changed=(\d+) live=(\d+)")
SUMMARY_RE = re.compile(
    r"\[trace\] summary: rounds=(\d+) effective_rounds=(\d+) total_changes=(\d+) "
    r"output_instructions=(\d+)")

PASS_KEYS = ["const_prop", "copy_prop", "const_fold", "algebraic", "dce"]


def parse_trace(stderr: bytes) -> dict:
    text = stderr.decode("utf-8", errors="replace")
    rounds = []
    summary = None
    for line in text.splitlines():
        m = ROUND_RE.search(line)
        if m:
            g = [int(x) for x in m.groups()]
            rounds.append({"round": g[0], "const_prop": g[1], "copy_prop": g[2],
                           "const_fold": g[3], "algebraic": g[4], "dce": g[5],
                           "changed": g[6], "live": g[7]})
            continue
        m = SUMMARY_RE.search(line)
        if m:
            g = [int(x) for x in m.groups()]
            summary = {"rounds_total": g[0], "effective_rounds": g[1],
                       "total_changes": g[2], "output_instructions": g[3]}
    if summary is None:
        return {"rounds_total": len(rounds), "effective_rounds": max(0, len(rounds) - 1),
                "total_changes": sum(r["changed"] for r in rounds),
                "output_instructions": None, "rounds": rounds,
                "pass_active_rounds": {k: sum(1 for r in rounds if r[k] > 0) for k in PASS_KEYS},
                "pass_changes": {k: sum(r[k] for r in rounds) for k in PASS_KEYS}}
    summary["rounds"] = rounds
    summary["pass_active_rounds"] = {k: sum(1 for r in rounds if r[k] > 0) for k in PASS_KEYS}
    summary["pass_changes"] = {k: sum(r[k] for r in rounds) for k in PASS_KEYS}
    return summary


def run_optimizer(exe: Path, inp: bytes, trace: bool = False, timeout: int = 120):
    args = [str(exe)] + (["--trace"] if trace else [])
    t0 = time.perf_counter()
    proc = subprocess.run(args, input=inp, capture_output=True, timeout=timeout)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    return proc, elapsed_ms


def anchors(instrs):
    out = []
    for ins in instrs:
        if ins.deleted:
            continue
        out.append(("P",) if ins.kind == "print" else ("D", ins.res))
    return out


def is_subsequence(small, big) -> bool:
    it = iter(big)
    return all(any(x == y for y in it) for x in small)


def check_output(inp_text: str, out_text: str):
    """结构约束检查：可解析、规范格式、变量不新增、顺序为子序列。"""
    issues = []
    try:
        orig = rm.parse_program(inp_text)
    except Exception as exc:
        return ["输入无法用参考解析器解析: %r" % (exc,)]
    try:
        out = rm.parse_output(out_text)
    except Exception as exc:
        return ["输出无法解析: %r" % (exc,)]

    canonical = rm.format_program(out)
    if canonical != out_text:
        issues.append("输出不是规范单空格格式")
    if out_text and not out_text.endswith("\n"):
        issues.append("输出末尾缺少换行")
    if any(line.rstrip("\r\n") != line.rstrip("\r\n").rstrip() for line in out_text.splitlines()):
        issues.append("输出存在行尾空白")

    in_names = set(rm.all_variable_names(orig))
    out_names = set(rm.all_variable_names(out))
    new_names = sorted(out_names - in_names)
    if new_names:
        issues.append("输出了原程序没有的变量: %r" % (new_names,))
    if len(out) > len(orig):
        issues.append("输出指令数多于输入")
    if not is_subsequence(anchors(out), anchors(orig)):
        issues.append("未删除指令的相对顺序/print 位置不符合输入子序列")
    # 二次优化应不再变化（参考模型意义下的不动点）
    if rm.format_program(rm.optimize(out)) != out_text:
        issues.append("参考模型对输出再次优化仍有变化（非不动点）")
    return issues


def with_count(text: str) -> bytes:
    return rm.with_count(text).encode("utf-8")


def make_record(kind, cid, category, title, inp: bytes, expected: bytes,
                actual: bytes, trace_info, elapsed_ms, check_idem=True, exe=None):
    inp_text = inp.decode("utf-8")
    out_text = actual.decode("utf-8", errors="replace")
    issues = check_output(inp_text, out_text)
    model_ok = None
    try:
        model_ok = rm.format_program(rm.optimize_text(inp_text)) == out_text
    except Exception as exc:
        issues.append("参考模型异常: %r" % (exc,))
        model_ok = False

    idem_ok = None
    idem_elapsed = None
    if check_idem:
        p2, ms2 = run_optimizer(exe, with_count(out_text), trace=False)
        idem_ok = p2.returncode == 0 and p2.stdout == actual
        idem_elapsed = round(ms2, 3)
        if not idem_ok:
            issues.append("幂等性失败：再次优化输出发生变化")

    return {
        "kind": kind,
        "id": cid,
        "category": category,
        "title": title,
        "input_lines": len([x for x in inp_text.splitlines() if x.strip()]) - 1,
        "output_lines": len([x for x in out_text.splitlines() if x.strip()]),
        "expected_match": actual == expected,
        "idempotent": idem_ok,
        "model_match": model_ok,
        "structure_ok": not issues,
        "issues": issues,
        "rounds_total": trace_info.get("rounds_total"),
        "effective_rounds": trace_info.get("effective_rounds"),
        "total_changes": trace_info.get("total_changes"),
        "pass_active_rounds": trace_info.get("pass_active_rounds"),
        "pass_changes": trace_info.get("pass_changes"),
        "output_instructions": trace_info.get("output_instructions"),
        "elapsed_ms": round(elapsed_ms, 3),
        "idem_elapsed_ms": idem_elapsed,
        "input_sha256": sha256_bytes(inp),
        "output_sha256": sha256_bytes(actual),
        "expected_sha256": sha256_bytes(expected),
    }


def fmt_rounds(rec) -> str:
    return "%s (%s)" % (rec.get("rounds_total"), rec.get("effective_rounds"))


def main():
    configure_stdout()
    parser = argparse.ArgumentParser()
    parser.add_argument("--random-cases", type=int, default=1000)
    parser.add_argument("--skip-stress", action="store_true")
    parser.add_argument("--seed-base", type=int, default=20261219)
    args = parser.parse_args()

    started = now_iso()
    t_start = time.perf_counter()

    for d in (CASES_DIR, RESULTS_DIR, ACTUAL_DIR, TRACE_DIR, RANDOM_DIR, STRESS_DIR):
        d.mkdir(parents=True, exist_ok=True)

    print("[1/6] 生成静态自测用例 ...")
    make_selftests.main()
    # 清掉旧的实际输出，保证本次结果真实
    for old in ACTUAL_DIR.glob("*"):
        if old.is_file():
            old.unlink()
    for old in TRACE_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    print("[2/6] 构建优化器（源码：提交_submission/tac_optimizer.c） ...")
    cc = find_compiler()
    work_dir = find_work_dir()
    exe, build_log = build(cc, work_dir)
    cver = compiler_version(cc)
    print("      编译器: %s" % cver)
    print("      构建产物: %s（位于课程外）" % exe)

    records = []
    all_rounds = []
    pass_active = defaultdict(int)
    pass_changes = defaultdict(int)
    log_lines = []
    log_lines.append("实验五 三地址码优化 验证运行日志")
    log_lines.append("开始时间: %s" % started)
    log_lines.append("编译器: %s" % cver)
    log_lines.append("构建命令: %s" % " ".join(build_log["command"]))
    log_lines.append("构建返回码: %d" % build_log["returncode"])
    log_lines.append("")

    # ------------------------------------------------------------------ 公开样例
    print("[3/6] 运行 4 个公开样例 ...")
    public_stems = ["opt.2", "opt.8", "opt.12", "opt.18"]
    for stem in public_stems:
        in_path = PUBLIC_DIR / (stem + ".in")
        out_path = PUBLIC_DIR / (stem + ".out")
        inp = in_path.read_bytes()
        expected = out_path.read_bytes()
        proc, ms = run_optimizer(exe, inp, trace=True)
        actual = proc.stdout
        trace = parse_trace(proc.stderr)
        (ACTUAL_DIR / ("public_%s.out" % stem)).write_bytes(actual)
        (TRACE_DIR / ("public_%s.trace.txt" % stem)).write_bytes(proc.stderr)
        rec = make_record("public", stem, "公开样例", "题目公开样例 " + stem,
                          inp, expected, actual, trace, ms, check_idem=True, exe=exe)
        rec["stderr_tail"] = proc.stderr.decode("utf-8", errors="replace")[-200:] if proc.returncode else ""
        rec["returncode"] = proc.returncode
        rec["trace_file"] = "逐轮轨迹_traces/public_%s.trace.txt" % stem
        records.append(rec)
        all_rounds.append(trace["rounds_total"])
        for k in PASS_KEYS:
            pass_active[k] += trace["pass_active_rounds"][k]
            pass_changes[k] += trace["pass_changes"][k]
        status = "PASS" if (rec["expected_match"] and rec["idempotent"] and rec["model_match"]
                            and rec["structure_ok"]) else "FAIL"
        print("      %-7s %s  rounds=%s  %s" % (stem, status, fmt_rounds(rec), rec["issues"]))
        log_lines.append("public %-7s %s rounds=%s output=%r" % (
            stem, status, fmt_rounds(rec), actual.decode("utf-8", errors="replace")))

    # ------------------------------------------------------------------ 静态自测
    print("[4/6] 运行 33 个静态自测 ...")
    manifest_rows = []
    with (CASES_DIR / "用例清单_manifest.csv").open(encoding="utf-8-sig") as f:
        manifest_rows = list(csv.DictReader(f))
    selftest_ok = 0
    for row in manifest_rows:
        cid = row["id"]
        in_path = CASES_DIR / row["输入文件"]
        out_path = CASES_DIR / row["期望输出文件"]
        inp = in_path.read_bytes()
        expected = out_path.read_bytes()
        proc, ms = run_optimizer(exe, inp, trace=True)
        actual = proc.stdout
        trace = parse_trace(proc.stderr)
        (ACTUAL_DIR / ("selftest_%s.out" % cid)).write_bytes(actual)
        (TRACE_DIR / ("selftest_%s.trace.txt" % cid)).write_bytes(proc.stderr)
        rec = make_record("selftest", cid, row["类别_category"], row["说明_title"],
                          inp, expected, actual, trace, ms, check_idem=True, exe=exe)
        rec["returncode"] = proc.returncode
        rec["trace_file"] = "逐轮轨迹_traces/selftest_%s.trace.txt" % cid
        records.append(rec)
        all_rounds.append(trace["rounds_total"])
        for k in PASS_KEYS:
            pass_active[k] += trace["pass_active_rounds"][k]
            pass_changes[k] += trace["pass_changes"][k]
        ok = (rec["expected_match"] and rec["idempotent"] and rec["model_match"]
              and rec["structure_ok"])
        selftest_ok += 1 if ok else 0
        if not ok:
            print("      FAIL %s: %s" % (cid, rec["issues"]))
            print("        actual=%r expected=%r" % (actual, expected))
        log_lines.append("selftest %-32s %s rounds=%s" % (cid, "PASS" if ok else "FAIL", fmt_rounds(rec)))
    print("      静态自测: %d/%d 通过" % (selftest_ok, len(manifest_rows)))

    # ------------------------------------------------------------------ 随机差分
    print("[5/6] 随机差分：%d 例（模型 + 幂等 + 结构 + 语义）..." % args.random_cases)
    random_total = args.random_cases
    random_match = 0
    random_idem = 0
    random_sem = 0
    random_struct = 0
    random_failures = []
    random_rounds = []
    random_pass_active = defaultdict(int)
    random_pass_changes = defaultdict(int)
    random_cases_path = RANDOM_DIR / "随机用例与结果_random-cases.jsonl"
    random_elapsed = 0.0
    with random_cases_path.open("w", encoding="utf-8") as jf:
        for i in range(1, random_total + 1):
            seed = args.seed_base + i
            text = rm.generate_random(seed)
            inp = text.encode("utf-8")
            orig = rm.parse_program(text)
            proc, ms = run_optimizer(exe, inp, trace=True)
            random_elapsed += ms
            actual = proc.stdout
            trace = parse_trace(proc.stderr)
            try:
                model_out = rm.format_program(rm.optimize(orig))
            except Exception as exc:
                model_out = "MODEL-ERROR: %r" % (exc,)
            match = actual == model_out.encode("utf-8")
            idem_ok = False
            try:
                p2, _ = run_optimizer(exe, with_count(actual.decode("utf-8")), trace=False)
                idem_ok = p2.returncode == 0 and p2.stdout == actual
            except Exception:
                idem_ok = False
            out_ins = rm.parse_output(actual.decode("utf-8", errors="replace"))
            sem_ok = True
            sem_detail = []
            names = rm.all_variable_names(orig)
            try:
                for s in range(3):
                    init = rm.initial_values(names, seed * 10 + s)
                    got1 = rm.execute(orig, init)
                    got2 = rm.execute(out_ins, init)
                    if got1 != got2:
                        sem_ok = False
                        sem_detail.append({"init_seed": seed * 10 + s, "orig": got1, "opt": got2})
                        break
            except Exception as exc:
                sem_ok = False
                sem_detail.append({"exception": repr(exc)})
            issues = check_output(text, actual.decode("utf-8", errors="replace"))
            struct_ok = not issues
            if not match:
                issues.append("与 Python 参考模型输出不一致")
            if not idem_ok:
                issues.append("幂等性失败")
            if not sem_ok:
                issues.append("语义等价性失败")

            random_match += int(match)
            random_idem += int(idem_ok)
            random_sem += int(sem_ok)
            random_struct += int(struct_ok)
            random_rounds.append(trace["rounds_total"])
            for k in PASS_KEYS:
                random_pass_active[k] += trace["pass_active_rounds"][k]
                random_pass_changes[k] += trace["pass_changes"][k]

            rec = {
                "seed": seed, "match": match, "idempotent": idem_ok,
                "semantic_ok": sem_ok, "structure_ok": struct_ok,
                "rounds_total": trace["rounds_total"],
                "effective_rounds": trace["effective_rounds"],
                "input_sha256": sha256_bytes(inp),
                "output_sha256": sha256_bytes(actual),
            }
            jf.write(json.dumps({"seed": seed, "input": text,
                                 "actual": actual.decode("utf-8", errors="replace"),
                                 "expected": model_out,
                                 "meta": rec}, ensure_ascii=False) + "\n")

            if not (match and idem_ok and sem_ok and struct_ok):
                random_failures.append({"seed": seed, "issues": issues,
                                        "semantic_detail": sem_detail,
                                        "input": text,
                                        "actual": actual.decode("utf-8", errors="replace"),
                                        "expected": model_out})
                fail_dir = RESULTS_DIR / "随机差分失败_random-failures"
                fail_dir.mkdir(exist_ok=True)
                (fail_dir / ("seed_%d.in" % seed)).write_text(text, encoding="utf-8")
                (fail_dir / ("seed_%d.actual" % seed)).write_text(
                    actual.decode("utf-8", errors="replace"), encoding="utf-8")
                (fail_dir / ("seed_%d.expected" % seed)).write_text(model_out, encoding="utf-8")

            if i % 200 == 0:
                print("      ... %d/%d" % (i, random_total))

    print("      差分一致 %d/%d，幂等 %d/%d，语义等价 %d/%d，结构 %d/%d" % (
        random_match, random_total, random_idem, random_total,
        random_sem, random_total, random_struct, random_total))
    log_lines.append("")
    log_lines.append("random total=%d match=%d idempotent=%d semantic=%d structure=%d" % (
        random_total, random_match, random_idem, random_sem, random_struct))

    # ------------------------------------------------------------------ 压力用例
    stress_records = []
    if not args.skip_stress:
        print("[6/6] 3000 行压力用例 ...")
        const_lines = ["a0 = 1"]
        const_lines += ["a%d = a%d + 1" % (i, i - 1) for i in range(1, 2999)]
        const_lines += ["print a2998"]
        copy_lines = ["v0 = seed"]
        copy_lines += ["v%d = v%d" % (i, i - 1) for i in range(1, 2999)]
        copy_lines += ["print v2998"]
        # generate_random 返回带首行 n 的完整输入；这里只取正文，统一由下方循环补 n。
        mixed_full = rm.generate_random(424242, exact_n=3000)
        mixed_text = "\n".join(mixed_full.splitlines()[1:]) + "\n"

        stress_specs = [
            ("const_add_chain_3000", "\n".join(const_lines) + "\n", "print 2999\n", "常量传播/折叠链：每轮推进一条，考验 O(n) 轮固定点"),
            ("copy_chain_3000", "\n".join(copy_lines) + "\n", "print seed\n", "链式拷贝一次性压平到根并 DCE"),
            ("random_mixed_3000", mixed_text, None, "3000 行随机混合程序（含常量、拷贝、失效、覆盖、除法）"),
        ]
        for sid, body, expected, note in stress_specs:
            lines = [ln for ln in body.splitlines() if ln.strip()]
            text = "%d\n%s\n" % (len(lines), "\n".join(lines))
            inp = text.encode("utf-8")
            proc, ms = run_optimizer(exe, inp, trace=True, timeout=300)
            actual = proc.stdout
            trace = parse_trace(proc.stderr)
            (STRESS_DIR / (sid + ".in")).write_bytes(inp)
            (STRESS_DIR / (sid + ".actual")).write_bytes(actual)
            if expected is not None:
                (STRESS_DIR / (sid + ".out")).write_bytes(expected.encode("utf-8"))
            p2, ms2 = run_optimizer(exe, with_count(actual.decode("utf-8")), trace=False, timeout=300)
            idem_ok = p2.returncode == 0 and p2.stdout == actual
            expected_ok = None if expected is None else actual == expected.encode("utf-8")
            model_ok = None
            if sid == "random_mixed_3000":
                # 参考模型仅用于抽样交叉核对（Python 字典实现，3000 行也可运行）
                try:
                    t_model = time.perf_counter()
                    model_out = rm.format_program(rm.optimize(rm.parse_program(text)))
                    model_ok = model_out.encode("utf-8") == actual
                    model_ms = (time.perf_counter() - t_model) * 1000
                except Exception as exc:
                    model_ok = False
                    model_ms = None
                    print("      模型处理压力用例异常: %r" % (exc,))
            else:
                model_ok = None
                model_ms = None
            srec = {
                "id": sid, "note": note, "input_lines": len(lines),
                "output_lines": len([x for x in actual.decode("utf-8").splitlines() if x.strip()]),
                "rounds_total": trace["rounds_total"],
                "effective_rounds": trace["effective_rounds"],
                "total_changes": trace["total_changes"],
                "elapsed_ms": round(ms, 3),
                "idem_elapsed_ms": round(ms2, 3),
                "expected_match": expected_ok,
                "idempotent": idem_ok,
                "model_match": model_ok,
                "model_elapsed_ms": round(model_ms, 2) if model_ms is not None else None,
                "returncode": proc.returncode,
                "output_head": actual.decode("utf-8", errors="replace").splitlines()[:3],
                "output_tail": actual.decode("utf-8", errors="replace").splitlines()[-3:],
            }
            if expected is None:
                (STRESS_DIR / (sid + ".expected-model")).write_bytes(
                    rm.format_program(rm.optimize(rm.parse_program(text))).encode("utf-8"))
            stress_records.append(srec)
            print("      %-22s rounds=%s effective=%s time=%.1fms idem=%s expected=%s model=%s" % (
                sid, srec["rounds_total"], srec["effective_rounds"], ms,
                idem_ok, expected_ok, model_ok))
            log_lines.append("stress %-22s rounds=%s effective=%s elapsed_ms=%.2f idem=%s expected=%s model=%s" % (
                sid, srec["rounds_total"], srec["effective_rounds"], ms,
                idem_ok, expected_ok, model_ok))
    else:
        print("[6/6] 已跳过压力用例")

    # ------------------------------------------------------------------ 统计与写出
    total_elapsed = time.perf_counter() - t_start
    public_records = [r for r in records if r["kind"] == "public"]
    selftest_records = [r for r in records if r["kind"] == "selftest"]

    def count(records_, key):
        return sum(1 for r in records_ if r.get(key) is True)

    def count_eq(records_, key, value=True):
        return sum(1 for r in records_ if r.get(key) == value)

    deterministic = public_records + selftest_records
    all_ok = (all(r["expected_match"] and r["idempotent"] and r["model_match"] and r["structure_ok"]
                  for r in deterministic)
              and random_match == random_total and random_idem == random_total
              and random_sem == random_total and random_struct == random_total
              and all(s["idempotent"] and s["expected_match"] is not False
                      and s["model_match"] is not False for s in stress_records))

    stats = {
        "meta": {
            "generated_at": started,
            "finished_at": now_iso(),
            "elapsed_seconds": round(total_elapsed, 2),
            "compiler": cver,
            "compiler_path": cc,
            "build_command": build_log["command"],
            "build_returncode": build_log["returncode"],
            "build_stderr": build_log["stderr"],
            "exe_path": str(exe),
            "note": "构建产物位于课程外 .compilers-work，提交目录不含二进制",
            "random_seed_formula": "seed = %d + i, i=1..%d" % (args.seed_base, random_total),
            "random_initial_value_seeds": "seed*10 + {0,1,2}",
        },
        "summary": {
            "all_ok": all_ok,
            "public": {"total": len(public_records),
                       "expected_match": count(public_records, "expected_match"),
                       "idempotent": count(public_records, "idempotent"),
                       "model_match": count(public_records, "model_match"),
                       "structure_ok": count(public_records, "structure_ok")},
            "selftest": {"total": len(selftest_records),
                         "expected_match": count(selftest_records, "expected_match"),
                         "idempotent": count(selftest_records, "idempotent"),
                         "model_match": count(selftest_records, "model_match"),
                         "structure_ok": count(selftest_records, "structure_ok")},
            "deterministic_total": len(deterministic),
            "deterministic_all_ok": sum(
                1 for r in deterministic
                if r["expected_match"] and r["idempotent"] and r["model_match"] and r["structure_ok"]),
            "random": {"total": random_total, "model_match": random_match,
                       "idempotent": random_idem, "semantic_ok": random_sem,
                       "structure_ok": random_struct, "failures": len(random_failures),
                       "elapsed_ms_sum": round(random_elapsed, 1)},
            "stress": {"total": len(stress_records),
                       "idempotent": sum(1 for s in stress_records if s["idempotent"]),
                       "expected_match_or_na": sum(1 for s in stress_records if s["expected_match"] is not False),
                       "model_match_or_na": sum(1 for s in stress_records if s["model_match"] is not False)},
        },
        "rounds": {
            "deterministic_public_and_selftest": {
                "count": len(all_rounds),
                "rounds_total_min": min(all_rounds) if all_rounds else 0,
                "rounds_total_median": statistics.median(all_rounds) if all_rounds else 0,
                "rounds_total_max": max(all_rounds) if all_rounds else 0,
                "rounds_total_mean": round(statistics.mean(all_rounds), 3) if all_rounds else 0,
                "by_case": {r["id"]: r["rounds_total"] for r in deterministic},
                "effective_by_case": {r["id"]: r["effective_rounds"] for r in deterministic},
            },
            "random": {
                "count": len(random_rounds),
                "rounds_total_min": min(random_rounds) if random_rounds else 0,
                "rounds_total_median": statistics.median(random_rounds) if random_rounds else 0,
                "rounds_total_mean": round(statistics.mean(random_rounds), 3) if random_rounds else 0,
                "rounds_total_max": max(random_rounds) if random_rounds else 0,
                "histogram": dict(sorted(Counter(random_rounds).items())),
                "pass_active_rounds": dict(random_pass_active),
                "pass_changes": dict(random_pass_changes),
            },
            "deterministic_pass_active_rounds": dict(pass_active),
            "deterministic_pass_changes": dict(pass_changes),
        },
        "pass_display_names": {
            "const_prop": "常量传播", "copy_prop": "拷贝传播", "const_fold": "常量折叠",
            "algebraic": "代数化简", "dce": "死代码删除",
        },
        "records": [
            {k: v for k, v in r.items() if k not in ("issues",) or v}
            for r in records
        ],
        "random_failures": random_failures[:20],
        "stress": stress_records,
    }

    (RESULTS_DIR / "测试统计_statistics.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # -------- Markdown 汇总 --------
    md = []
    md.append("# 实验五 三地址码优化 验证结果汇总\n")
    md.append("- 生成时间：%s；总耗时：%.2f s" % (started, total_elapsed))
    md.append("- 编译器：%s" % cver)
    md.append("- 构建命令：`%s`" % " ".join(build_log["command"]))
    md.append("- 构建返回码：%d（-Werror 下零告警）；构建产物在课程外目录" % build_log["returncode"])
    md.append("- 总体结论：**%s**" % ("全部通过" if all_ok else "存在失败，请查看下文"))
    md.append("")
    md.append("## 1. 公开样例（4/4）\n")
    md.append("| 样例 | 输入条数 | 输出条数 | 与 .out 逐字节一致 | 幂等 | 参考模型一致 | 结构检查 | 总轮次(含确认轮) | 有效轮次 | 实际输出 |")
    md.append("|---|---:|---:|---|---|---|---|---:|---:|---|")
    for r in public_records:
        out = (ACTUAL_DIR / ("public_%s.out" % r["id"])).read_text(encoding="utf-8").replace("\n", " / ").strip()
        md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | `%s` |" % (
            r["id"], r["input_lines"], r["output_lines"],
            "PASS" if r["expected_match"] else "FAIL",
            "PASS" if r["idempotent"] else "FAIL",
            "PASS" if r["model_match"] else "FAIL",
            "PASS" if r["structure_ok"] else "FAIL",
            r["rounds_total"], r["effective_rounds"], out))
    md.append("")
    md.append("## 2. 静态自测（33 个）\n")
    cats = []
    for r in selftest_records:
        if r["category"] not in cats:
            cats.append(r["category"])
    md.append("| 序号 | 用例 id | 类别 | 说明 | 输入→输出条数 | 期望一致 | 幂等 | 参考模型 | 结构 | 总轮次 |")
    md.append("|---:|---|---|---|---|---|---|---|---|---:|")
    for idx, r in enumerate(selftest_records, 1):
        md.append("| %d | `%s` | %s | %s | %d→%d | %s | %s | %s | %s | %s |" % (
            idx, r["id"], r["category"], r["title"].replace("|", "\\|"),
            r["input_lines"], r["output_lines"],
            "PASS" if r["expected_match"] else "FAIL",
            "PASS" if r["idempotent"] else "FAIL",
            "PASS" if r["model_match"] else "FAIL",
            "PASS" if r["structure_ok"] else "FAIL",
            r["rounds_total"]))
    md.append("")
    md.append("## 3. 随机差分（%d 例）\n" % random_total)
    md.append("- 随机种子：`seed = %d + i, i = 1..%d`；生成器见 `脚本_scripts/reference_model.py` 的 `generate_random`。" % (args.seed_base, random_total))
    md.append("- 与 Python 参考模型逐字节一致：**%d/%d**" % (random_match, random_total))
    md.append("- 幂等（输出再喂入仍相同）：**%d/%d**" % (random_idem, random_total))
    md.append("- 解释执行语义等价（每例 3 组随机初值）：**%d/%d**" % (random_sem, random_total))
    md.append("- 结构约束（规范格式/不新增变量/顺序子序列/不动点）：**%d/%d**" % (random_struct, random_total))
    md.append("- 失败数：%d；随机用例与真实输出保存在 `随机差分_random-diff/随机用例与结果_random-cases.jsonl`。" % len(random_failures))
    md.append("")
    md.append("随机用例轮次分布（总轮次，含最后无变化确认轮）：min=%s, median=%s, mean=%s, max=%s；直方图：`%s`。" % (
        stats["rounds"]["random"]["rounds_total_min"],
        stats["rounds"]["random"]["rounds_total_median"],
        stats["rounds"]["random"]["rounds_total_mean"],
        stats["rounds"]["random"]["rounds_total_max"],
        stats["rounds"]["random"]["histogram"]))
    md.append("")
    md.append("## 4. 3000 行压力用例\n")
    md.append("| 用例 | 输入条数 | 输出条数 | 总轮次 | 有效轮次 | 耗时(ms) | 幂等 | 期望匹配 | 参考模型 | 输出摘要 |")
    md.append("|---|---:|---:|---:|---:|---:|---|---|---|---|")
    for s in stress_records:
        tail = " / ".join(s["output_tail"])
        md.append("| `%s` | %d | %d | %s | %s | %.1f | %s | %s | %s | `%s` |" % (
            s["id"], s["input_lines"], s["output_lines"], s["rounds_total"],
            s["effective_rounds"], s["elapsed_ms"],
            "PASS" if s["idempotent"] else "FAIL",
            "N/A" if s["expected_match"] is None else ("PASS" if s["expected_match"] else "FAIL"),
            "N/A" if s["model_match"] is None else ("PASS" if s["model_match"] else "FAIL"),
            tail))
    md.append("")
    md.append("## 5. 五阶段触发统计\n")
    md.append("说明：统计“该阶段在多少轮中产生了改动”与“累计改写计数”；一次指令改写或一次操作数替换均计 1。\n")
    md.append("| 阶段 | 公开+自测 有效轮次中的活跃轮数 | 公开+自测 累计改写计数 | 随机 1000 例 活跃轮数 | 随机 1000 例 累计改写计数 |")
    md.append("|---|---:|---:|---:|---:|")
    names = stats["pass_display_names"]
    for k in PASS_KEYS:
        md.append("| %s `%s` | %d | %d | %d | %d |" % (
            names[k], k, pass_active[k], pass_changes[k],
            random_pass_active[k], random_pass_changes[k]))
    md.append("")
    md.append("公开+自测的轮次统计：共 %d 个确定性用例，总轮次 min=%s / median=%s / max=%s / mean=%s。" % (
        len(all_rounds),
        min(all_rounds) if all_rounds else 0,
        statistics.median(all_rounds) if all_rounds else 0,
        max(all_rounds) if all_rounds else 0,
        round(statistics.mean(all_rounds), 3) if all_rounds else 0))
    md.append("")
    md.append("## 6. 失败明细\n")
    if not random_failures and all(r["structure_ok"] and r["expected_match"] and r["idempotent"] and r["model_match"] for r in deterministic):
        md.append("无。全部公开样例、静态自测、随机差分与压力用例均通过。\n")
    else:
        for f in random_failures:
            md.append("- random seed %s: %s" % (f["seed"], f["issues"]))
        for r in deterministic:
            if r["issues"]:
                md.append("- %s: %s" % (r["id"], r["issues"]))
    md.append("")
    md.append("## 7. 复现\n")
    md.append("```powershell")
    md.append("# Windows 宿主机（bundled Python 或任意 Python 3.9+）")
    md.append("python 验证_verification/脚本_scripts/run_verification.py")
    md.append("```")
    md.append("")
    md.append("等价地，在 WSL 中：`python3 验证_verification/脚本_scripts/run_verification.py`（编译器自动选择 gcc）。")
    md.append("")
    (RESULTS_DIR / "测试结果汇总_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    (RESULTS_DIR / "运行日志_run-log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    # 构建日志（独立文件）
    (RESULTS_DIR / "构建日志_build-log.txt").write_text(
        "compiler: %s\ncommand: %s\nreturncode: %d\nelapsed_ms: %.2f\nstderr:\n%s\n" % (
            cver, " ".join(build_log["command"]), build_log["returncode"],
            build_log["elapsed_ms"], build_log["stderr"] or "(empty)"),
        encoding="utf-8")

    print("")
    print("总体: %s" % ("ALL PASS" if all_ok else "FAILURES PRESENT"))
    print("公开 %d/%d，静态自测 %d/%d，随机差分 %d/%d，幂等(随机) %d/%d，语义 %d/%d" % (
        count(public_records, "expected_match"), len(public_records),
        count(selftest_records, "expected_match"), len(selftest_records),
        random_match, random_total, random_idem, random_total,
        random_sem, random_total))
    print("结果: %s" % RESULTS_DIR)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
