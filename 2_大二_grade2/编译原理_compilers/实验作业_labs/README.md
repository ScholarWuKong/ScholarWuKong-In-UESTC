# 实验作业（实验作业_labs）

本目录放编译原理实验的最终代码、报告与可复现验证。整理对应 **2026 秋季学期**；实验版本/提交要求以当学期教师与平台为准。

> **最终提交（2026-12-20）**：实验一至实验五均已提交 iCoding，全部全对。下表“整理时实测状态”保留本地验证口径；实验四最终为对齐线上期望文本做了兼容处理，详见其 README 与报告。

### iCoding 平台题序与本目录编号对照

iCoding 页面上的题目顺序与本目录的“实验一～五”编号不同，按题面标题对应如下：

| iCoding 平台顺序 | 题目 | 本目录 |
| ---: | --- | --- |
| 1 | LR 语法分析 | [`实验三_LR语法分析_lr-syntax-analysis/`](实验三_LR语法分析_lr-syntax-analysis/) |
| 2 | 递归下降 | [`实验二_递归下降_recursive-descent/`](实验二_递归下降_recursive-descent/) |
| 3 | 词法分析 | [`实验一_词法分析_lexical-analysis/`](实验一_词法分析_lexical-analysis/) |
| 4 | 三地址代码基本块优化器 | [`实验五_三地址码优化_tac-optimization/`](实验五_三地址码优化_tac-optimization/) |
| 5 | 代码生成 | [`实验四_代码生成_code-generation/`](实验四_代码生成_code-generation/) |

每个实验目录的通用结构：

- `题目_problem.md`：实验题目原文；
- `指导材料_materials/`：课件、PDF 与参考笔记；
- `提交_submission/`：公开版最终源码与匿名实验报告（封面个人信息留空）；
- `验证_verification/`：可重复运行的脚本、测试输入、结果摘要与原稿；
- `README.md`：构建方式、设计说明、验证统计、已知限制与提交清单。

部分实验还包含 `参考实现_reference/`、`参考程序_examples/`、`原始模板_original-template/`、`参考资料_reference/` 或 `往年参考_previous-years/`，用来区分“老师给的材料”“参考实现”和“本目录的公开版本”。带真实姓名/学号的个人提交副本存放于本机被 `.gitignore` 忽略的 `iCoding提交_*_private/` 目录（不进入 Git）；本目录报告封面只保留学院模板的空白字段。

| 实验 | 主题 | 公开版主要提交物 | 整理时实测状态 |
| --- | --- | --- | --- |
| [`实验一_词法分析_lexical-analysis/`](实验一_词法分析_lexical-analysis/) | Flex 词法分析 | `auto_lex.l`、手写 `man_lex.c`、实验报告 | 316/316 项检查通过 |
| [`实验二_递归下降_recursive-descent/`](实验二_递归下降_recursive-descent/) | 递归下降语法分析 | 干净版 `rd_parser.c`、学习版 `rd_parser_annotated.c`、实验报告 | 自建 57/57；旧调试库 18/20（与参考同项） |
| [`实验三_LR语法分析_lr-syntax-analysis/`](实验三_LR语法分析_lr-syntax-analysis/) | Bison LR 语法分析 | `lrlex.l`、`lrparser.y`、AST 源码、实验报告 | 100/100 `.sy` 通过，ASan 干净 |
| [`实验四_代码生成_code-generation/`](实验四_代码生成_code-generation/) | AST → LLVM IR | 2026 代码生成源码、实验报告 | iCoding 25/25 全对；本地严格 IR/语义 23/25（25/26 复现期望缺陷）、文本 22/25；已知限制见 README |
| [`实验五_三地址码优化_tac-optimization/`](实验五_三地址码优化_tac-optimization/) | 基本块内五类优化 | 干净版 `tac_optimizer.c`、学习版 `tac_optimizer_annotated.c`、实验报告 | 公开 4/4，自测 33/33，随机 1000/1000 |

## 关于实验二、实验五的两份 C 文件

这两个实验在 iCoding 中以单个 C 文件为主，因此各准备两份：

- **`*.c`（无注释）**：干净提交版，适合直接上传；
- **`*_annotated.c`（详细中文注释）**：与干净版代码完全相同，用于阅读学习，**不要上传**。

实验一、三、四为多文件工程，保持一份可读实现。

## 关于“实验五”

原资料中的 `labs/` 索引列有 `tac-basic-block-optimization`，并附有 `Optimization-samples` 公开样例，因此整理时把它编号为“实验五”，按完整实验交付。它不在 Fuxi `icoding` 目录的实验一至四之内；如果你的学期只要求前四个实验，实验五可作为选做或额外练习。

## 公开版与个人提交版

- **公开版（本目录）**：报告中不包含姓名、学号等个人身份信息，源码与验证材料可供其他同学学习复用；报告首页采用同一套学院模板字段并留空。
- **个人提交版**：含真实个人信息的报告、可上传代码副本单独保存在本机被 `.gitignore` 忽略的 `iCoding提交_*_private/` 目录；当学期的提交清单、截止日期与上传顺序也只写在那个私有位置，不写入 Git 或这个长期 README，以免未来读者把临时要求当成长期指南。

## 参考实现与版权

`参考实现_reference/`、`参考程序_examples/` 内的文件来自 Fux-i 公开学习仓库或教师示例，仅作为对照与学习用途；最终提交以各实验 `提交_submission/` 下的代码和报告为准。若参考实现与当前题面不一致，实验 `README.md` 会注明修改点和已知限制。教材、课件、往年题与参考报告版权归原作者和任课教师所有，仅供课程学习交流。
