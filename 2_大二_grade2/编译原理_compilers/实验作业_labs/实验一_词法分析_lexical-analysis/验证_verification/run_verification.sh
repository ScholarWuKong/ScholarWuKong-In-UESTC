#!/usr/bin/env bash
# 实验一 词法分析：一键构建 + 验证。请在 WSL/Linux 下运行（需要 flex 与 gcc）。
set -euo pipefail
cd "$(dirname "$0")"
exec python3 run_verification.py "$@"
