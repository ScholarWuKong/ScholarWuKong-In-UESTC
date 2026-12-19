# 实验三 LR 语法分析 · 验证摘要（真实运行结果）

> 运行环境：WSL2 Ubuntu 22.04；GNU Bison 3.8.2、Flex 2.6.4、gcc 11.4.0、python3 3.10。
> 复现入口：`bash 验证_verification/脚本_scripts/reproduce_all.sh`（原始 per-file 输出集中写到课程外的
> `D:\ScholarWuKong\.compilers-work\lab3-lr-work\reproduce\`；本目录只保留精简摘要、关键输出与定向输出）。
> 最近运行：2026-12-19（见各摘要文件内的时间戳）。

## 1. 结论一览

| 检查项 | 结果 |
|---|---|
| 题面示例 `int main(){ return 3; }` | **逐字节一致**：`0FUNCTION_DECL 'main'` / `1COMPOUND_STMT` / `2RETURN_STMT` / `3INTEGER_LITERAL 3`（`make check`：`check OK`） |
| 最终实现构建（bison 3.8.2 + flex 2.6.4 + gcc 11.4.0） | 成功，**0 编译告警**；`bison -v` 仅 1 处移进/归约冲突（悬空 else，`%expect 1`），0 归约/归约冲突 |
| 实验一 100 个 `.sy` 批量（10 s/例） | **100/100 OK**，0 语法错误，0 崩溃，0 超时，0 `NOT Implemented`；总耗时约 2.3 s |
| 参考实现基线（同数据、同脚本） | 61 OK / 30 CRASH / 9 SYNTAX_ERROR（29×SIGABRT 堆溢出 + 1×SIGSEGV；9 语法错误） |
| 基线失败→最终成功 / 回归 | **+39 例修复 / 0 例回归**；两者都 OK 的 61 例中 49 例逐字节相同、12 例为有意结构修正 |
| ASan+UBSan 构建批跑（100 例） | **100/100 OK**，无 sanitizer 报告；输出与 `-O2` 构建 100/100 逐字节一致 |
| 定向用例（15 正向 + 6 负向） | **21/21 通过**（正向精确比对期望输出；负向断言退出码 1、stdout 为空、stderr 含指定错误） |
| 数据口径 | 实验一目录 125 个文件 = 100 个 `.sy` 源程序 + 24 个 `.in` 运行输入 + 1 个 `.gitkeep`；批量脚本实际运行全部 100 个 `.sy`，只读引用，未修改任何数据 |

## 2. 批量测试状态迁移

| 状态 | 参考实现基线 | 最终实现 | 说明 |
|---|---:|---:|---|
| OK | 61 | **100** | 退出码 0、stderr 无诊断、stdout 非空 |
| SYNTAX_ERROR | 9 | 0 | 41/45/47/51/68/75/80/81/95 |
| CRASH | 30 | 0 | 29×SIGABRT（`buffer overflow detected`）+ 1×SIGSEGV（42_empty_stmt） |
| TIMEOUT | 0 | 0 | 超时阈值 10 s/例 |
| 含 `NOT Implemented` 兜底行 | 0 | 0 | 最终无该行 |

> “OK” 仅表示**语法分析成功并输出 AST**，不代表语义正确（本实验不做类型/作用域检查）。

**39 例修复的构成（与基线失败清单一一对应）**：

- 标识符 `malloc(sizeof(yytext))` 堆溢出 → 29 例 SIGABRT；
- 空语句 `;` 的 NULL 在 `newNextNode` 解引用 → 1 例 SIGSEGV（`42_empty_stmt`）；
- 八进制字面量/数字吞符号 → 3 例（`41_unary_op2`、`47_hex_oct_add`、`51_short_circuit3`，均含 `075`/`070`/`077`）；
- 块注释 `/* ... */` → 5 例（`45_comment1`、`68_brainfk`、`75_max_flow`、`80_chaos_token`、`81_skip_spaces`）；
- 浮点字面量（`yylval.fValue` 未赋值、指数/十六进制浮点） → 1 例（`95_float`）。

**12 例“两者都 OK 但输出变化”均为有意修正**：

- 高维下标次序修正 4 例：`05_arr_defn4`、`54_hidden_var`、`65_color`、`94_nested_loops`；
- 数组形参维度补全 8 例：`64_calculator`、`66_exgcd`、`84_long_array2`、`88_many_params2`、`96_matrix_add`、`97_matrix_sub`、`98_matrix_mul`、`99_matrix_tran`；
- 其中 `54_hidden_var` 同时补回 `int c[2][8]={{0,9},8,3}` 被参考实现丢弃的 `8,3` 两个元素。

逐行 diff 预览见 `对比_reference-vs-final.md`；完整机器可读对比见 `汇总数据_json/对比_reference-vs-final.json`。

## 3. 定向用例（21/21）

- 正向 15 个（`P01`–`P15`）：题面示例、声明/const/float、算术与一元/二元运算、逻辑与比较、if/else/悬空 else、while/break/continue、函数与嵌套调用、1D/2D/3D 数组与下标、初始化列表分组、浮点写法、八进制/十六进制/`a-0`、行/块注释、长标识符、数组形参、空块与空语句。全部退出码 0、stderr 为空，stdout 与 `测试用例_test_cases/期望_expected/*.out` 逐字节相同。
- 负向 6 个（`N01`–`N06`）：空输入、缺分号、非法字符 `@`、未闭合块注释、意外 `else`、缺右花括号。全部退出码 1、stdout 为空，stderr 含预期原因与行号（例：`error: syntax error, unexpected Y_RETURN, expecting Y_SEMICOLON at line 3`）。
- 真实正向输出保存在 `关键输出_key-outputs/`（节选）与 `定向输出_directed/标准输出_stdout/`；负向 stderr 在 `定向输出_directed/错误输出_stderr/`；逐项结果见 `定向输出_directed/summary.md` 与 `results.json`。

## 4. ASan / UBSan

用 `-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer` 重新构建（`ASAN_OPTIONS=detect_leaks=0`；AST 在进程退出时统一由 OS 回收，不逐个 `free`），对 100 个 `.sy` 重跑：100/100 OK、无 sanitizer 报告；与 `-O2` 构建输出 100/100 逐字节一致。摘要见 `内存检查_final-asan.md`。

## 5. 已知限制（摘要，详见报告与 README）

- 仅语法分析，不做语义检查；AST 无类型/作用域/源码位置。
- 严格按 PPT SysY 文法：不支持 for/do-while/switch/goto、`++/--`、复合赋值、三目、指针/结构体、函数原型、字符串/字符字面量、初始化尾随逗号；关系/逻辑表达式仅允许出现在 `if`/`while` 条件（`Exp` 只到 `AddExp`）。
- 局部 `const` 声明沿用参考实现约定：不包 `DECL_STMT`（直接 `VAR_DECL`）。
- `VAR_DECL` 不输出数组维度；数组形参维度已作为 `PARM_DECL.left` 的 `ARRAY_SUBSCRIPT_EXPR` 链表保留。
- 初始化列表只按最内维分组一次（最内维须可静态求值），不递归补全多维，不检查元素个数；`int a[2][N]` 不分组。
- `FLOATING_LITERAL` 用 `%f` 输出（题面参考 `showAst` 未列出该分支，本实现按旧模板风格补充）；`float` 存储精度有限。
- 遇首个语法/词法错误即停止（无错误恢复、不输出部分 AST）；空输入为错误（退出码 1）。
- 不释放 AST/标识符内存（一次性 CLI 可接受）。

## 6. 文件导航

| 路径 | 内容 |
|---|---|
| `脚本_scripts/reproduce_all.sh` | 一键复现：构建基线+最终+ASan，跑 100 例×3、对比、21 定向用例 |
| `脚本_scripts/run_batch.py` | 批量运行器（超时/信号/退出码/`NOT Implemented`/stderr 分类，输出 summary.md/json/records.jsonl） |
| `脚本_scripts/compare_runs.py` | 两次批量结果对比（状态迁移、逐字节一致/差异、修复/回归清单、diff 预览） |
| `脚本_scripts/run_directed.py` | 定向用例运行器（正向精确比对、负向 stderr 断言） |
| `脚本_scripts/build_report_docx.py` | 由报告 Markdown 源稿生成 docx（封面/目录/页眉页脚/表格/代码块） |
| `测试用例_test_cases/` | 21 个 `.sy` 用例 + `期望_expected/` 15 份期望输出 |
| `报告源稿_report_source/` | `实验三_LR语法分析_实验报告.md`（报告源稿） |
| `结果_results/基线摘要_reference-baseline.md` | 参考实现 61/30/9 摘要 |
| `结果_results/最终摘要_final.md` | 最终实现 100/100 摘要 |
| `结果_results/对比_reference-vs-final.md` | 逐文件对比、12 例 diff 预览 |
| `结果_results/内存检查_final-asan.md` | ASan+UBSan 100/100 摘要 |
| `结果_results/定向输出_directed/` | 定向用例真实 stdout/stderr、`summary.md`、`results.json` |
| `结果_results/关键输出_key-outputs/` | 题面示例及 10 个代表性批量用例的真实完整输出 |
| `结果_results/汇总数据_json/` | 3 份 `summary.json`、对比 JSON、ASan 对比 JSON |
| `结果_results/验证摘要_summary.md` | 本文件 |
