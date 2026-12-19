#!/usr/bin/env bash
# 构建并运行自建 harness 测试集（最终提交实现 + 原参考实现对照）。
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LAB_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
HARNESS_DIR="$LAB_ROOT/验证_verification/测试脚手架_harness"
RESULTS_DIR="$LAB_ROOT/验证_verification/测试结果_results"
BUILD_DIR="${RD_LAB2_BUILD_DIR:-/mnt/d/ScholarWuKong/.compilers-work/lab2-build}"
INC_DIR="$HARNESS_DIR/官方预编译库_official-lib"
PARSER="$LAB_ROOT/提交_submission/rd_parser.c"
REF="$LAB_ROOT/参考实现_reference/0_100-score-reference.c"

mkdir -p "$BUILD_DIR" "$RESULTS_DIR"

echo "===== [1/3] 构建自建 harness（最终提交实现） ====="
bash "$HARNESS_DIR/run_build.sh"

echo "===== [2/3] 构建自建 harness（原参考实现，用于对照） ====="
gcc -std=gnu11 -O2 -g -Wall -Wextra \
    -I"$INC_DIR" \
    "$HARNESS_DIR/词法分析_lexer.c" \
    "$HARNESS_DIR/平台函数实现_rd-support.c" \
    "$HARNESS_DIR/测试驱动_rd-driver.c" \
    "$REF" \
    -o "$BUILD_DIR/rd_driver_reference" -lm

echo "===== [3/3] 运行自建测试集 ====="
echo "--- 最终提交实现 ---"
python3 "$SCRIPT_DIR/run_tests.py" \
    --driver "$BUILD_DIR/rd_driver_harness" \
    --result "$RESULTS_DIR/自建用例_最终提交实现.txt"
RC_FINAL=$?
echo "最终提交实现 run_tests exit=$RC_FINAL"

echo "--- 原参考实现（对照） ---"
python3 "$SCRIPT_DIR/run_tests.py" \
    --driver "$BUILD_DIR/rd_driver_reference" \
    --result "$RESULTS_DIR/自建用例_原参考实现.txt"
RC_REF=$?
echo "原参考实现 run_tests exit=$RC_REF"

exit $RC_FINAL
