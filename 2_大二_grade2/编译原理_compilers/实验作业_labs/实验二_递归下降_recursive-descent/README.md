# 实验二　递归下降语法分析（Recursive Descent）

> 本目录为《编译原理》实验二公开版本。iCoding 上传源码为 **无注释的干净版 `提交_submission/rd_parser.c`**；
> 同目录 `提交_submission/rd_parser_annotated.c` 是代码相同、带详细中文注释的学习版，**不要上传**。
> `验证_verification/` 全部是本地可重复验证材料（不提交 icoding）。

> **2026-12-20 排查更正**：首次线上 0/32 的直接原因是 **iCoding 代码框里仍是平台默认空模板（三个函数都 `return NULL`），且上传区为空**，并不是本文件代码的结果；调试库的 `newInt` 空实现只是本地问题，不能据此认定平台 `newInt` 不可用。作为防御性措施，最终代码仍**不再调用 `newInt`**，整数字面量改为 `newAstNode()` + `INTEGER_LITERAL`/`ivalue` 构造；本地 57/57 与调试库 18/20 结果保持不变（后者的 #5/#28 是已知口径差异）。

## 一、交付清单（先看这里）

| 交付物 | 路径 | 状态 |
| --- | --- | --- |
| 最终提交源码（无注释干净版） | [`提交_submission/rd_parser.c`](提交_submission/rd_parser.c) | ✅ 已通过本地自建 57/57；与平台库链接编译零警告（`-Werror`） |
| 学习版源码（详细注释） | [`提交_submission/rd_parser_annotated.c`](提交_submission/rd_parser_annotated.c) | 与干净版代码相同，仅保留讲解注释；**不是上传文件** |
| 实验报告（Word，公开版） | [`提交_submission/实验二_递归下降_实验报告.docx`](提交_submission/实验二_递归下降_实验报告.docx) | ✅ 25 页；封面/目录/8 章/参考资料/3 附录；公开版个人信息留空 |
| 提交说明 | [`提交_submission/提交说明.md`](提交_submission/提交说明.md) | ✅ |
| 验证 harness | [`验证_verification/测试脚手架_harness/`](验证_verification/测试脚手架_harness/) | ✅ 自建 lexer / 平台函数 / driver / 构建脚本 / 调试库兼容桩 |
| 自建测试用例 | [`验证_verification/测试用例_tests/run_tests.py`](验证_verification/测试用例_tests/run_tests.py) | ✅ 57 条（41 合法 + 16 非法） |
| 原始验证结果 | [`验证_verification/测试结果_results/`](验证_verification/测试结果_results/) | ✅ 含 `验证结果汇总_summary.md` 与逐条输出 |
| 报告源稿与生成脚本 | [`验证_verification/报告源稿_report-src/`](验证_verification/报告源稿_report-src/) | ✅ Markdown 源稿 + `build_report.py` |
| 一键验证 | [`验证_verification/run_all_checks.sh`](验证_verification/run_all_checks.sh) | ✅ 见下 |

所有子文件夹均为“中文_英文”双语命名；构建临时产物建议放在课程外的临时工作目录，不留在实验目录。

## 二、文件地图

```text
实验二_递归下降_recursive-descent/
├─ 题目_problem.md                          # 平台题面（已整理为 Markdown）
├─ README.md                                # 本文件
├─ 指导材料_materials/                       # 原 PPT / 参考笔记（未改动）
├─ 参考实现_reference/0_100-score-reference.c # 原 100 分参考实现（未改动；仅作对照）
├─ 原始模板_original-template/               # 原模板、sysy.y、AST 样例（未改动）
├─ 提交_submission/
│  ├─ rd_parser.c                           # ★ 无注释干净提交版（473 行，iCoding 上传这个）
│  ├─ rd_parser_annotated.c                 # 同代码 + 详细中文注释（学习版，不上传）
│  ├─ 提交说明.md                           # 提交清单、接口约定、结果与限制
│  └─ 实验二_递归下降_实验报告.docx          # ★ 最终实验报告（25 页）
└─ 验证_verification/
   ├─ run_all_checks.sh                     # 一键：自建 57 条 + 调试库 20 条
   ├─ 测试脚手架_harness/
   │  ├─ 官方预编译库_official-lib/          # rdlab2.h / node_type.h / librdlab2.a + 来源说明
   │  ├─ 词法分析_lexer.c                    # SysY 子集手写词法（验证用）
   │  ├─ 平台函数实现_rd-support.c           # 重建 advance/newAstNode/newInt/rd_block/rd_array_subscripts 等
   │  ├─ 测试驱动_rd-driver.c                # --mode stmt|relexp|callparas|program，输出规范 AST
   │  ├─ harness.h                          # harness 私有声明
   │  ├─ 调试库兼容桩_newint-shim.c           # 仅本地：补齐调试库空实现的 newInt
   │  ├─ 调试库断言计数_count-assertions.gdb  # gdb 断点计数 20 条断言
   │  ├─ run_build.sh / run_official_debug_tests.sh
   ├─ 测试用例_tests/
   │  ├─ run_tests.py                       # 57 条用例定义 + 比较/结果写入
   │  └─ run_all_tests.sh                   # 构建并跑最终实现 + 原参考实现对照
   ├─ 测试结果_results/
   │  ├─ 验证结果汇总_summary.md            # 所有数字与命令的汇总（报告引用）
   │  ├─ 自建用例_最终提交实现.txt           # 57/57（41 合法 + 16 非法）
   │  ├─ 自建用例_原参考实现.txt             # 31/57（对照）
   │  ├─ 调试库_最终提交实现_stdout.txt      # 2 条失败信息（#5/#28）
   │  ├─ 调试库_原参考实现_stdout.txt        # 相同 2 条失败信息
   │  ├─ 调试库断言计数_*.txt                # 两者均 18/20
   │  └─ 调试库分析_lib-analysis/            # 反汇编/符号/字符串分析（证明 newInt 为空实现等）
   └─ 报告源稿_report-src/
      ├─ 实验二_递归下降_实验报告.md          # 报告 Markdown 源稿
      └─ build_report.py                    # python-docx 生成 docx（可选 --toc-source-pdf 回填目录页码）
```

## 三、编译与测试方法

环境：Windows 宿主机 + WSL2 Ubuntu 22.04；gcc 11.4.0、flex 2.6.4、bison 3.8.2、Python 3.10.12；
报告生成用 Windows 端 bundled Python + python-docx 1.2.0。

### 1. 一键复现（推荐）

```bash
cd /mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验二_递归下降_recursive-descent/验证_verification
bash run_all_checks.sh
```

输出（实测，2026-12-19）：

- 自建 harness：最终实现 **57/57**（合法 41/41、非法 16/16）；原参考实现 **31/57** 对照；
- 官方风格调试库：最终实现 **18/20**、原参考实现 **18/20**（两者失败项相同：#5、#28，见第五节）；
- 脚本结束打印“全部验证脚本正常结束”，exit 0。

### 2. 单独构建 / 运行

```bash
# 只用自建 harness 构建最终实现（-Wall -Wextra -Werror）
bash 验证_verification/测试脚手架_harness/run_build.sh
# → /mnt/d/ScholarWuKong/.compilers-work/lab2-build/rd_driver_harness

# 手动跑一条
printf 'int main(){return 3;}' | /mnt/d/ScholarWuKong/.compilers-work/lab2-build/rd_driver_harness --mode program
# → (BLOCK (RETURN (INT 3)))

# 跑全部 57 条自建用例（最终实现）+ 对照参考实现
bash 验证_verification/测试用例_tests/run_all_tests.sh
# 只跑调试库 20 条断言（最终实现 + 参考实现对照）
bash 验证_verification/测试脚手架_harness/run_official_debug_tests.sh
```

驱动模式：`--mode stmt`（从首记号调 `rd_stmt`）、`relexp`（`rd_relexp`）、`callparas`（`rd_call_paras`）、
`program`（跳过函数头，从函数体 `{` 调 `rd_stmt`）。AST 输出为规范化 S 表达式
（`(BIN + (REF a) (INT 1))`、`(BLOCK ...)` 等），用例与期望见 `run_tests.py`。

### 3. 重建报告 docx（可选）

```powershell
# 源稿 → docx（无目录页码）；把 docx 转 PDF 后，可再回填目录页码
C:\Users\lenovo\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe `
  验证_verification\报告源稿_report-src\build_report.py
```

报告 docx 已生成好（25 页，含封面、目录页码、页眉页脚）；源稿与脚本可复现/微调。
目录页码用 `--toc-source-pdf <pdf>` 从转换后的 PDF 自动回填（本次 3/3/7/8/9/14/21/22/23/23/24/24）。

## 四、设计要点

1. **接口**：`rd_parser.c` 只 `#include "rdlab2.h"`，实现题面要求的
   `rd_call_paras()`、`rd_relexp()`、`rd_stmt()`，以及依赖的 `rd_add_exp()`、`rd_mul_exp()`、
   `rd_unary_exp()`、`rd_primary_exp()`、`rd_eq_exp()`、`rd_l_and_exp()`、`rd_l_or_exp()` 与
   AST 构造辅助（`newBinaryOper` 等，沿用参考命名，便于平台 `rd_block`/`rd_array_subscripts` 回调链接）。
   **不定义** `newAstNode`、`newInt`、`advance`、`rd_block`、`rd_array_subscripts` 等平台符号。
2. **结合方向（按 `sysy.y` 与参考实现）**：
   - `AddExp`、`MulExp` 是左递归 → while 循环 **左结合**（`a+b*c-d` → `-(+(a,*(b,c)), d)`；
     `a-b-c` → `(a-b)-c`，与 C 语义一致）；
   - `RelExp`、`EqExp`、`LAndExp`、`LOrExp` 是右递归 → **右结合**（`a<b<c` → `a<(b<c)`）；
   - 赋值结点 `ivalue = Y_ASSIGN`（与参考、PLUS-WAVE 通过版一致）。
3. **回溯消歧**（题面 `get_cur_tok_index` / `set_cur_tok_index`）：
   - `Y_ID` 开头语句：先试探赋值（可带 `[下标]`），看到 `=` 即赋值；否则回退按 `Exp ';'` 解析；
   - `Y_ID` 开头一元表达式：前看一个记号，若为 `(` 按函数调用解析，否则回退按 LVal 处理。
4. **AST 约定**：`if_cond` 仅用于 if；并列关系用 `next`（实参、块语句、数组下标）；while 的
   `left`=条件、`right`=体；if 的 `if_cond`=条件、`left`=then、`right`=else（无 else 为 NULL）；
   引用 `DECL_REF_EXPR`（`svalue`，`left`=下标链）；二元/赋值 `BINARY_OPERATOR`；
   一元 `UNARY_OPERATOR`；调用 `CALL_EXPR`（`svalue`+`left` 实参链）；整数字面量用 `newAstNode()` 构造（不使用不可靠的 `newInt()`）；
   浮点 `FLOATING_LITERAL`（修复参考的“advance 后读 fvalue + 不设 nodeType”）；块 `COMPOUND_STMT`。
5. **在参考实现上做的修复/增强**（均有实测支撑，详见报告 5.2 / 6.5）：
   - 浮点字面量：先保存 `fvalue` 再 `advance()`，并设 `FLOATING_LITERAL`；
   - 函数调用：修复不可达分支、消费 `)`、`args` 初始化（参考的 `params` 未初始化 gcc 警告）；
   - 补齐 `Exp ';'`（函数调用语句/表达式语句）与空实参调用；
   - 括号表达式、条件、then/else/while body、`return` 等严格匹配，拒绝非法输入；
   - 整数字面量不再调用 `newInt()`，改为 `newAstNode()` 后设置 `nodeType=INTEGER_LITERAL`、`ivalue`；
   - 数组下标按非终结符自然约定调用 `rd_array_subscripts()`；块按自然约定交给 `rd_block()`；
   - 一元运算用 `UNARY_OPERATOR`；调用用 `CALL_EXPR`；
   - 赋值保留 `Y_ASSIGN`；Add/Mul 保留左结合（**不迎合**旧调试库 #5/#28，见下）。
6. **已知口径差异（重要，供复核）**：
   - 公开调试库 `librdlab2.a` 的 **#5** 期望 `a+b*c-d` 右结合（根 `+`）；这与 `sysy.y` 的 `AddExp`
     左递归、100 分参考实现、PLUS-WAVE 通过版都不一致（应为旧版/特定改写口径）。**最终保留左结合**。
   - 调试库 **#28** 的消息写“`'='` 或 `Y_ASSIGN`”，代码却把条件 ivalue 与 `Y_ASSIGN` 比较，实际只接受 `'='`，
     是判断笔误。**最终保留 `Y_ASSIGN`**。
   - 因此最终实现与该调试库为 **18/20**，与 100 分参考实现完全相同（失败项也相同）。调试过程中曾为过
     这两条把 Add/Mul 改右结合、赋值改 `'='`（当时 20/20），复核后已按文法与原参考口径改回；
     这是**主动取舍**，不是回归。原始结果与说明保存在 `测试结果_results/` 与报告 6.2。

## 五、验证结果（实测，2026-12-19）

| 验证项 | 最终提交实现 | 原参考实现（对照） | 原始文件 |
| --- | --- | --- | --- |
| 自建 harness 57 条（41 合法 + 16 非法） | **57/57** | 31/57（合法 20/41，非法 11/16） | `自建用例_*.txt` |
| 官方风格调试库 20 条断言 | **18/20** | 18/20 | `调试库_*`、`调试库断言计数_*` |
| 编译（`-Wall -Wextra -Werror`） | 零警告零错误 | —（参考有 `params` 可能未初始化警告） | `run_build.sh` 输出 |

**自建用例分类：** 题面示例/整程序 3、if/else/while 9、块/break/continue/空语句 3、
return/赋值/数组下标 6、一元/括号/浮点 4、函数调用 6、关系/相等/逻辑 7、直接 CallParams 3、
非法输入 16。最终实现全部通过；代表性 AST 与失败用例详见
[`验证结果汇总_summary.md`](验证_verification/测试结果_results/验证结果汇总_summary.md) 与报告第 6 章。

**对照差异（仅供参考，不直接等于官方成绩）：** 原参考实现 31/57，差异为：块 helper 约定 7、
数组 helper 约定 3、一元结点类型 3、浮点 1、函数调用 6、RelExp 关系链右结合 1、非法输入未拒绝 5。
其中块/数组两组取决于官方 `rd_block`/`rd_array_subscripts` 的真实约定（本实验未知），
其余有代码与实测支撑（如 `x = 1.5 + 2.25;` 参考得到 `NODE type=0 ivalue=0`；`foo(a,b+1,3);` 因
`(` 未消费失败；`a = ;`、`if () ...` 等被参考错误接受）。

## 六、已知限制 / 未验证事项（如实声明）

1. **没有官方 `rdlab2.h`/库/在线判题接口**：官方头文件与库不在实验资料中。本验证所用的接口头与
   `librdlab2.a` 来自公开仓库（见 `官方预编译库_official-lib/来源说明_source.md`）；**无法登录 icoding
   提交/评分，报告未给出、也不会编造官方通过率**。本地“18/20、57/57”仅指重建环境。
2. **`rd_block` / `rd_array_subscripts` 调用约定是假设**：本实现按“非终结符直接对应完整产生式”
   的自然约定 —— 进入时 `cur_token` 分别为 `{`、`[`，函数消费完整产生式。若官方库采用参考实现的
   调用方式（先 `advance()` 过 `{` 再调 `rd_block`；在 `Y_ID` 处调 `rd_array_subscripts`），则需改
   `rd_stmt()` 的 `Y_LBRACKET` 分支与 `rd_primary_exp()`/`rd_stmt()` 中对 `rd_array_subscripts` 的调用位置。
   **这是提交前最需要向课程确认的一点。** 参考实现在本 harness 下块/数组用例失败，正是这个
   约定差异，不能据此断言官方平台上参考一定失败（其 2024 评分 100）。
3. **调试库有缺陷 / `newInt`**：`librdlab2.a` 的 `newInt` 反汇编只有 `ret`（空实现）→ 直接链接运行会在库内
   SIGSEGV；我们注入本地 `newInt` 兼容桩才跑通 20 条断言（桩不在提交源码）。2026-12-20 首次线上 0/32 经核实是
   代码框未贴代码、运行了默认空模板所致，不能据此认定平台 `newInt` 故障。作为防御性措施，**最终提交代码仍已不调用
   `newInt`**（改为 `newAstNode()` 手工构造整数字面量）。另，其 `rd_block`、
   `rd_array_subscripts` 是恒 NULL 的桩，且只含 20 条函数级断言；**不能覆盖块/数组/整程序/错误输入**。
4. **调试库 #5/#28 口径差异**：见第四节第 6 点。最终实现不迁就它们；若课程当前评测仍按 #5 要求
   右结合树，则需按课程说明调整（但会偏离 `sysy.y` 左递归与参考实现）。
5. **AST 约定细节**：一元用 `UNARY_OPERATOR`（参考用 BINARY_OPERATOR+left NULL）；调用用
   `CALL_EXPR`（参考死代码里想用 DECL_REF_EXPR）；`Exp ';'` 直接返回表达式树（无包装结点）；
   空语句 `;` 沿用参考约定返回 NULL（不建 `NULL_STMT`）；`RelExp/EqExp/LAnd/LOr` 按 `sysy.y`
   右递归（`a<b<c` → `a<(b<c)`，参考的循环是左结合）。这些调试库都未检查，若官方隐藏用例有
   固定期望，可能需调整。
6. **只覆盖 Stmt/Exp 子集**：不解析顶层声明、函数头、局部声明（`rd_block` 负责；harness 的
   `rd_block` 只对简单 `int/float/const` 声明做了消费，不生成 AST 结点）；无类型检查/符号表/
   语义检查；无 `for/do/switch`（不在 `sysy.y`）。
7. **错误处理**：语法错误返回 NULL、无位置/恢复；`a = ;` 等 16 条非法用例均被拒绝，但不保证
   覆盖所有非法输入；`;` 返回 NULL 使调用方需配合记号下标是否前进判断成败（实现内部已这样用）。
8. **内存/深度**：回溯试探与 AST 均不释放（与参考一致，评测进程短生命周期）；未跑 ASan/Valgrind；
   极长右递归链/括号可能栈溢出。
9. **`newInt` 平台行为（已规避）**：本地调试库的 `newInt` 为空实现（平台是否相同未验证；首次线上 0/32 已确认是
   默认模板所致）。最终实现已改为 `newAstNode()` + `INTEGER_LITERAL`/`ivalue` 手工构造整数字面量，不再依赖平台
   `newInt` 是否可用。
10. **报告个人信息栏留空**：姓名/学号/班级/指导教师/日期未填写，提交前由本人补填。

## 七、提交/使用前需要确认的事项

1. **`rd_block`/`rd_array_subscripts` 的官方调用约定**（最重要）：本提交按自然约定实现；如课程
   能提供官方 `rdlab2.h`/库/样例，请复核这两处调用是否需要改成参考实现的写法。
2. **调试库 #5/#28 的口径**：已按 `sysy.y` 与参考实现采用“Add/Mul 左结合 + 赋值
   `Y_ASSIGN`”，接受本地调试库 18/20（与参考相同）。若课程另有明确说明要求迎合调试库，
   改动点很小（`rd_add_exp`/`rd_mul_exp` 改回右递归；`newBinaryOper(Y_ASSIGN,...)` 改 `'='`），
   但会偏离 `sysy.y` 与 100 分参考，**本报告不推荐**。
3. **提交方式**：`提交_submission/rd_parser.c` 为唯一上传源码（粘贴/上传到 icoding；不要上传 annotated 版），
   `验证_verification/` 不提交；报告 docx 上传到实验报告入口。如平台要求同时提交 `rdlab2.h`
   或文件命名不同，请告知。
4. **个人信息**：公开版报告封面留空；带真实信息的个人提交版保存在本机被 `.gitignore` 忽略的 `iCoding提交_*_private/` 目录，不进入 Git。
5. **是否需要附 PDF 预览**：当前只交了 docx（25 页，已渲染检查）；如需 PDF 可另行导出。

## 八、来源与诚信说明

- 题目、PPT、模板、AST 样例、`0_100-score-reference.c` 均为本实验原资料（未改动）。
- 官方风格接口头/调试库来自公开仓库 `guystone233/Compiler_Experiment_UESTC`
  （`lab2/rdlab2_icoding_debug/`）；`rdlab2.h` 与 `Soulmate404/2025_UESTC_COMPILE_PRINCIPLE_LAB`
  一致；`PLUS-WAVE/A-UESTCer-s-Code` 的 `lab2/rd_icoding.c` 与本实验参考实现同源，用作旁证。
  详见 `验证_verification/测试脚手架_harness/官方预编译库_official-lib/来源说明_source.md`。
- 最终 `rd_parser.c` 基于参考实现的接口/结构/命名整理而成，未保留其署名与评测时间注释；
  修复与新增逻辑均为本实验依据实测完成，逐条记录在报告 5.2/6.5。
- 所有测试数字来自 `验证_verification/测试结果_results/` 的原始输出；未编造官方成绩或通过率。

---

*最后验证：2026-12-19（2026 秋季学期整理时）*
