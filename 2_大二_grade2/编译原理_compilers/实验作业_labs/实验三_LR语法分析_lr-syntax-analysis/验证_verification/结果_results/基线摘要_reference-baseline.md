# 批量测试摘要：参考实现基线_reference-baseline

- 生成时间：2026-12-19 20:46:24
- 分析器：`/mnt/d/ScholarWuKong/.compilers-work/lab3-lr-work/reproduce/reference_build/lrparser`
- 数据目录：`/mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验一_词法分析_lexical-analysis/测试数据_test-data`（只读）
- 目录内文件总数：125，扩展名分布：{'(none)': 1, '.sy': 100, '.in': 24}
- 实际批跑源程序（*.sy）：100 个；超时阈值 10s/个
- 总耗时：2.82s

## 状态统计

| 状态 | 数量 | 占比 |
|---|---:|---:|
| OK | 61 | 61.0% |
| SYNTAX_ERROR | 9 | 9.0% |
| CRASH | 30 | 30.0% |
| **合计** | **100** | 100.0% |

“OK” 指语法分析正常结束且输出了 AST（不表示语义正确）；其中含 `NOT Implemented` 兜底行的用例数：0

## 非 OK 用例

| 文件 | 状态 | 返回码/信号 | stderr 摘要 |
|---|---|---|---|
| 21_if_test2.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 22_if_test3.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 23_if_test4.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 24_if_test5.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 25_while_if.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 26_while_test1.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 27_while_test2.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 28_while_test3.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 33_while_if_test3.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 41_unary_op2.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 42_empty_stmt.sy | CRASH | -11 SIGSEGV |  |
| 45_comment1.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 47_hex_oct_add.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 51_short_circuit3.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 55_sort_test1.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 56_sort_test2.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 57_sort_test3.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 58_sort_test4.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 59_sort_test5.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 60_sort_test6.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 61_sort_test7.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 68_brainfk.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 69_expr_eval.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 70_dijkstra.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 71_full_conn.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 73_int_io.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 74_kmp.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 75_max_flow.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 76_n_queens.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 77_substr.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 79_var_name.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 80_chaos_token.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 81_skip_spaces.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 82_long_func.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 83_long_array.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 85_long_code.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 87_many_params.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 89_many_globals.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 95_float.sy | SYNTAX_ERROR | 0  | error:syntax error |

## 含 NOT Implemented 兜底输出的用例（若有）

（无）

## 最慢的 10 个用例

| 文件 | 耗时(s) |
|---|---:|
| 33_while_if_test3.sy | 0.029 |
| 42_empty_stmt.sy | 0.029 |
| 56_sort_test2.sy | 0.029 |
| 86_long_code2.sy | 0.028 |
| 55_sort_test1.sy | 0.027 |
| 57_sort_test3.sy | 0.026 |
| 58_sort_test4.sy | 0.025 |
| 21_if_test2.sy | 0.024 |
| 26_while_test1.sy | 0.024 |
| 60_sort_test6.sy | 0.024 |
