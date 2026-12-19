# 实验一 词法分析 验证结果摘要

- 生成时间：2026-12-19T20:56:07+08:00
- 总体结论：**全部通过**（检查项 316 项，通过 316，失败 0）
- 复现命令：`wsl.exe bash /mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验一_词法分析_lexical-analysis/验证_verification/run_verification.sh`

## 1. 环境与构建

| 项目 | 结果 |
|---|---|
| flex 版本 | flex 2.6.4 |
| gcc 版本 | gcc (Ubuntu 11.4.0-1ubuntu1~22.04.5) 11.4.0 |
| `flex auto_lex.l && gcc -o auto_lex lex.yy.c` | PASS |
| `gcc -Wall -Wextra -O2 -o auto_lex_strict lex.yy.c` | PASS，无告警 |
| `gcc -Wall -Wextra -O2 -o man_lex man_lex.c` | PASS，无告警 |
| auto_lex.l sha256 | `d410a9cebcbf6c5a1200d90e897c1a2e0517c345dd0f702a7e9d58acc9ef0636` |
| man_lex.c sha256 | `3dbadc91eafa12f9dd065238cd2307f768cde1c7e68e2215e17433c2c9099a21` |

## 2. 题面示例（00_main.sy）

两个实现均退出 0、stderr 为空、stdout 与题面 9 行输出逐字节一致；
文件参数模式（`./auto_lex 00_main.sy`）也与 stdin 模式一致。

## 3. 全部 125 个测试数据条目

| 类别 | 文件数 | token 数 | 退出码/诊断 |
|---|---:|---:|---|
| `.sy` 源码 | 100 | 81257 | 全部退出 0、stderr 为空、零非法字符诊断 |
| `.in` 运行期输入 | 24 | 4563 | 全部不崩溃；22 个退出 0 无诊断；2 个按设计给出非法字符诊断 |
| `.gitkeep` 空文件 | 1 | 0 | 退出 0、无输出 |

`.in` 为程序运行期输入而非 SysY 源码；严格按源码词法规则扫描时，只有以下两个文件
出现预期诊断（不属于词法器缺陷）：

| 文件 | 非法字符 | 诊断条数 | 说明 |
|---|---|---:|---|
| 64_calculator.in | `^`（1 处） | 1 | 运行期计算器输入使用幂运算 `^`，SysY 无此运算符 |
| 68_brainfk.in | `.`（218 处） | 218 | Brainfuck 程序的输出指令；`Y_FLOAT` 按题面是关键字 `float`，不能把 `.` 当 token |

**自动实现与手写实现一致性**：125 个条目的 stdout 全部逐字节一致；
把前缀 `auto_lex:` / `man_lex:` 归一后，stderr 与退出码也全部一致。

### 3.1 .sy token 类别统计

| 类别 | 数量 |
|---|---:|
| num_INT | 20146 |
| num_FLOAT | 16 |
| Y_ID | 12422 |
| KEYWORD | 2276 |
| OPERATOR | 17221 |
| SYMBOL | 29176 |
| **合计** | **81257** |

- 覆盖 token 编号：36/36（258–293 全部出现）
- 最长 Y_ID：2100 字符（`79_var_name.sy`）
- 单文件最多 token：`86_long_code2.sy`（48031 个）
- 逐文件统计见 `per_file_statistics.csv`，机器可读结果见 `results.json`

## 4. 定向用例

共 13 个输入文件（含 CRLF 与 LF 孪生），黄金输出逐字节比对；
两个实现全部通过，失败 0 个。

| 用例 | 期望 token 数 | 期望退出码 | auto | man |
|---|---:|---:|---|---|
| `01_keywords_operators` | 33 | 0 | PASS | PASS |
| `02_comments` | 18 | 0 | PASS | PASS |
| `03_line_comment_eof` | 3 | 0 | PASS | PASS |
| `04_block_comment_eof` | 3 | 0 | PASS | PASS |
| `05_numbers` | 26 | 0 | PASS | PASS |
| `06_sign_context` | 89 | 0 | PASS | PASS |
| `07_crlf` | 16 | 0 | PASS | PASS |
| `08_illegal_recovery` | 24 | 1 | PASS | PASS |
| `09_unterminated_comment` | 5 | 1 | PASS | PASS |
| `10_identifiers` | 11 | 0 | PASS | PASS |
| `12_operator_munch` | 33 | 0 | PASS | PASS |
| `13_empty` | 0 | 0 | PASS | PASS |
| `14_int_overflow` | 15 | 1 | PASS | PASS |

定向用例覆盖：全部关键字/运算符/符号、C 风格注释（含 `/*/* ... */` 不嵌套、
EOF 前无换行）、十进制/八进制/十六进制整数、十进制/科学计数/十六进制浮点、
一元符号折叠边界（`-5`、`+5`、`a - -5`、`a-1`、`a+1`、`arr[j+1]`、
`(b)-1`、`{-1, +2, - 3}`、`5*-2`、`return -5`）、CRLF、空文件、
非法字符恢复、非法八进制 08、空十六进制前缀 0x、未闭合块注释、
整数溢出饱和、标识符与关键字前缀、无空格运算符最长匹配。

## 5. 专项断言

- PASS `47_hex_oct_add.sy: 0xf=15, 0xc=12, 075=61（八进制/十六进制数值属性）`
- PASS `46_hex_defn.sy: 0xf -> <258, 15>`
- PASS `95_float.sy: 十进制/科学计数/十六进制浮点/负浮点数值属性`
- PASS `95_float.sy: float 类型关键字为 <293, KEYWORD>`
- PASS `45_comment1.sy: 块注释按首次 */ 结束（不嵌套），return a; 正常输出`
- PASS `81_skip_spaces.sy: 唯一 CRLF 源码，输出与 LF 版一致且无诊断`
- PASS `80_chaos_token.sy: 混乱空白与跨行注释下 397 个 token、无诊断`
- PASS `79_var_name.sy: 超长标识符原样输出（最长 2100 字符）`
- PASS `55_sort_test1.sy: 二元上下文 n-1 / j+1 保留运算符（不吞符号）`
- PASS `37_op_priority3.sy: a - -5 折叠出负数属性 <258, -5> 且 '-' 为 OPERATOR`
- PASS `题面示例 expected 有 9 行`

## 6. 说明

- 全部检查项（316 项）详见 `results.json` 的 `checks` 字段。
- `构建_build/` 为脚本生成的构建目录（flex 输出、两个可执行文件），可删除后由脚本重建。
- 验证脚本只读取 `测试数据_test-data/`，不修改原始数据、原始参考程序与指导材料。

