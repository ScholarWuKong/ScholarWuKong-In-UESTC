# 实验四 已知限制探测（非必做样例）

生成时间：2026-12-19 20:49:05 +0800

| 用例 | 预期 C 语义 | calc退出 | IR有效 | lli退出/输出 | 参考C退出/输出 | 判定 |
| --- | --- | --- | --- | --- | --- | --- |
| while 内 break | C 语义应返回 5（break 提前结束循环） | 0 | 是 | 10 / `` | 5 / `` | 语义不一致（静默错误） |
| while 内 continue | C 语义应返回 18（跳过 i==3 的累加） | 0 | 是 | 21 / `` | 18 / `` | 语义不一致（静默错误） |
| 局部数组定义与访问 | C 语义应返回 7 | 1 | 否 | — / `` | 7 / `` | 编译期拒绝（语法/语义错误） |
| 关系表达式直接作为 return 表达式 | C 语义应返回 1；当前文法仅允许关系/逻辑表达式出现在 if/while 的 Cond 中 | 1 | 否 | — / `` | 1 / `` | 编译期拒绝（语法/语义错误） |
| 逻辑表达式直接作为 return 表达式 | C 语义应返回 0；当前文法未把 LOrExp 接入普通 Exp | 1 | 否 | — / `` | 0 / `` | 编译期拒绝（语法/语义错误） |
| 调用 void 函数作为表达式语句 | C 语义应输出 7 并返回 0 | 0 | 否 | — / `` | 0 / `7` | 生成 IR 无效（LLVM verifier 拒绝） |
| 全局变量用十六进制字面量初始化 | C 语义应返回 16 | 0 | 是 | 16 / `` | 16 / `` | 通过 |
| 全局变量用八进制字面量初始化 | C 语义应返回 8 | 0 | 是 | 8 / `` | 8 / `` | 通过 |
| 全局数组下标写入与读取 | C 语义应返回 7 | 0 | 是 | 7 / `` | 7 / `` | 通过 |

- **while 内 break**：语义不一致（静默错误）
- **while 内 continue**：语义不一致（静默错误）
- **局部数组定义与访问**：编译期拒绝（语法/语义错误）；证据：`Error: array 'a' not declared.`
- **关系表达式直接作为 return 表达式**：编译期拒绝（语法/语义错误）；证据：`Syntax error at line 6, column 12: syntax error`
- **逻辑表达式直接作为 return 表达式**：编译期拒绝（语法/语义错误）；证据：`Syntax error at line 2, column 13: syntax error`
- **调用 void 函数作为表达式语句**：生成 IR 无效（LLVM verifier 拒绝）；证据：`opt: /mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验四_代码生成_code-generation/验证_verification/输出_outputs/已知限制_probe/空返回调用_void-call/probe_void_call_stmt.ll:8:17: error: '@`

