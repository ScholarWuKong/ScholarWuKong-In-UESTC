#!/usr/bin/env bash
# 实验四「代码生成」验收入口（WSL Ubuntu 22.04）。
#
# 用法（路径按实际挂载点替换；在 WSL 中即 /mnt/d/...）：
#   bash 验证_verification/verify.sh
#   bash 验证_verification/verify.sh --label 基线 --out 验证_verification/输出_outputs/基线_baseline
#   bash 验证_verification/verify.sh --baseline-json 验证_verification/输出_outputs/基线_baseline/汇总_summary.json \
#        --summary 验证_verification/结果摘要.md
#
# 依赖：bash、python3、make、gcc、flex、bison、clang、opt、llvm-as、llvm-link、lli、nm。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/verify.py" "$@"
