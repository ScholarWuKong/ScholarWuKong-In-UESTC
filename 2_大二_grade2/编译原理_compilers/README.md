# 编译原理（Compilers）

电子科技大学信息与软件工程学院 · 大二上课程资料与实验。

> **整理时间**：2026-12-19（对应 2026 秋季学期）  
> **给第一次打开这个文件夹的人**：先看下面的“怎么用这个文件夹”；如果你是未来学期的同学，请把这里的课件、往年题、实验与报告视为历史参考，具体范围以你所在学期的任课教师和课程平台为准。

> 页面中出现的 **2026-12-19** 都是资料整理/本地验证的历史日期，不是未来读者的作业截止日期；当学期的提交清单与截止时间只保存在本机被 `.gitignore` 忽略的 `iCoding提交_*_private/` 个人提交目录，不写入 Git 或这份长期指南。

## 怎么用这个文件夹（长期阅读指南）

1. **想学课程/复习**：从 [`学习资料_docs/`](学习资料_docs/) 开始——先看最新课件，再看教材与龙书习题；**期末冲刺**直接打开 [`学习资料_docs/复习资料_review/期末复习工作台_final-review/编译原理_期末复习工作台.html`](学习资料_docs/复习资料_review/期末复习工作台_final-review/编译原理_期末复习工作台.html)（2026-12-20 新增，按第1–7章零基础详细版；**每节有 PPT 出处，右侧可直接看邓老师 PPT 原页**）。
2. **想做实验/对照代码**：进入 [`实验作业_labs/`](实验作业_labs/)；每个实验都分成 `题目_problem.md`、`指导材料_materials/`、`提交_submission/`、`验证_verification/` 与 `README.md`。
3. **想了解原始教师资料**：看 [`原始归档_archives/`](原始归档_archives/)；原始压缩包完整保留，不因整理而丢失。
4. **想搭 Windows 工具链**：看 [`工具链_tools/`](工具链_tools/)；Linux/WSL 用户直接按课程 README 安装 flex、bison、clang 即可。

> **关于当学期提交与个人信息**：这个公开目录中的实验报告是**匿名版**，封面上的姓名、学号、理论/实验教师均留空，供他人复用；带真实身份信息的 iCoding 提交副本保存在 `.gitignore` 已忽略的 `iCoding提交_*_private/` 目录（仅本机，不进入 Git、不随 GitHub 公开），README 中也不记录当学期的临时提交操作。实验代码分为“学习注释版”与“无注释提交版”，见各实验说明。

## 目录总览

```text
编译原理_compilers/
├─ README.md                              本文件：长期入口与整理说明
├─ 学习资料_docs/                         教材、课件、复习、同学笔记、习题答案、规范、手册与模板
│  ├─ 教材_books/                         4 本/版教材（含 flex/bison 中文版与《编译原理（本科教学版）》OCR 版）
│  ├─ 课程课件_slides/                    邓伏虎老师最新/往期/PDF 课件、课程讲义、周尔强老师资料、许畅参考课件
│  ├─ 复习资料_review/                    复习提纲、速成笔记、往年题回忆版、练习题、2015–2016 试卷与期末复习工作台
│  ├─ 同学笔记_classmate-notes/           同学手写笔记（16 页扫描版，从“引言”开始）
│  ├─ 习题答案_exercises/                 龙书第二版课后习题答案（按章节/习题；含图与少量源码）
│  ├─ 语言规范_language/                  SysY2022 语言定义、SysY 运行时库
│  ├─ 工具手册_manuals/                   Flex 手册
│  ├─ 命令行指南_guides/                  Windows 命令行操作
│  ├─ 报告模板_templates/                 学院实验报告规范与模板
│  └─ 参考文档_references/                LLVM 文档、C99 标准、SysYF、AST/语法参考
├─ 实验作业_labs/
│  ├─ README.md                           五个实验的总入口与状态
│  ├─ 实验一_词法分析_lexical-analysis/   Flex 词法分析器、手写扫描器、测试与报告
│  ├─ 实验二_递归下降_recursive-descent/   递归下降分析、学习注释版与干净提交版、测试与报告
│  ├─ 实验三_LR语法分析_lr-syntax-analysis/ Bison LR 语法分析、AST、测试与报告
│  ├─ 实验四_代码生成_code-generation/     2026 代码生成、测试数据、往年参考与报告
│  └─ 实验五_三地址码优化_tac-optimization/ 基本块内五类优化、自测/随机差分与报告
├─ 原始归档_archives/                     教师原包与原始测试压缩包（未修改）
│  └─ 原始压缩包_source-archives/
└─ 工具链_tools/                          2021 Windows Flex/Bison 包与使用说明
```

### 学习资料与实验的对应关系

| 内容 | 去哪里看 |
| --- | --- |
| 上课听不懂/第一次学 | `课程课件_slides/邓伏虎_最新课件_deng-fuhu-latest/` → `教材_books/` |
| 期末复习 | 先打开 `复习资料_review/期末复习工作台_final-review/编译原理_期末复习工作台.html`（零基础详细版）；其他看 `复习资料_review/`（注意往年题/笔记可能有错，不要只背答案） |
| 想参考同学整理的手写笔记 | `同学笔记_classmate-notes/`（个人理解，可能有笔误，请以课件/教材为准） |
| 课后题不会 | `习题答案_exercises/龙书第二版答案_dragon-book-2e-solutions/`（先自己做再对照） |
| 做实验/看实现 | `实验作业_labs/实验X.../题目_problem.md`、`指导材料_materials/`、`提交_submission/` |
| 验证实验代码 | 各实验的 `验证_verification/` 与 `README.md`（命令均在 WSL 实测过） |
| 查 LLVM IR/C99/SysY 细节 | `参考文档_references/`、`语言规范_language/` |

## 五套实验内容

| 实验 | 主题 | 最终提交（公开版） | 实测结果摘要 | 报告 |
| --- | --- | --- | --- | --- |
| 一 | Flex 词法分析 | `auto_lex.l`（另备手写 `man_lex.c`） | 316/316 检查通过；100/100 `.sy` 零诊断；Flex 与手写 125/125 一致 | [实验一报告](实验作业_labs/实验一_词法分析_lexical-analysis/提交_submission/实验一_词法分析_实验报告.docx) |
| 二 | 递归下降语法分析 | `rd_parser.c`（干净版）、`rd_parser_annotated.c`（学习版） | 自建 harness 57/57；官方风格旧调试库 18/20（与 100 分参考同项同分，差异见 README） | [实验二报告](实验作业_labs/实验二_递归下降_recursive-descent/提交_submission/实验二_递归下降_实验报告.docx) |
| 三 | LR 语法分析 | `lrlex.l`、`lrparser.y`、AST 源码 | 100/100 `.sy` 解析成功；ASan+UBSan 100/100；定向用例 21/21 | [实验三报告](实验作业_labs/实验三_LR语法分析_lr-syntax-analysis/提交_submission/实验三_LR语法分析_实验报告.docx) |
| 四 | 代码生成 | 2026 版 `.c/.h/.l/.y`、`Makefile` | iCoding 25/25 全对（2026-12-20 最终兼容版）；本地严格 IR/语义 23/25（25/26 按期望文本保留其非法写法）、文本一致 22/25；严格合法初版为 25/25 IR 有效且语义一致 | [实验四报告](实验作业_labs/实验四_代码生成_code-generation/提交_submission/实验四_代码生成_实验报告.docx) |
| 五 | 三地址码基本块优化（按现有资料编号） | `tac_optimizer.c`（干净版）、`tac_optimizer_annotated.c`（学习版） | 公开样例 4/4、自测 33/33、随机差分与语义验证 1000/1000、3000 行压力通过 | [实验五报告](实验作业_labs/实验五_三地址码优化_tac-optimization/提交_submission/实验五_三地址码优化_实验报告.docx) |

### 关于两份 C 文件

实验二和实验五都是“单 C 文件”作业，因此各放了两份：

- **`rd_parser.c` / `tac_optimizer.c`**：无注释的干净提交版，代码结构与功能完全相同，用于 iCoding 上传；
- **`rd_parser_annotated.c` / `tac_optimizer_annotated.c`**：与干净版代码完全相同、保留详细中文注释的学习版，适合对照读懂每一段；**不要上传它**，否则可能与提交版重复定义。

实验一、三、四是 `.l/.y/.c/.h` 多文件工程，保持一份可读实现，未另拆注释版。实验五并非原始 iCoding 目录中列出的实验一至四，而是原 `labs` 清单和 `Optimization-samples` 中已列出的拓展题，按同一规范整理；若你的学期不要求，可作为选做。

## 验证与复现（整理时实测）

所有验证均在 **WSL Ubuntu 22.04** 中完成（2026-12-19），环境：`flex 2.6.4`、`bison 3.8.2`、`gcc 11.4`、`clang/lli/opt 14.0.0`。在 WSL 中安装：

```bash
sudo apt-get update
sudo apt-get install -y flex bison clang llvm
```

各实验的验证脚本与结果：

- 实验一：[`验证_verification/run_verification.sh`](实验作业_labs/实验一_词法分析_lexical-analysis/验证_verification/run_verification.sh)（316 项检查）
- 实验二：[`验证_verification/run_all_checks.sh`](实验作业_labs/实验二_递归下降_recursive-descent/验证_verification/run_all_checks.sh)（57 条自测 + 调试库对照）
- 实验三：[`验证_verification/脚本_scripts/reproduce_all.sh`](实验作业_labs/实验三_LR语法分析_lr-syntax-analysis/验证_verification/脚本_scripts/reproduce_all.sh)（100 例 + ASan + 21 定向）
- 实验四：[`验证_verification/verify.sh`](实验作业_labs/实验四_代码生成_code-generation/验证_verification/verify.sh)（25 样例 + 14 健壮性 + 限制探测）
- 实验五：[`验证_verification/脚本_scripts/run_verification.py`](实验作业_labs/实验五_三地址码优化_tac-optimization/验证_verification/脚本_scripts/run_verification.py)（4 公开 + 33 自测 + 1000 随机 + 压力）

详细口径、原始输出与已知限制见各实验 `README.md`。特别地：

- 实验四的 25 个公开样例已全部语义通过，但 `break/continue` 代码生成、局部普通数组、关系/逻辑表达式作普通表达式、`void` 调用等仍未支持（详见实验四 README 与 `已知限制探测_summary.md`）；
- 实验二的 `rd_block` / `rd_array_subscripts` 调用约定、旧调试库 #5/#28 差异是已知风险点，均在实验二 README 中说明；
- 验证结果只表示本地可复现测试的实测情况，不代表某次线上 iCoding 的实时得分。

> 报告排版说明：各实验 `验证_verification/` 中保留了报告 Markdown 源稿和当时的生成脚本；当前 `提交_submission/` 里的 docx 封面已经统一为学院模板并区分为“公开匿名版 / 本机忽略目录中的个人版”。若重跑旧生成脚本，可能会恢复旧封面或覆盖元数据；请只把它当作正文排版参考，最终以当前 docx 为准。

## 资料出处与致谢

- 题目、教师课件、报告模板、测试数据与原始压缩包来自任课教师发放的课程资料；
- 2026-12-20 新增 `学习资料_docs/同学笔记_classmate-notes/01_引言_同学手写笔记_16页.pdf`：由同学整理提供的手写扫描笔记，原文件名 `夸克扫描王_引言.pdf`（未改动内容，仅重命名归档）；仅供课程学习交流；
- 2026-12-19 补充了来自 [Fux-i/Learning-In-UESTC](https://github.com/Fux-i/Learning-In-UESTC)（本地副本）的课件、复习资料、龙书习题答案与参考文档；Fux-i 的编译原理参考实现分发在各实验的 `参考实现_reference/`、`参考程序_examples/`；
- 实验二本地验证参考了 [PLUS-WAVE/A-UESTCer-s-Code](https://github.com/PLUS-WAVE/A-UESTCer-s-Code) 与 [guystone233/Compiler_Experiment_UESTC](https://github.com/guystone233/Compiler_Experiment_UESTC) 的公开资料；
- 参考实现仅用于对照与查错，最终代码的修复、实测与报告见各实验 `提交_submission/` 和 `验证_verification/`；
- 教材、课件、往年试题/答案与习题解答的版权归原作者与任课教师所有，仅供课程学习交流，请勿商业传播或冒充原创。
