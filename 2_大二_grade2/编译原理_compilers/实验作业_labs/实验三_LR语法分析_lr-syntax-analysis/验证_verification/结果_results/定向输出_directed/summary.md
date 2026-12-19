# 定向用例运行结果（2026-12-19 20:46:35）

- 分析器：`/mnt/d/ScholarWuKong/.compilers-work/lab3-lr-work/reproduce/final_build/lrparser`
- 正向用例 15 个（精确比对 stdout）、负向用例 6 个（退出码/stderr 断言）
- 通过 **21/21**，失败 0

| 用例 | 类型 | 结果 | 退出码 | stdout 行数 | 说明 |
|---|---|---|---:|---:|---|
| N01_empty_input.sy | 负向 | PASS | 1 | 0 |  |
| N02_missing_semicolon.sy | 负向 | PASS | 1 | 0 |  |
| N03_bad_character.sy | 负向 | PASS | 1 | 0 |  |
| N04_unterminated_comment.sy | 负向 | PASS | 1 | 0 |  |
| N05_unexpected_else.sy | 负向 | PASS | 1 | 0 |  |
| N06_missing_rbrace.sy | 负向 | PASS | 1 | 0 |  |
| P01_example.sy | 正向 | PASS | 0 | 4 |  |
| P02_declarations.sy | 正向 | PASS | 0 | 26 |  |
| P03_arithmetic_unary_binary.sy | 正向 | PASS | 0 | 100 |  |
| P04_logical.sy | 正向 | PASS | 0 | 78 |  |
| P05_if_else.sy | 正向 | PASS | 0 | 47 |  |
| P06_while_break_continue.sy | 正向 | PASS | 0 | 36 |  |
| P07_functions.sy | 正向 | PASS | 0 | 45 |  |
| P08_arrays.sy | 正向 | PASS | 0 | 123 |  |
| P09_init_lists.sy | 正向 | PASS | 0 | 88 |  |
| P10_floats.sy | 正向 | PASS | 0 | 45 |  |
| P11_octal_hex_zero.sy | 正向 | PASS | 0 | 42 |  |
| P12_comments.sy | 正向 | PASS | 0 | 23 |  |
| P13_long_names.sy | 正向 | PASS | 0 | 18 |  |
| P14_array_params.sy | 正向 | PASS | 0 | 75 |  |
| P15_empty_blocks_scopes.sy | 正向 | PASS | 0 | 15 |  |
