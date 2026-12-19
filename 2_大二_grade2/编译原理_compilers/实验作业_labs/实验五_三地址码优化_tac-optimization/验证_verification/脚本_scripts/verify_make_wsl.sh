#!/usr/bin/env bash
# 在 WSL Ubuntu 下用 Makefile 构建并复验 4 个公开样例（构建产物放在课程外）。
# 用法：bash 验证_verification/脚本_scripts/verify_make_wsl.sh
# 可选环境变量：TAC_WORK_DIR 指定构建目录。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
WORK="${TAC_WORK_DIR:-/mnt/d/ScholarWuKong/.compilers-work/lab5-tac}"
OUT="$WORK/tac_optimizer_wsl"
LOG="$LAB_ROOT/验证_verification/结果_results/构建_wsl-make-log.txt"
mkdir -p "$WORK"

{
  echo "== WSL Makefile 构建与公开样例复验 =="
  date '+%Y-%m-%d %H:%M:%S %z'
  echo "--- gcc ---"
  gcc --version | head -n 1
  echo "--- make ---"
  make --version | head -n 1
  echo "--- build: make -C 提交_submission OUT=$OUT ---"
  make -C "$LAB_ROOT/提交_submission" OUT="$OUT"
  echo "--- run public samples under WSL ---"
  ok=0
  for stem in opt.2 opt.8 opt.12 opt.18; do
    act="$WORK/${stem}.wsl.actual"
    "$OUT" < "$LAB_ROOT/测试数据_test-data/公开样例_public-samples/${stem}.in" > "$act"
    if cmp -s "$act" "$LAB_ROOT/测试数据_test-data/公开样例_public-samples/${stem}.out"; then
      echo "PASS $stem"
      ok=$((ok + 1))
    else
      echo "FAIL $stem"
      diff -u "$LAB_ROOT/测试数据_test-data/公开样例_public-samples/${stem}.out" "$act" || true
    fi
  done
  echo "public passed: $ok/4"
  echo "note: 构建产物仅位于课程外的 $OUT，提交目录无二进制"
  test "$ok" -eq 4
} 2>&1 | tee "$LOG"
