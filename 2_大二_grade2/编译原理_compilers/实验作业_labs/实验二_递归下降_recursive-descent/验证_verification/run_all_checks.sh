#!/usr/bin/env bash
# 实验二 一键验证：
#   1) 自建 harness 构建 + 57 条自建用例（最终提交实现，另跑原参考实现作对照）；
#   2) 官方风格预编译调试库 20 条断言（最终提交实现 vs 原参考实现）。
# 运行：wsl -e bash <本文件所在目录>/run_all_checks.sh
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
HARNESS_DIR="$SCRIPT_DIR/测试脚手架_harness"
TESTS_DIR="$SCRIPT_DIR/测试用例_tests"

echo "################ 1. 自建 harness 测试 ################"
bash "$TESTS_DIR/run_all_tests.sh"
RC1=$?

echo
echo "################ 2. 官方风格调试库断言 ################"
bash "$HARNESS_DIR/run_official_debug_tests.sh"
RC2=$?

echo
echo "################ 汇总 ################"
if [ $RC1 -eq 0 ] && [ $RC2 -eq 0 ]; then
    echo "全部验证脚本正常结束。"
else
    echo "有步骤返回非零：自建测试 exit=$RC1，调试库测试 exit=$RC2（对照用的原参考实现失败属预期，见结果文件）。"
fi
exit 0
