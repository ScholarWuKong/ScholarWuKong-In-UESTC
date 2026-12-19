# 实验一　词法分析（lexical-analysis）

本目录是《编译技术（编译原理）》实验一“词法分析”的完整交付。实现了一个自包含的 Flex 词法分析器 `auto_lex.l`，并按陈安龙老师《实验1 词法分析.pdf》第 4 页的提交清单额外实现了纯 C 手写扫描器 `man_lex.c`；两者采用同一套单词表、数值属性、注释/空白、符号折叠与诊断规则，互为交叉验证。全部测试均在 WSL Ubuntu 中用 `flex 2.6.4` + `gcc 11.4.0` 实际构建并运行。

> **iCoding 上传警告**：`auto_lex.l` 与 `man_lex.c` **各自都定义了 `int main()`**，不能放在同一次编译里。iCoding 词法分析页只需上传 `auto_lex.l` + 实验报告；若把 `man_lex.c` 一起上传，平台将 `lex.yy.c` 与它一起链接时会报 `multiple definition of 'main'`（即“编译时出错”）。`man_lex.c` 只在老师另有“手写识别程序”独立入口时单独提交。

## 1. 提交依据与结论速览

| 项目 | 结果 |
|---|---|
| iCoding 题面 | 要求 `auto_lex.l`（及实验报告）；本目录已提供 |
| 陈安龙《实验1 词法分析.pdf》第 4 页 | 还要求“手动识别程序 `man_lex.c`”；为防漏交，已额外实现并实测 |
| 另一份课件（邓伏虎） | 只列 `auto_lex.l` |
| 结论 | 题面只要求 `auto_lex.l`；课件还要求 `man_lex.c`，因此**两者都准备，但不要一起上传**（各含一个 `main`） |
| 构建 | `flex auto_lex.l && gcc -o auto_lex lex.yy.c` 通过；`gcc -Wall -Wextra -O2 -o man_lex man_lex.c` 通过；均零告警 |
| 全量测试 | 125 个条目（100 `.sy` + 24 `.in` + 1 空 `.gitkeep`）全部不崩溃；100/100 `.sy` 退出 0、stderr 为空、零非法字符诊断 |
| 两实现一致性 | 125/125 条目的 stdout 逐字节一致；前缀归一后的 stderr 与退出码也一致 |
| 定向用例 | 13 个（另 1 个 LF 孪生）带黄金输出，`auto_lex` / `man_lex` 全部逐字节通过 |
| 验证检查项 | 316 项全部通过（0 失败），含构建、示例、逐文件、定向用例与专项断言 |
| 报告 | `提交_submission/实验一_词法分析_实验报告.docx`，16 页，约 1.86 万字；公开版个人信息留空（个人提交版另存） |

**实测环境**：WSL2 Ubuntu 22.04（Linux 6.6.87.2-microsoft-standard-WSL2），flex 2.6.4，gcc 11.4.0，Python 3.10.12（验证脚本只用标准库）。报告用 bundled Python + python-docx 1.2.0 生成。

## 2. 目录结构

```text
实验一_词法分析_lexical-analysis/
├── README.md                              ← 本文件
├── 题目_problem.md                        ← 平台题面（已整理为 Markdown）
├── 参考程序_examples/                     ← 原始参考程序与 token.h（未改动）
├── 指导材料_materials/                    ← 原始指导 PDF/PPTX/笔记（未改动）
├── 测试数据_test-data/                    ← 原始 125 个条目（未改动）
├── 提交_submission/
│   ├── auto_lex.l                         ← Flex 自动识别程序（单文件自包含）
│   ├── man_lex.c                          ← 纯 C 手写识别程序（已有 main；勿与 auto_lex.l 一起上传）
│   └── 实验一_词法分析_实验报告.docx      ← 实验报告（16 页）
└── 验证_verification/
    ├── run_verification.sh                ← 一键复现：构建 + 全量验证 + 结果摘要
    ├── run_verification.py                ← 验证脚本主体（Python 标准库）
    ├── 实验一_词法分析_实验报告.md        ← 报告 Markdown 源稿（docx 由它生成）
    ├── 用例_cases/                        ← 13 个定向用例 + LF 孪生 + 黄金输出/stderr
    ├── 结果_results/
    │   ├── summary.md                     ← 验证结果摘要（人读）
    │   ├── results.json                   ← 机器可读结果（含 316 项 checks）
    │   ├── per_file_statistics.csv        ← 125 个条目逐文件统计/token 类别/sha256
    │   ├── example_output.txt             ← 题面示例输入、期望、实际输出
    │   ├── build_log.txt                  ← 最近一次构建与验证日志
    │   ├── 实验一_词法分析_实验报告_预览.pdf ← 报告 PDF 预览（便于免 Word 查看）
    │   └── 交付物_sha256.txt              ← 最终交付文件校验和
    └── 工具_tools/
        ├── analyze_testdata.py / analyze_context.py / analyze_signs.py ← 原始数据画像
        ├── extract_guidance.py / dump_template.py ← 指导材料与模板文字抽取
        ├── prepare_special_cases.py       ← 生成 CRLF、无末尾换行、空文件等特殊用例
        └── build_report.py                ← 由 Markdown 源稿生成 docx
```

> 说明：`验证_verification/构建_build/` 是运行验证脚本时自动生成的构建目录（`lex.yy.c`、`auto_lex`、`auto_lex_strict`、`man_lex` 等）。为保持交付精简，已清理该目录及临时分析文本；随时可用一条命令重建。
> 所有可见子文件夹均采用“中文_英文”命名（`提交_submission`、`验证_verification`、`用例_cases`、`结果_results`、`工具_tools`、`构建_build`）；未修改其他实验目录或课程总 README，未执行 git commit/push。

## 3. 构建与运行

在实验目录下（WSL）：

```bash
cd 提交_submission
flex auto_lex.l && gcc -o auto_lex lex.yy.c
./auto_lex < ../测试数据_test-data/00_main.sy
# 或 ./auto_lex ../测试数据_test-data/00_main.sy（可选单个文件参数）

gcc -Wall -Wextra -O2 -o man_lex man_lex.c
./man_lex < ../测试数据_test-data/00_main.sy
```

在 Windows 侧也可用 `wsl.exe bash -lc` 执行，例如：

```powershell
wsl.exe bash "/mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验一_词法分析_lexical-analysis/验证_verification/run_verification.sh"
```

一键复现（推荐；会重新构建、跑完 125 个数据条目 + 13 个定向用例 + 专项断言，并重写 `结果_results/` 与 `构建_build/`）：

```bash
cd 验证_verification
bash run_verification.sh          # 退出码 0 表示 316 项全部通过；任一失败返回 1
```

重新生成报告（需要 python-docx；用 DSH bundled Python 或任意带 python-docx 的 Python）：

```powershell
cd 验证_verification\工具_tools
& "C:\Users\lenovo\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" .\build_report.py
```

## 4. 设计与输出约定

### 4.1 单词编码与输出格式

与题面、`token.h` 完全一致：`num_INT=258`、`num_FLOAT=259`、`Y_ID=260`、`Y_INT=261 … Y_RETURN=269`、`Y_ADD=270 … Y_ASSIGN=284`、`Y_LPAR=285 … Y_SEMICOLON=292`、`Y_FLOAT=293`。每行输出严格为 `<编号, 属性>`：

- `Y_ID` 原样输出（`yylval.id_name`）；`num_INT` 用 `%d` 输出 `int_value`；`num_FLOAT` 用 `%f` 输出 `float_value`（默认 6 位小数，与参考程序 `0.l` / 公开参考实现一致）。
- 关键字（含 `Y_FLOAT=293` 对应 `float`）→ `KEYWORD`；运算符 270–284 → `OPERATOR`；符号 285–292 → `SYMBOL`。
- `Y_LBRACKET=287` 对应 `{`、`Y_RBRACKET=288` 对应 `}`、`Y_LSQUARE=289` 对应 `[`、`Y_RSQUARE=290` 对应 `]`（按 `token.h` 原名，不按英文词义）。
- `Y_FLOAT=293` 是关键字 `float`，**不是**小数点；单独出现的 `.` 按非法字符处理（数字内部的 `.` 由浮点规则整体识别）。

**数值约定**：`yylval.int_value` 为 `int`（32 位有符号）；`yylval.float_value` 为 `float`（32 位单精度），与 `token.h` 的 `_YYLVAL` 一致。浮点用 `strtof` 解析，`%f` 输出，因此 `03.141592653589793 → <259, 3.141593>` 是单精度存储的正常结果。`%d`/`%f` 的约定与参考程序 `0.l`、`2(简洁版本).l` 及 2023 参考一致。

### 4.2 支持的词法

- **整数**：十进制 `[1-9][0-9]*`、八进制 `0[0-7]*`（`075 → 61`、`077 → 63`、`0 → 0`）、十六进制 `0[xX][0-9a-fA-F]+`（`0xf → 15`、`0X3c → 60`、`0xfff → 4095`、`0x70000000 → 1879048192`）。
- **浮点**：十进制 `5.5` / `.5` / `2.` / `03.141592653589793`，科学计数 `1e9` / `1e-6` / `.33E+5`，十六进制浮点 `0x1.921fb6p+1 → 3.141593`、`0x.AP-3 → 0.078125`、`0x1.8p-1 → 0.750000`（C99，`p/P` 指数必需）。
- **标识符**：`[A-Za-z_][A-Za-z0-9_]*`；最长实测 2100 字符（`79_var_name.sy`），原样输出。
- **关键字**：`float int void const if else while break continue return`。
- **全部运算符**：`+ - * / % < <= > >= == != ! && || =`。
- **全部符号**：`( ) { } [ ] , ;`。
- **注释（C 语义、不嵌套）**：`//` 到行尾/EOF（含文件末尾无换行）；`/* ... */` 到第一次出现的 `*/` 结束；`45_comment1.sy` 的 `/*/* ... */` 是直接用例，注释后的 `return a;` 正常输出。
- **空白/行尾**：空格、TAB、CR、LF、FF、VT；天然支持 LF、CRLF、CR。`81_skip_spaces.sy`（唯一 CRLF 源码）与转成 LF 后输出完全一致。
- **错误恢复**：非法字符、`08` 这类含 8/9 的非法八进制、无数字的 `0x`、整数溢出、浮点溢出、未闭合块注释 → 向 stderr 输出 `auto_lex: lexical error at line L, column C: ...`；除未闭合注释外继续扫描；有错误退出码 1，否则 0；stdout 始终只含合法 `<编号, 属性>` 行。整数溢出按 `INT_MAX`/`INT_MIN` 饱和并报错。

### 4.3 一元 `+`/`-` 的上下文相关折叠（重点约定）

沿用参考程序“负数作为一个数值属性”的课程约定，但**不再无脑贪心吞符号**。维护 `g_expect_operand`：文件开头为 1；输出 ID、数值、`)`、`]`、`}` 后为 0；输出关键字、运算符、`(`、`[`、`{`、`,`、`;` 后为 1。数值规则匹配后，若首字符为 `+`/`-` 且 `g_expect_operand == 0`，则用 `yyless(1)` 只消费符号并返回 `Y_ADD`/`Y_SUB`。

| 输入片段 | 输出（编号/属性） | 说明 |
|---|---|---|
| `return -5;` | `Y_RETURN`，`<258, -5>`，`;` | 关键字后：折叠 |
| `int a = -5;` | …… `<258, -5>` …… | `=` 后：折叠 |
| `a = a - -5;` | `a`，`Y_SUB`，`<258, -5>` | 二元 `-` 保留，第二个 `-5` 折叠 |
| `a = - - -1;` | `Y_SUB`，`Y_SUB`，`<258, -1>` | 连续一元符号 |
| `a = 5*-2;` / `f(-2)` / `{-1, +2}` | `<258, -2>` / `<258, -1>`、`<258, 2>` | 运算符/括号/逗号后折叠 |
| `-.33E+5` | `<259, -33000.000000>` | 负浮点 |
| `a-b` / `i-1` / `e-1` / `a-1` | `Y_SUB` + 正数 | 二元上下文：**不**合并 |
| `arr[j+1]` / `a+1` | `Y_ADD` + 正数 | 二元上下文：**不**合并 |
| `a = (b)-1;` | `)` 后 `Y_SUB`，`<258, 1>` | `)` 后为二元上下文 |
| `a = - 3;` | `Y_SUB`，`<258, 3>` | 符号与数字间有空格，不合并 |

`+` 与 `-` 适用同一规则（与参考程序 `{SIGN}?` 的意图一致）；`+5` 在期待操作数位置输出 `<258, 5>`。完整用例见 `验证_verification/用例_cases/06_sign_context.sy` 与 `.expected`。

### 4.4 实现要点

- **`auto_lex.l`**：单文件自包含 `enum yytokentype`、`_YYLVAL yylval`、`yylex()` 与 `main()`；`%option noyywrap nounput noinput 8bit warn never-interactive`；`%x COMMENT` 开始条件处理块注释；`YY_USER_ACTION` 维护行列；`REJECT_BINARY_SIGN()` 宏负责二元符号拒绝；`print_token()` 统一输出；`finish_integer` / `finish_float` / `finish_invalid_octal` 负责转换和诊断。
- **`man_lex.c`**：不依赖 Flex；把整个输入读入动态缓冲区后按下标扫描；`scan_number()` 用显式最长匹配识别十六进制浮点、十进制浮点、各进制整数与非法形态；`temporarily_terminate()` 临时截断后 `strtoll`/`strtof`，再恢复缓冲区；`emit_token()` 与 `auto_lex` 输出完全同格式。
- **错误诊断**：两个实现的消息文本仅前缀不同（`auto_lex:` / `man_lex:`），line/column 从 1 开始计数，列号按字符（字节）计。

## 5. 验证结果（真实运行）

最近一次运行：`bash 验证_verification/run_verification.sh`，**316 项检查全部通过，0 失败**，含构建用时约 4.2 秒。详见 `验证_verification/结果_results/summary.md`、`results.json`（含每项 check）与 `build_log.txt`。

### 5.1 全量数据（125 个条目）

| 类别 | 文件数 | token 数 | 结果 |
|---|---:|---:|---|
| `.sy` 源码 | 100 | 81 257 | 全部退出 0、stderr 为空、**零非法字符诊断** |
| `.in` 运行期输入 | 24 | 4 563 | 全部不崩溃；22 个退出 0 无诊断；2 个按设计报非法字符诊断 |
| `.gitkeep` | 1 | 0 | 空文件退出 0、无输出 |

`.sy` token 类别：`num_INT` 20 146、`num_FLOAT` 16、`Y_ID` 12 422、`KEYWORD` 2 276、`OPERATOR` 17 221、`SYMBOL` 29 176；覆盖 **36/36** 个编号（258–293）；单文件最多 token 为 `86_long_code2.sy`（48 031 个）；最长标识符 2100 字符（`79_var_name.sy`）。

**关于 `.in` 的验证口径（重要）**：`.in` 是运行期输入，不是 SysY 源码，不作为源码验收。严格按源码词法扫描时只有两个文件出现预期诊断，属设计行为、非缺陷：

| 文件 | 非法字符 | 条数 | 说明 |
|---|---|---:|---|
| `64_calculator.in` | `^`（1 处，line 1 col 29） | 1 | 计算器输入用幂运算 `^`，SysY 运算符表无此符号 |
| `68_brainfk.in` | `.`（218 处） | 218 | Brainfuck 的输出指令；`Y_FLOAT` 是关键字 `float`，不能把 `.` 当作 token |

因此统计口径为：100/100 `.sy` 源码零非法字符警告；24/24 `.in` 不崩溃且 stdout 行格式合法（22 个零诊断，2 个如实给出上述预期诊断）。

**两实现交叉验证**：125/125 条目 stdout 逐字节一致；把前缀 `auto_lex:`/`man_lex:` 归一后 stderr 逐字节一致、退出码一致。

### 5.2 定向用例（13 个 + LF 孪生）

`01_keywords_operators`、`02_comments`、`03_line_comment_eof`、`04_block_comment_eof`、`05_numbers`、`06_sign_context`、`07_crlf`、`08_illegal_recovery`、`09_unterminated_comment`、`10_identifiers`、`12_operator_munch`、`13_empty`、`14_int_overflow` —— 全部带黄金 stdout（错误用例另带黄金 stderr 与期望退出码 1），两个实现逐字节通过。覆盖：全部关键字/运算符/符号、C 注释（不嵌套、EOF 前无换行）、8/10/16 进制整数、十进制/科学计数/十六进制浮点、符号折叠全部边界、CRLF、空输入、非法字符恢复（`@ $ 08 0x`）、未闭合块注释、整数溢出饱和、关键字前缀、无空格运算符最长匹配。

### 5.3 关键数值断言（均来自真实输出）

- `47_hex_oct_add.sy`：`0xf → 15`、`0xc → 12`、`075 → 61`；`46_hex_defn.sy`：`0xf → <258, 15>`。
- `95_float.sy`：`5.5 → 5.500000`、`03.141592653589793 → 3.141593`、`1e-6 → 0.000001`、`0x1.921fb6p+1 → 3.141593`、`0x.AP-3 → 0.078125`、`-.33E+5 → -33000.000000`、`1e9 → 1000000000.000000`、`2.9 → 2.900000`、`3.2 → 3.200000`、`- -1e1 → -10.000000`；`float` → `<293, KEYWORD>`。
- 注释：`45_comment1.sy` 中 `/*/* ... */` 不嵌套，`return a;` 正常输出，注释内的 `b` 不产生 token。
- `81_skip_spaces.sy`：唯一 CRLF 源码，输出与 LF 版一致、无诊断；`80_chaos_token.sy`：397 个 token、无诊断；`79_var_name.sy`：2100 字符标识符原样输出。
- `55_sort_test1.sy`：`n-1`、`arr[j+1]` 保留独立运算符；`37_op_priority3.sy`：`a - -5` 输出 `Y_SUB` + `<258, -5>`。

## 6. 已知限制

1. **C99 后缀未支持**：`1.0f`、`10u`、`0x1fUL` 等会在 `f`/`u` 处拆成标识符（SysY 规范提到忽略后缀；本实验数据未出现；当前未实现，已在报告改进建议中列出）。
2. **UTF-8 BOM / 非 ASCII 标识符未支持**：按 ASCII/字节扫描；BOM 会被报 3 个非法字符，非 ASCII 字符按字节逐个报错。数据全部为 ASCII，不受影响。
3. **`.` 不是 token**：按题面 `Y_FLOAT=293` 为 `float` 关键字，`auto_lex.l` 不把 `.` 当符号；因此对 `.in` 做源码扫描时 `68_brainfk.in` 的 218 个 `.` 报非法字符（见 §5.1）。
4. **无嵌套注释**：遵循 C / SysY 语义，`/*/*` 在第一个 `*/` 结束（`45_comment1.sy` 因此通过）。
5. **数值范围**：整数超过 32 位 `int` 时饱和（`INT_MAX`/`INT_MIN`）并报错；浮点按 32 位 `float` 存储，精度有限（`%f` 6 位小数）。`-2147483648` 作为一元负数可正确识别；`2147483648` 报越界。
6. **错误恢复**：`0x` 前缀无数字整体跳过并报错；`-0x` 在二元上下文与一元上下文的诊断文本/消费方式有细微差别（不影响合法源码与数据）。未闭合块注释在 EOF 处停止扫描并报错。
7. **输入规模**：一次读入整文件（`man_lex.c`）或由 Flex 动态缓冲（`auto_lex.l`）；数据最大 88 KB，实测无压力；极大文件（GB 级）不在本实验范围。
8. **报告封面**：公开版不留姓名、学号等个人信息；带真实信息的个人提交版另存于本机被 `.gitignore` 忽略的 `iCoding提交_*_private/` 目录，未编造。

## 7. 交付清单

| 文件 | 说明 |
|---|---|
| `提交_submission/auto_lex.l` | Flex 词法分析器（自包含，题面命令可构建）；sha256 `d410a9ce…f0636` |
| `提交_submission/man_lex.c` | 纯 C 手写识别程序（课件要求，额外准备）；sha256 `3dbadc91…9a21` |
| `提交_submission/实验一_词法分析_实验报告.docx` | 16 页中文报告；封面 + 8 节 + 参考文献 + 附录；公开版个人信息留空 |
| `README.md` | 本说明 |
| `验证_verification/run_verification.sh` / `.py` | 可重复运行的验证脚本（316 项检查） |
| `验证_verification/实验一_词法分析_实验报告.md` | 报告 Markdown 源稿 |
| `验证_verification/用例_cases/` | 13 个定向用例 + LF 孪生 + 黄金输出/stderr |
| `验证_verification/结果_results/` | 摘要、JSON、逐文件 CSV、示例输出、构建日志、报告预览、校验和 |
| `验证_verification/工具_tools/` | 数据画像、特殊用例生成、报告生成脚本 |
| `参考程序_examples/`、`指导材料_materials/`、`测试数据_test-data/` | 原始材料，未改动 |

**口径备注**：`man_lex.c` 来源于课件要求而 iCoding 题面只列 `auto_lex.l`（两者均已准备）；`.in` 的 2 个预期非法字符诊断按“运行期输入不作源码验收”口径统计。除此之外无阻塞问题。
