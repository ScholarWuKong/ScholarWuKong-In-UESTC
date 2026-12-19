# 实验三　LR 语法分析（Bison / Flex）

本目录是编译原理课程“实验三 LR 语法分析”的最终提交与验证材料。最终实现以 `参考实现_reference/`
为蓝本整理，修复了其中的真实缺陷，并在 WSL Ubuntu 22.04 + **bison 3.8.2 + flex 2.6.4 + gcc 11.4.0**
下实际构建和测试。

## 文件地图

| 路径 | 说明 |
|---|---|
| `题目_problem.md` | 平台题面（按 iCoding 文字整理为 Markdown，内容未改） |
| `指导材料_materials/`、`原始模板_original-template/`、`参考实现_reference/` | 原始材料，**未修改** |
| `提交_submission/` | 最终提交：`lrparser.y`、`lrlex.l`、`ast.c`、`ast.h`、`main.c`、`node_type.h`、`Makefile`、`实验三_LR语法分析_实验报告.docx` |
| `验证_verification/脚本_scripts/` | `reproduce_all.sh`（一键复现）、`run_batch.py`、`compare_runs.py`、`run_directed.py`、`build_report_docx.py` |
| `验证_verification/测试用例_test_cases/` | 15 个正向 `.sy`（`P01`–`P15`）+ 6 个负向 `.sy`（`N01`–`N06`）+ `期望_expected/` |
| `验证_verification/报告源稿_report_source/` | 报告 Markdown 源稿 `实验三_LR语法分析_实验报告.md` |
| `验证_verification/结果_results/` | 精简验证成果：`验证摘要_summary.md`、基线/最终/ASan 摘要、对比报告、定向输出、关键输出、汇总 JSON |
| `README.md` | 本文件 |

课程内 `验证_verification/结果_results/` 只保留摘要、对比、关键输出与定向输出（约 60 个文件）；100 个用例的逐文件 stdout/stderr 与完整 records 属于可再生产物，`reproduce_all.sh` 默认写到课程外
`D:\ScholarWuKong\.compilers-work\lab3-lr-work\reproduce\`，不堆在实验目录中。

## 构建与运行

依赖：WSL Ubuntu（已装 `bison`、`flex`、`gcc`、`make`、`python3`）。**建议把源码复制到课程外临时目录再构建**，避免生成物混入提交目录。

```bash
# 1) 单独构建（以下在 WSL 中执行；<TMP> 可取 /mnt/d/ScholarWuKong/.compilers-work/lab3-lr-work/manual）
cp -r "/mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验三_LR语法分析_lr-syntax-analysis/提交_submission" <TMP>
cd <TMP>
make            # bison -d -o lrparser.tab.c lrparser.y; flex -o lex.yy.c lrlex.l; gcc -O2 -g -std=gnu11 -Wall -Wextra ...
make check      # 题面示例 4 行逐字节比对：check OK
printf 'int main(){\n    return 3;\n}\n' | ./lrparser
./lrparser some_file.sy      # 可选：直接指定源文件；默认从 stdin 读
```

`make` 输出无编译告警；`make check` 输出 `check OK: example AST matches expected output`。
退出码：`0` 成功并输出 AST；`1` 词法/语法错误（stderr 带 Bison verbose 信息与行号）；`2` 用法/文件打开错误。

**一键复现全部验证**：

```bash
cd "/mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验三_LR语法分析_lr-syntax-analysis"
bash 验证_verification/脚本_scripts/reproduce_all.sh
# 默认工作目录（课程外）：/mnt/d/ScholarWuKong/.compilers-work/lab3-lr-work/reproduce
# 其中 results_full/ 保存基线与最终的逐文件 stdout/stderr、records.jsonl、summary.md/json
```

单独重跑某一项（示例）：

```bash
cd 验证_verification
python3 脚本_scripts/run_batch.py --parser /path/to/lrparser \
  --data-dir "../../实验一_词法分析_lexical-analysis/测试数据_test-data" \
  --out-dir /tmp/lr-results --label "最终实现_final" --timeout 10
python3 脚本_scripts/compare_runs.py --results /tmp/lr-results \
  --a "参考实现基线_reference-baseline" --b "最终实现_final"
python3 脚本_scripts/run_directed.py --parser /path/to/lrparser --out-dir 结果_results/定向输出_directed
```

重新生成报告（bundled Python，python-docx）：

```powershell
& 'C:\Users\lenovo\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' `
  '验证_verification\脚本_scripts\build_report_docx.py'
```

## 设计说明

### 词法（`lrlex.l`）

- 标识符按实际长度 `malloc(strlen(yytext)+1)` 复制（参考实现 `malloc(sizeof(yytext))` 只分配 8 字节，长名字堆溢出）。
- 整数：十进制、八进制 `0[0-7]+`、十六进制 `0[xX][0-9A-Fa-f]+`；数字规则**不带符号**（参考实现 `[+-]?0` 会把 `a-0` 中的 `-0` 吞成一个整数）。
- 浮点：`.5`、`2.`、`03.25`、`1e-6`、`0x1.9p+1`、`0x.AP-3` 等；`strtod` 求值写入 `yylval.fValue`。
- 注释：`//` 行注释与 `/* ... */` 块注释（含跨行）；未闭合块注释在 EOF 报错并计入 `lexical_errors`。
- `%option noyywrap noinput nounput yylineno`；非法字符报 `lexical error` 并返回 `Y_ERROR`；`yyerror` 带行号。
- 关键字 `int/float/void/const/if/else/while/break/continue/return`。

### 语法（`lrparser.y`）

- 以 PPT 的 SysY 文法为准：`CompUnit/Decl/ConstDecl/VarDecl/FuncDef/Block/Stmt/Exp` 及 `MulExp→AddExp→RelExp→EqExp→LAndExp→LOrExp` 分层。
- 关系表达式采用 `AddExp op RelExp`，支持链式比较（参考实现 `Exp op Exp` 不支持 `a<b<c`）。
- 条件为 `LOrExp`；`Exp` 只到 `AddExp`，因此关系/逻辑表达式只出现在 `if`/`while` 条件位置（与 PPT 文法一致）。
- `LVal: ID | ID ArraySubscripts`；数组下标后缀链表由 `bindArraySubscripts` 折成左结合 `ARRAY_SUBSCRIPT_EXPR` 树（与 clang 结构一致，3 维及以上不再错序）。
- 数组形参 `Type ID ParamDims`：每个维度对应 `PARM_DECL.left` 链上一个 `ARRAY_SUBSCRIPT_EXPR`（`right=NULL` 表示空维度 `[]`）。
- 初始化列表：`InitVal` 花括号列表为 `INIT_LIST_EXPR`；`VarDef` 带数组维度时由 `groupInitList` 按最内维（`evalConstInt` 求值）把扁平元素分行，显式子列表原样保留，末尾不足一行也成行，不再丢元素。
- 冲突：全文法仅 1 处移进/归约冲突（悬空 else），`%expect 1` 显式声明；Bison 默认移进 = `else` 就近配对，符合 C/SysY。无归约/归约冲突；删除参考实现无用的 `%left Y_ID`、`%left Y_LPAR`。
- 错误处理：`main` 按 `yyparse()` 返回值与 `lexical_errors` 决定退出码；失败时不输出部分 AST。

### 抽象语法树（`ast.c` / `ast.h`）

- 结点字段与题面一致：`ivalue/fvalue/svalue/nodeType/left/right/if_cond/next`。
- `showAst(node, 0, false)` 与题面参考实现一致（逐字符输出层号+类型）；补充 `FLOATING_LITERAL` 分支 `FLOATING_LITERAL %f`（题面参考实现未列该分支，会打印 `NOT Implemented`；旧模板按 `%f` 风格）。
- `newNextNode` 对 NULL 做空链表处理（修 `42_empty_stmt` 的 SIGSEGV）；`newAstNode` 用 `calloc` 并检查失败。
- 参考实现约定保留：局部 `const` 声明不包 `DECL_STMT`（以头一个 `VAR_DECL.ivalue==1` 标记），直接输出 `VAR_DECL`；全局声明不包 `DECL_STMT`；`VAR_DECL` 不输出数组维度；`if_cond` 为条件，`left`=then、`right`=else；`while.left`=条件、`right`=循环体。

## 验证结果（真实统计）

数据：实验一 `测试数据_test-data/` 共 **125 个文件 = 100 个 `.sy` 源程序 + 24 个 `.in` 运行输入 + 1 个 `.gitkeep`**。批量脚本只读引用并运行全部 **100 个 `.sy`**（10 s/例超时）。详见 `验证_verification/结果_results/验证摘要_summary.md`。

| 指标 | 参考实现基线 | 最终实现 |
|---|---:|---:|
| OK（语法成功且输出 AST） | 61 / 100 | **100 / 100** |
| SYNTAX_ERROR | 9 | 0 |
| CRASH | 30（29×SIGABRT 堆溢出 + 1×SIGSEGV） | 0 |
| TIMEOUT | 0 | 0 |
| `NOT Implemented` 兜底行 | 0 | 0 |

- 修复 **39 例**、回归 **0 例**；两者都 OK 的 61 例中 **49 例输出逐字节一致**、**12 例为有意结构修正**（高维下标 4 例 + 数组形参维度 8 例；`54_hidden_var` 同时补回丢失的初始化元素）。逐行 diff 见 `结果_results/对比_reference-vs-final.md`。
- 题面示例 `int main(){ return 3; }` 输出与要求逐字节一致（`make check` 通过）。
- ASan + UBSan 构建批跑 100 例：**100/100 OK**，无 sanitizer 报告，输出与 `-O2` 构建逐字节一致。
- 定向用例 **21/21 通过**：15 个正向（if/else、悬空 else、while/break/continue、数组与 3 维下标、函数与嵌套调用、声明/const/float、初始化列表、一元/二元/逻辑表达式、浮点/八进制/十六进制、注释、长标识符、数组形参、空块/空语句）逐字节比对期望；6 个负向（空输入、缺分号、非法字符、未闭合块注释、意外 else、缺右花括号）断言退出码 1、stdout 空、stderr 含指定错误与行号。
- 局限（如实记录，详见报告第八章）：只做语法分析；严格 SysY 文法边界（不支持 for/do/switch/goto/`++`/`--`/复合赋值/三目/指针/结构体/函数原型/字符串/尾随逗号；关系与逻辑表达式只在条件位置）；局部 const 不包 `DECL_STMT`；`VAR_DECL` 不输出数组维度；初始化列表只按最内维分组且最内维须可静态求值；`FLOATING_LITERAL` 用 `%f`；首错即停、无错误恢复；不释放 AST 内存。

## 已知限制与需确认事项

1. **`node_type.h` 是否随提交上传**：题面写“此头文件可直接使用，无需上传”，但本地构建必需；本提交已附带（取自实验二 `原始模板_original-template/node_type.h`，其枚举与实验三模板 `ast.h` 中的 `enum _node_type` 完全一致，仅注释语言不同）。若上传页面不接受 `.h` 或按题面不要求，可移除后由评测环境提供；上传前可按平台规则决定是否保留。
2. **`FLOATING_LITERAL` 输出格式**：题面参考 `showAst` 未列出该分支。本实现补充为 `FLOATING_LITERAL %f`（旧模板风格），其余输出保持题面原样；若课程期望别的格式（如 `%g`），只需改 `ast.c` 一处。
3. **局部 `const` 不包 `DECL_STMT`**：参考实现即如此，为保持 49 例逐字节兼容而保留；若课程要求 clang 风格 `DeclStmt > VarDecl`，需与 TA 确认后统一调整（会影响含局部 const 的用例输出）。
4. **12 例输出与参考实现不同**：均为修正（高维下标顺序、数组形参维度、初始化列表丢元素）；若存在按参考实现输出做逐字节比对的隐藏用例，需确认这些修正是被接受的。
5. 参考实现原始 `Irparser.y` / `lrlex.l` 未改动，保留在 `参考实现_reference/` 作为基线；最终源码统一小写命名在 `提交_submission/`。

## 提交清单

- [x] `提交_submission/lrparser.y`（Bison 语法 + 语义动作）
- [x] `提交_submission/lrlex.l`（Flex 词法）
- [x] `提交_submission/ast.c`、`提交_submission/ast.h`
- [x] `提交_submission/main.c`
- [x] `提交_submission/node_type.h`（课程模板头；若平台不接受 `.h` 可按题面省略，由评测环境提供）
- [x] `提交_submission/Makefile`（`all` / `check` / `clean`）
- [x] `提交_submission/实验三_LR语法分析_实验报告.docx`（封面个人信息留空（公开版）；14 页；正文含目的/原理/内容/器材/步骤/结果与分析/总结/限制/改进建议/附录）
- [x] `README.md`（本文件）
- [x] `验证_verification/`：脚本、21 个定向用例与期望、报告 MD 源稿、精简摘要与关键输出
- [x] 未修改其他目录或总 README；未 `git commit/push`
