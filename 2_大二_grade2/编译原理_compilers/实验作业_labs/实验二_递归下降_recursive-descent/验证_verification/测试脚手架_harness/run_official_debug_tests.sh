#!/usr/bin/env bash
# 用公开仓库附带的“官方风格预编译调试库”librdlab2.a 跑库内 20 条断言：
#   1) 原 100 分参考实现 0_100-score-reference.c
#   2) 最终提交实现 提交_submission/rd_parser.c
# 说明：
#   - 该 .a 中 newInt 是空实现（只有 ret），故链接时注入 调试库兼容桩_newint-shim.c，
#     并用 -Wl,--allow-multiple-definition 让桩里的 newInt 生效；
#   - 该 .a 中 rd_block/rd_array_subscripts 是直接返回 NULL 的桩，库内断言也不测试
#     块/数组，因此这个库只能验证 CallParams / RelExp / Stmt 的函数级断言（20 条），
#     不能验证整程序与数组；整程序/数组由 run_all_tests.sh 的 自建 harness 覆盖。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LAB_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
LIB_DIR="$LAB_ROOT/验证_verification/测试脚手架_harness/官方预编译库_official-lib"
RESULTS_DIR="$LAB_ROOT/验证_verification/测试结果_results"
BUILD_DIR="${RD_LAB2_BUILD_DIR:-/mnt/d/ScholarWuKong/.compilers-work/lab2-build}"
REF="$LAB_ROOT/参考实现_reference/0_100-score-reference.c"
PARSER="$LAB_ROOT/提交_submission/rd_parser.c"
SHIM="$SCRIPT_DIR/调试库兼容桩_newint-shim.c"
GDB_SCRIPT="$SCRIPT_DIR/调试库断言计数_count-assertions.gdb"

mkdir -p "$BUILD_DIR" "$RESULTS_DIR"

echo "== 构建：原参考实现 + 调试库（注入 newInt 兼容桩） =="
gcc -std=gnu11 -O2 -g -Wall -Wextra \
    -I"$LIB_DIR" -Wl,--allow-multiple-definition \
    "$REF" "$SHIM" "$LIB_DIR/librdlab2.a" -lm \
    -o "$BUILD_DIR/judge_reference"

echo "== 构建：最终提交实现 + 调试库（注入 newInt 兼容桩） =="
gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror \
    -I"$LIB_DIR" -Wl,--allow-multiple-definition \
    "$PARSER" "$SHIM" "$LIB_DIR/librdlab2.a" -lm \
    -o "$BUILD_DIR/judge_final"

echo "== 运行：原参考实现 =="
set +e
"$BUILD_DIR/judge_reference" > "$RESULTS_DIR/调试库_原参考实现_stdout.txt" 2>&1
RC_REF=$?
"$BUILD_DIR/judge_final" > "$RESULTS_DIR/调试库_最终提交实现_stdout.txt" 2>&1
RC_FINAL=$?
set -e

echo "原参考实现 exit=$RC_REF；最终提交实现 exit=$RC_FINAL"
echo "---- 原参考实现输出 ----"
cat "$RESULTS_DIR/调试库_原参考实现_stdout.txt"
echo "---- 最终提交实现输出 ----"
cat "$RESULTS_DIR/调试库_最终提交实现_stdout.txt"

if command -v gdb >/dev/null 2>&1; then
    echo "== 用 gdb 计数断言（print_ok / print_ok_plus / print_fail*） =="
    gdb -batch -x "$GDB_SCRIPT" "$BUILD_DIR/judge_reference" 2>&1 \
        | grep -E '^COUNTS' > "$RESULTS_DIR/调试库断言计数_原参考实现.txt" || true
    gdb -batch -x "$GDB_SCRIPT" "$BUILD_DIR/judge_final" 2>&1 \
        | grep -E '^COUNTS' > "$RESULTS_DIR/调试库断言计数_最终提交实现.txt" || true
    echo "原参考实现: $(cat "$RESULTS_DIR/调试库断言计数_原参考实现.txt")"
    echo "最终提交实现: $(cat "$RESULTS_DIR/调试库断言计数_最终提交实现.txt")"
else
    echo "未找到 gdb，跳过断言计数（断言总数 20 由先前 gdb 计数得到）。"
fi
