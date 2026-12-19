# 原始归档（原始归档_archives）

这里保留教师原包与课程平台附件的未修改压缩包，作为唯一原始备份。整理后的实验目录是从这些压缩包及 Fux-i 参考仓库中提取、去重和重新编排得到的。2026-12-19 补充资料中的 `lab1.zip`–`lab4.rar`、`Optimization-samples.rar` 经哈希比对与本目录完全一致，因此没有重复保留；补充的 `FlexBison.zip`（Windows 工具包）放在 `工具链_tools/FlexBison工具_2021/`。

| 文件 | 原始大小 | 内容 |
| --- | ---: | --- |
| [`原始压缩包_source-archives/lab1.zip`](原始压缩包_source-archives/lab1.zip) | 23.9 MB | 实验一原始材料包：flex 工具、教材、实验一 PPT、`auto_lex` 示例和测试用例 |
| [`原始压缩包_source-archives/lab2.rar`](原始压缩包_source-archives/lab2.rar) | 1.24 MB | 实验二原始材料：`rdlex.l`、`rdparser.c`、`icoding.cpp`、`sysy.y`、`node_type.h`、AST 样例与 PPT |
| [`原始压缩包_source-archives/lab3.rar`](原始压缩包_source-archives/lab3.rar) | 725 KB | 实验三原始材料：文法/词法示例、LR 解析器示例、Makefile 教程与 PPT |
| [`原始压缩包_source-archives/lab4.rar`](原始压缩包_source-archives/lab4.rar) | 1.75 MB | 旧版实验四原始材料：LLVM 参考、旧代码生成样例、旧 PPT 与参考资料 |
| [`原始压缩包_source-archives/Optimization-samples.rar`](原始压缩包_source-archives/Optimization-samples.rar) | 663 B | 三地址码优化公开样例（4 组 `.in`/`.out`） |
| [`原始压缩包_source-archives/Ex1_test_cases.zip`](原始压缩包_source-archives/Ex1_test_cases.zip) | 60 KB | 实验一测试用例原始压缩包（已解压到 `实验一.../测试数据_test-data/`，内容与 `lab1.zip` 重复） |

说明：

- `lab1.zip` 内部还包含 `flex` 安装包、三本教材和实验报告模板；这些内容已分别提取到 `学习资料_docs/` 与 `工具链_tools/`，原始压缩包保持不变。
- 旧 `原文件/lab3/lab3/lrparser/` 和 `makefile/` 两份辅助示例只保留在 `lab3.rar` 里，避免把旧的 Eclipse 工程与 Makefile 教程目录混入当前实验目录。
- 若发生误删，可直接从本目录重新解压恢复原始文件。
