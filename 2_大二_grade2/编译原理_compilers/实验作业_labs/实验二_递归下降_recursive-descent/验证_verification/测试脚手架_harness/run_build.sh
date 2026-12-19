#!/usr/bin/env bash
# 构建本地自建 harness 版解析器驱动（临时产物放在课程外 .compilers-work/lab2-build）。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LAB_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
BUILD_DIR="${RD_LAB2_BUILD_DIR:-/mnt/d/ScholarWuKong/.compilers-work/lab2-build}"
INC_DIR="$LAB_ROOT/验证_verification/测试脚手架_harness/官方预编译库_official-lib"
PARSER="$LAB_ROOT/提交_submission/rd_parser.c"

mkdir -p "$BUILD_DIR"

gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror \
    -I"$INC_DIR" \
    "$SCRIPT_DIR/词法分析_lexer.c" \
    "$SCRIPT_DIR/平台函数实现_rd-support.c" \
    "$SCRIPT_DIR/测试驱动_rd-driver.c" \
    "$PARSER" \
    -o "$BUILD_DIR/rd_driver_harness" -lm

echo "已构建: $BUILD_DIR/rd_driver_harness"
