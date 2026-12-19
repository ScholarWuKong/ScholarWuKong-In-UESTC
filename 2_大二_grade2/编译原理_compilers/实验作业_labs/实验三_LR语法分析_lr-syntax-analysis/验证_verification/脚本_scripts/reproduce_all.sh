#!/usr/bin/env bash
# 实验三 LR 语法分析：一键复现全部验证（在 WSL Ubuntu 22.04 中运行）
#
#   bash 验证_verification/脚本_scripts/reproduce_all.sh [工作目录]
#
# 做的事：
#   1. 把「参考实现_reference」复制到临时目录（补 node_type.h）用 bison/flex/gcc 构建基线；
#   2. 把「提交_submission」复制到临时目录 make 构建最终实现，并 make check 核对题面示例；
#   3. 用同一套 run_batch.py 对实验一 100 个 .sy 样例分别跑基线与最终实现；
#   4. 用 ASan+UBSan 重新构建最终实现并跑 100 例，检查内存/未定义行为错误；
#   5. 用 compare_runs.py 生成基线→最终的修复对比；
#   6. 用 run_directed.py 运行 21 个定向用例（正向精确比对、负向断言退出码/stderr）；
#   7. 将全部原始 per-file 输出、记录和摘要留在工作目录（默认在课程外的
#      D:\ScholarWuKong\.compilers-work\lab3-lr-work\reproduce），不污染实验目录。
#
# 依赖：bison 3.8.2、flex 2.6.4、gcc 11.4、python3（WSL 自带）。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"          # 验证_verification
LAB="$(cd "$HERE/.." && pwd)"                                      # 实验三目录
SUBMIT="$LAB/提交_submission"
REF="$LAB/参考实现_reference"
DATA="$LAB/../实验一_词法分析_lexical-analysis/测试数据_test-data"
WORK="${1:-/mnt/d/ScholarWuKong/.compilers-work/lab3-lr-work/reproduce}"
SCRIPTS="$HERE/脚本_scripts"
RESULTS="$WORK/results_full"
DIRECTED="$WORK/directed"
BISON="${BISON:-bison}"; FLEX="${FLEX:-flex}"; CC="${CC:-gcc}"

rm -rf "$WORK"
mkdir -p "$WORK/reference_build" "$WORK/final_build" "$WORK/final_asan" "$RESULTS"

echo "== [1/6] 构建参考实现基线（补 node_type.h） =="
cp "$REF"/*.c "$REF"/*.h "$REF"/*.l "$REF"/*.y "$WORK/reference_build/"
cp "$SUBMIT/node_type.h" "$WORK/reference_build/"
( cd "$WORK/reference_build" && "$BISON" -d Irparser.y && "$FLEX" -o lex.yy.c lrlex.l &&
  "$CC" -O2 -g -I. -o lrparser ast.c lex.yy.c Irparser.tab.c main.c -lm ) >/dev/null
echo "   reference baseline built: $WORK/reference_build/lrparser"

echo "== [2/6] 构建最终实现并核对题面示例 =="
cp "$SUBMIT"/*.c "$SUBMIT"/*.h "$SUBMIT"/*.l "$SUBMIT"/*.y "$SUBMIT"/Makefile "$WORK/final_build/"
( cd "$WORK/final_build" && make clean >/dev/null 2>&1; make ) 2>&1 | grep -v 'Clock skew\|modification time' || true
( cd "$WORK/final_build" && make check ) 2>&1 | grep -v 'Clock skew\|modification time' || true

echo "== [3/6] 批量运行：参考实现基线 + 最终实现（100 个 .sy，10s/例） =="
python3 "$SCRIPTS/run_batch.py" --parser "$WORK/reference_build/lrparser" --data-dir "$DATA" \
  --out-dir "$RESULTS" --label "参考实现基线_reference-baseline" --timeout 10 >/dev/null
python3 "$SCRIPTS/run_batch.py" --parser "$WORK/final_build/lrparser" --data-dir "$DATA" \
  --out-dir "$RESULTS" --label "最终实现_final" --timeout 10 >/dev/null
echo "   done: $RESULTS/参考实现基线_reference-baseline/summary.md ; $RESULTS/最终实现_final/summary.md"

echo "== [4/6] ASan+UBSan 重新构建最终实现并跑 100 例 =="
cp "$SUBMIT"/*.c "$SUBMIT"/*.h "$SUBMIT"/*.l "$SUBMIT"/*.y "$WORK/final_asan/"
( cd "$WORK/final_asan" && "$BISON" -d -o lrparser.tab.c lrparser.y && "$FLEX" -o lex.yy.c lrlex.l &&
  "$CC" -O1 -g -std=gnu11 -Wall -Wextra -I. -fsanitize=address,undefined -fno-omit-frame-pointer \
    -o lrparser_asan lrparser.tab.c lex.yy.c ast.c main.c -lm )
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
  python3 "$SCRIPTS/run_batch.py" --parser "$WORK/final_asan/lrparser_asan" --data-dir "$DATA" \
  --out-dir "$RESULTS" --label "内存检查_final-asan" --timeout 30 >/dev/null
echo "   done: $RESULTS/内存检查_final-asan/summary.md"

echo "== [5/6] 生成对比 =="
python3 "$SCRIPTS/compare_runs.py" --results "$RESULTS" \
  --a "参考实现基线_reference-baseline" --b "最终实现_final" >/dev/null
python3 "$SCRIPTS/compare_runs.py" --results "$RESULTS" \
  --a "最终实现_final" --b "内存检查_final-asan" >/dev/null
echo "   done: $RESULTS/对比_compare_参考实现基线_reference-baseline_vs_最终实现_final.md"

echo "== [6/6] 定向用例（21 个：15 正向 + 6 负向） =="
python3 "$SCRIPTS/run_directed.py" --parser "$WORK/final_build/lrparser" --out-dir "$DIRECTED"

echo
echo "全部完成。原始结果与摘要位于：$WORK"
echo "课程内精简结果位于：$HERE/结果_results"
