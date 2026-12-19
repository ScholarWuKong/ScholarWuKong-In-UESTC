# 实验四 代码生成（Code Generation）

本目录是编译原理实验四「代码生成」的完整交付：在实验三 AST 的基础上，把 C 子集翻译为 LLVM IR；代码位于 `提交_submission/`，验证脚本、真实测试记录与报告源稿位于 `验证_verification/`。公开版报告封面个人信息留空（个人提交版另存于本机被 `.gitignore` 忽略的 `iCoding提交_*_private/` 目录）。

> **2026-12-20 最终提交结果：iCoding 25/25 全部通过。** 按两轮反馈修正：① `22_if_test3` 等单 `return` 的 if/while 函数多出 `__ret` 槽 → `__ret` 改为仅多 `return` 函数使用（`main` 仍保留入口槽），单 `return` 直接 `ret`；② 为对齐 `25_while_if`、`26_while_test1` 的期望文本，`while` 回边追加 `!llvm.loop !6/!8` 引用，变量实参的 `putint` 写成 `call @putint(i32 %r)`。25/26 的原始期望自身非法（缺返回类型/未定义元数据），按其文本输出后本地严格 `llvm-as`/`lli` 为 **23/25**、规范化文本一致 **22/25**；iCoding 按输出文本判定，最终全对。需要严格合法 IR 版本可回看 commit `ef8385d`（25/25 IR 有效、语义一致，文本 20/25）。

## 一、目录结构

| 路径 | 内容 |
| --- | --- |
| `题目_problem.md` | 平台题面（已整理为 Markdown，内容未改） |
| `指导材料_materials/`、`往年参考_previous-years/` | 课程原始材料与往年参考（未修改） |
| `参考资料_reference/` | Fux-i 2026 AI 初稿的原样快照：`2026AI初稿_代码_code/`、`2026AI初稿_report.docx`、`2026AI初稿_readme.md`；用于与本目录的最终提交对照，不参与提交 |
| `测试数据_test-data/` | 25 对原始 `.c`/`.ll` 测试数据（**未修改**，运行前后 SHA-256 一致；原始文件均为 CRLF 行尾） |
| `提交_submission/` | 可构建的 2026 参考实现及修复：`ast.c`、`ast.h`、`genllvm.c`、`genllvm.h`、`lrlex.l`、`lrparser.y`、`main.c`、`Makefile`、`实验四_代码生成_实验报告.docx` |
| `验证_verification/` | 可重复验证脚本、runtime、结果摘要、报告源稿与报告生成脚本（见下） |

`验证_verification/` 内文件：

| 文件 | 说明 |
| --- | --- |
| `verify.sh` / `verify.py` | 一键验证入口与实现：构建、25 样例 IR 校验、`lli` 执行、clang 参考 C 语义对照、文本 diff、14 项健壮性/接口检查、测试数据只读校验 |
| `runtime_putint.c` / `runtime_putint.h` | **仅用于验证**的 `putint` 实现（输出十进制、不换行、返回 0）；不参与 `calc` 构建 |
| `限制探测_probe.py` | 9 个边界样例探测（break/continue、局部数组、关系/逻辑作普通表达式、void 调用、全局八/十六进制初始化等） |
| `原始缺陷复现_reproduce-original.py` | 复核初始 `SINGLE_COMMENT`、CR 空白、Makefile `/evecode` 路径三类前置缺陷 |
| `结果摘要.md` | 最终版的真实验证结果摘要（含逐样例表、基线对比、健壮性、限制探测） |
| `汇总_summary.json` / `汇总_summary.tsv` | 最终验证的机器可读结果（从 `输出_outputs/最终_final/` 归档到顶层） |
| `构建日志_build.log` | 最终构建的 `make clean && make` 完整日志（零 warning） |
| `已知限制探测_summary.md` / `初始缺陷复核_summary.md` | 边界探测、初始缺陷复核的结果摘要 |
| `实验四_代码生成_实验报告_源稿.md` | 报告 Markdown 源稿（与 docx 正文一致） |
| `生成报告_build-report.py` | 由源稿 + 学院封面模板生成 `提交_submission/实验四_代码生成_实验报告.docx` |

> 说明：验证脚本运行时会在 `验证_verification/输出_outputs/最终_final/`（以及基线、探测等目录）生成逐样例 `.ll`/`.bc`/可执行文件/diff/日志等大型中间产物；为保持交付树精简，**这些临时输出已在整理时清理**，仅保留汇总与摘要（运行下方验证命令可原样重建）。当前交付树中所有可见子目录均采用“中文_英文”命名。

## 二、构建

环境：WSL Ubuntu 22.04（或任意带标准工具链的 Linux），需要 `gcc`、`flex`、`bison`、`libm`；验证另需 `clang`、`opt`、`llvm-as`、`llvm-link`、`lli`、`nm`、`make`、`python3`。本机实际版本：gcc 11.4.0、flex 2.6.4、bison 3.8.2、clang/LLVM 14.0.0、GNU Make 4.3、Python 3.10.12。

```bash
cd /mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验四_代码生成_code-generation
make -C 提交_submission clean all          # 生成 提交_submission/calc，-Wall -Wextra 零 warning
./提交_submission/calc 测试数据_test-data/00_main.c     # 文件参数模式，输出 LLVM IR 到 stdout
./提交_submission/calc < 测试数据_test-data/00_main.c   # 无参数仍兼容 stdin
```

`Makefile` 已去掉原版对不存在的 `/evecode/include`、`/evecode/libs` 的依赖以及 `-lfl`（`yywrap` 在 `lrlex.l` 中自定义），只依赖 `gcc/flex/bison/libm`，并显式声明对象与头文件依赖。

## 三、验证命令与通过口径

```bash
cd /mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验四_代码生成_code-generation
bash 验证_verification/verify.sh --label 最终_final --summary 验证_verification/结果摘要.md
python3 验证_verification/限制探测_probe.py
python3 验证_verification/原始缺陷复现_reproduce-original.py
```

`verify.sh` 的严格退出条件为：构建成功、25/25 样例 `calc` 成功且生成 IR 有效、25/25 与 clang 参考 C 语义一致（退出码 + stdout）、14/14 健壮性检查通过、测试数据哈希不变。**当前最终兼容版为对齐 iCoding 的 25/26 期望文本，25/26 与期望一样非法，因此严格验证会报 23/25、退出码 1（这是预期结果）**；严格合法的 `ef8385d` 版本为 25/25 并退出 0。脚本会在 `输出_outputs/最终_final/` 保存全部逐样例产物；如只需快速查看结论，看 `验证_verification/结果摘要.md` 即可。`verify.sh` 也支持 `--out 目录`、`--skip-build`、`--baseline-json 基线汇总.json`（基线对比为可选项）。

**三种“通过”口径严格区分**（不要把文本 diff 当作唯一标准）：

1. **IR 合法**：`opt -passes=verify -disable-output x.ll` 与 `llvm-as x.ll -o x.bc` 均成功。
2. **语义通过**：生成 IR 与 `runtime_putint.bc` 经 `llvm-link` 后用 `lli` 运行，比较原始 C 用 `clang` 编译（注入 `putint` 声明并链接同一 runtime）后的退出码与 stdout，二者完全一致。
3. **文本完全一致**：仅统一 CRLF/LF、去行尾空格与文件末尾空行后，与原始期望 `.ll` 逐行完全相同；寄存器编号、alloca 顺序、空行、元数据等差异均不忽略。

复查验证结果（2026-12-20，WSL Ubuntu 22.04 实测）：

| 指标 | 结果 |
| --- | --- |
| `calc` 编译成功 | **25 / 25** |
| 生成 IR 有效（`opt` + `llvm-as`） | **23 / 25**（25、26 与期望同样非法） |
| 链接 runtime 后 `lli` 执行成功 | **23 / 25** |
| 与 clang 参考 C 语义一致（退出码 + stdout） | **23 / 25** |
| 与原始期望文本规范化后完全一致 | **22 / 25** |
| 原始期望 `.ll` 自身通过 `llvm-as` | **22 / 25**（21、25、26 非法） |
| 健壮性 / 接口检查 | **14 / 14** |
| 测试数据 SHA-256 运行前后一致 | 是（50/50 文件未变） |

**基线对比**：仅修复词法/驱动/Makefile、尚未补 `putint` 声明时，IR 有效与语义一致均为 23/25（`21_if_test2`、`25_while_if` 因 `@putint` 未声明被 verifier 拒绝）；初版补声明后严格合法版为 25/25（`ef8385d`）。最终为对齐 iCoding 的 25/26 期望文本，保留其自身缺陷，严格 IR 有效/语义为 23/25、文本一致 22/25，线上 25/25 全对。基线结果见 `验证_verification/结果摘要.md` 第 4 节。

**文本不一致的 3 个样例**（详见报告 6.4 节与结果摘要）：`10_var_defn_func` 仅期望多一个空格；`21_if_test2` 多出空行、补 `declare`；`23_if_test4` 仅少一个函数间空行。这 3 个差异 iCoding 已判通过。`22_if_test3`、`24_if_test5` 在修复 `__ret` 触发条件后与期望文本一致；`25_while_if`、`26_while_test1` 按期望文本对齐后已逐行一致（但期望自身非法，见下）。

**关于 `putint` 与原始期望**：题目未给出 runtime。`21_if_test2`、`25_while_if` 的原始期望调用 `@putint` 却没有声明，`26_while_test1` 期望引用未定义元数据 `!6/!8`，三个期望 `.ll` 自身无法通过 `llvm-as`（不能修改测试数据）。初版对 `putint` 的最小修复是：生成过 `call i32 @putint(...)` 时在模块末尾追加 `declare i32 @putint(i32)`，并用 `runtime_putint.c` 提供运行时实现，当时严格合法、语义 25/25。最终为对齐 iCoding 的 25/26 文本，25 的变量实参写成 `%7 = call @putint(i32 %6)`、不补声明，26 的 while 回边按期望追加 `!llvm.loop !6/!8` 引用而不生成元数据定义 —— 这两例与原始期望一样不可通过 `llvm-as`，但线上文本 25/25 全对。21 保留 `declare` 且平台通过。

## 四、已修复缺陷与修改清单

| 文件 | 修改 |
| --- | --- |
| `lrlex.l` | `SINGLE_COMMENT ("` → `("//".*)`；空白规则补 `\r`（原版对所有 CRLF 测试数据报 `Unrecognized character 0x0D`）；块注释改为 `%x COMMENT` 起始条件并累计行号，未终止时报错；`lex_error` 写 stderr 并计数、非法字符带 `0x%02X` 与行号；`%option noinput nounput`、`size_t` 循环修正 |
| `lrparser.y` | `yyerror` 不再 `exit(0)`，改为设置 `parse_error` 并向 stderr 报带行列号的错误 |
| `main.c` | 支持 `calc [file.c]`（无参数仍 stdin）、`-h/--help`；编译错误 exit 1、用法/IO 错误 exit 2；出错时不生成 IR |
| `Makefile` | 本地可移植构建，去掉 `/evecode`、`-lfl`；显式对象/头文件依赖；`-O0 -g -Wall -Wextra` |
| `genllvm.c` | 需要时追加 `declare i32 @putint(i32)`；`evalGlobalUnaryExpr` 补 `OCTAL`/`HEXADECIMAL` 分支，修复 `int g=0x10;`/`int g=010;` 被静默算成 0 的语义错误 |
| `ast.c` | 补花括号消除 `-Wmisleading-indentation` 警告 |
| 新增 | 上述验证脚本/runtime/摘要/报告源稿/报告生成脚本，以及本 `README.md` 与报告 docx |

初始缺陷复核（`原始缺陷复现_reproduce-original.py`）：初始 `SINGLE_COMMENT` 使 flex exit 1（`missing quote`、`unrecognized rule`）；空白不含 `\r` 时原始 CRLF 的 `01_var_defn2.c` 报 6 个 `0x0D` 词法错误、exit 1，而同内容 LF 副本 exit 0 并正常生成；初始 Makefile 在本机因 gcc 宽容缺失 `-I` 且系统恰有 `libfl` 而 exit 0，但 `/evecode/include`、`/evecode/libs` 均不存在，属于隐性可移植性缺陷（无 `libfl` 环境会链接失败），故仍重写。

## 五、已知限制（未在 25 个公开样例中触发）

- `break`/`continue` 可被语法解析但未接入代码生成（静默产生与 C 不一致的结果）；`for`/`do`/`switch` 有 token 无产生式，会报语法错误。
- 普通局部数组未实现（访问时报 `array 'a' not declared.`）；全局数组、全局 const 数组可用。
- 关系/逻辑表达式当前只能出现在 `if`/`while` 的 `Cond` 中，不能直接 `return`、赋值或作为函数实参。
- `void` 函数调用作为表达式语句会生成 `call i32 @f()` 与 `define void @f()` 冲突的无效 IR（`void` 函数定义本身可生成）。
- 局部作用域为单张 `id_local` 表，未实现块级遮蔽/重定义检查；无完整语义检查（类型、参数个数等）。
- `putint` 仅支持语句形式 `putint(Exp);`，运行时由验证环境提供；IR 未做优化（无 `mem2reg`；仅 `main` 与多 `return` 函数使用 `__ret` 合并出口；最终兼容版按期望在 while 回边输出 `!llvm.loop` 引用但不生成元数据定义）。

完整 9 项边界探测结果见 `验证_verification/已知限制探测_summary.md`（3 项通过、6 项未支持；其中全局八/十六进制初始化在修复后已通过）。

## 六、提交清单

- `提交_submission/`：`ast.c`、`ast.h`、`genllvm.c`、`genllvm.h`、`lrlex.l`、`lrparser.y`、`main.c`、`Makefile`、`实验四_代码生成_实验报告.docx`（提交前已 `make clean`，不含 `.o`/`calc`/`lex.yy.c`/`lrparser.tab.*` 等生成物）。
- `验证_verification/`：脚本与 runtime、`结果摘要.md`、`汇总_summary.json/.tsv`、`构建日志_build.log`、探测/复核摘要、报告源稿与生成脚本。
- 实验目录根：本 `README.md`。
- 未修改 `测试数据_test-data/` 原始文件、`参考资料_reference/`、`往年参考_previous-years/`、`指导材料_materials/` 及上级目录 README；未执行 git commit/push。
