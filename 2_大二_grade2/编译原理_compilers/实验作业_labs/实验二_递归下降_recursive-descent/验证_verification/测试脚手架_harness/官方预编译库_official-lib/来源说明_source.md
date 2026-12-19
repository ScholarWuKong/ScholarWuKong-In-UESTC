# 官方风格接口头 / 预编译调试库 来源说明

本目录下的三个文件均来自公开仓库（非实验资料随附，仅用于本地验证，不属于提交源码）：

- 仓库：<https://github.com/guystone233/Compiler_Experiment_UESTC>
- 路径：`lab2/rdlab2_icoding_debug/`
  - `rdlab2.h`：官方风格的接口头（枚举 `yytokentype`、`TokenType`、`struct _ast`、
    `advance/get_cur_tok_index/set_cur_tok_index`、`newAstNode/newID/newInt`、
    `rd_block/rd_array_subscripts`、`rd_call_paras/rd_relexp/rd_stmt` 声明），
    与实验 PPT 中给出的接口/结构体一致。
  - `node_type.h`：与实验模板 `原始模板_original-template/node_type.h` 字节一致的
    节点类型枚举。
  - `librdlab2.a`：该仓库附带的“官方风格”预编译调试库（Ubuntu 20.04 / gcc 9.4 构建），
    内含 20 条针对 CallParams / RelExp / Stmt 的断言与一个 `main`。

同一接口头也出现在 2025 年的公开仓库
<https://github.com/Soulmate404/2025_UESTC_COMPILE_PRINCIPLE_LAB>（`lab2/rdlab2.h`），
字段/枚举与本目录一致，可作为旁证。

## 预编译调试库的已知问题（实测，2026-12）

1. `librdlab2.a` 中 `newInt` 的反汇编只有 `endbr64; ret`（空实现，不分配结点）。
   直接链接运行会在库内断言处 SIGSEGV（`hq_test_relexp` 读 `newInt` 返回的野指针）。
   因此 `run_official_debug_tests.sh` 链接时注入
   `测试脚手架_harness/调试库兼容桩_newint-shim.c` 并用
   `-Wl,--allow-multiple-definition` 让该定义生效；该桩只用于本地测试。
2. `librdlab2.a` 中 `rd_block`、`rd_array_subscripts` 均为 `xor eax,eax; ret`（恒返回
   NULL 的空桩），库内断言也不测试块/数组/整程序。因此该库只能验证 20 条函数级断言，
   不能验证 Block/ArraySubscripts/整程序；后者由自建 harness 覆盖。
3. 该库针对 `a+b*c-d` 期望右递归改写后的树（根为 `+`），且 `while` 断言的实现存在
   只接受赋值 `ivalue == '='` 的判断笔误（见 `测试结果_results/调试库分析_lib-analysis/`）。

## 反汇编/符号分析产物

`测试结果_results/调试库分析_lib-analysis/` 下保留了 `nm`/`objdump`/`strings` 的输出
（`lib_disasm_full.txt` 等），用于支撑上述结论；其中 `dump_lib.sh`、`inspect_lib.sh`
为当时的分析脚本（路径写的是旧目录名，仅作留档，不再直接运行）。
