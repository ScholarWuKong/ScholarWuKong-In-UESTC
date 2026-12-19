# 批量测试摘要：内存检查_final-asan

- 生成时间：2026-12-19 20:46:32
- 分析器：`/mnt/d/ScholarWuKong/.compilers-work/lab3-lr-work/reproduce/final_asan/lrparser_asan`
- 数据目录：`/mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验一_词法分析_lexical-analysis/测试数据_test-data`（只读）
- 目录内文件总数：125，扩展名分布：{'(none)': 1, '.sy': 100, '.in': 24}
- 实际批跑源程序（*.sy）：100 个；超时阈值 30s/个
- 总耗时：3.13s

## 状态统计

| 状态 | 数量 | 占比 |
|---|---:|---:|
| OK | 100 | 100.0% |
| **合计** | **100** | 100.0% |

“OK” 指语法分析正常结束且输出了 AST（不表示语义正确）；其中含 `NOT Implemented` 兜底行的用例数：0

## 非 OK 用例

（无）

## 含 NOT Implemented 兜底输出的用例（若有）

（无）

## 最慢的 10 个用例

| 文件 | 耗时(s) |
|---|---:|
| 86_long_code2.sy | 0.048 |
| 82_long_func.sy | 0.025 |
| 92_register_alloc.sy | 0.024 |
| 49_if_complex_expr.sy | 0.022 |
| 55_sort_test1.sy | 0.022 |
| 68_brainfk.sy | 0.022 |
| 69_expr_eval.sy | 0.022 |
| 80_chaos_token.sy | 0.022 |
| 87_many_params.sy | 0.022 |
| 95_float.sy | 0.022 |
