# 实验二 验证结果汇总（实测，2026-12-19）

所有数字均来自本目录下保存的原始输出文件，未做人工修改。

**口径决定（重要）**：最终实现按 `sysy.y` 原文与 100 分参考实现的口径——
`AddExp/MulExp` 左递归 → 用 while 循环构造**左结合**树；`RelExp/EqExp/LAndExp/LOrExp`
按 `sysy.y` 的右递归产生式构造右结合树；赋值结点 `ivalue = Y_ASSIGN`。
公开调试库 `librdlab2.a` 的 #5（`a+b*c-d` 期望根为 `+`）与 #28（while 断言只接受 `'='`，
消息却允许 `Y_ASSIGN`）是旧版/特定改写口径与其自身判断笔误，**不迁就**，如实记为口径差异。
详见第 2 节与 `README.md`。

## 1. 环境与命令

- 宿主：Windows；WSL Ubuntu 22.04；gcc 11.4.0；flex 2.6.4；bison 3.8.2；Python 3.10.12。
- 一键复现（在 WSL 中）：
  ```bash
  cd /mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验二_递归下降_recursive-descent/验证_verification
  bash run_all_checks.sh
  ```
- 构建产物统一放在课程外 `D:\ScholarWuKong\.compilers-work\lab2-build\`（可用
  `RD_LAB2_BUILD_DIR` 覆盖），不在实验目录内留下二进制。

## 2. 官方风格预编译调试库：20 条函数级断言

构建命令（最终提交实现）：

```bash
gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror -I官方预编译库_official-lib \
    -Wl,--allow-multiple-definition \
    提交_submission/rd_parser.c 调试库兼容桩_newint-shim.c 官方预编译库_official-lib/librdlab2.a \
    -lm -o judge_final
```

结果（gdb 断点计数 `print_ok` / `print_ok_plus` / `print_fail*`）：

| 实现 | ok | ok_plus | fail | fail_info | fail_info_plus | 断言合计 | 通过 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 原参考实现 `0_100-score-reference.c` | 15 | 3 | 0 | 1 | 1 | 20 | **18/20** |
| 最终提交实现 `rd_parser.c` | 15 | 3 | 0 | 1 | 1 | 20 | **18/20** |

两者失败信息相同（见 `调试库_原参考实现_stdout.txt` 与 `调试库_最终提交实现_stdout.txt`）：

- #5 `当表达式为 a+b*c-d 时，rd_relexp 返回结点的 ivalue 应保存运算符，即为 '+' 或 Y_ADD`
- #28 `当选择语句类似 while(a+b<c) d = e+100; ，且 result 为 rd_stmt 的返回值时，result->right->ivalue 应该为 '=' 或 Y_ASSIGN，请修改`

对这两条的处理与依据：

- **#5**：`sysy.y` 中 `AddExp: ... | AddExp Y_ADD MulExp | AddExp Y_SUB MulExp` 是左递归，按
  标准改写/参考实现（while 循环）应得到左结合树 `a+b*c-d => -(+ (a, *(b,c)), d)`，根为 `-`；
  调试库却要求根为 `+`（把 AddExp 改成了右递归 `MulExp AddExp1` 的旧版口径）。参考实现是
  2024 年系统评分 100 的版本，PLUS-WAVE 通过 icoding 的实现也对 Add/Mul 用 while 左结合。
  综合后**按文法与参考实现保留左结合**，把 #5 记为“旧调试库口径差异”。
- **#28**：该断言先比较 `result->right->ivalue == '='`，随后却把 `result->left->ivalue`（条件
  `<` 的 ivalue）与 `Y_ASSIGN` 比较，条件不可能等于 `Y_ASSIGN`，实际上只接受 `'='`；而其
  提示文字写的是“'=' 或 Y_ASSIGN”。参考实现与 PLUS-WAVE 通过版都用 `Y_ASSIGN`，故保留
  `Y_ASSIGN`，把 #28 记为“调试库判断笔误”。

> 说明：该调试库的 `newInt` 是空实现、`rd_block`/`rd_array_subscripts` 是恒 NULL 的桩
> （见 `测试脚手架_harness/官方预编译库_official-lib/来源说明_source.md`）。上面的运行
> 注入了本地 `newInt` 兼容桩，仅用于让库内 20 条断言可执行；兼容桩不在提交源码中。

## 3. 自建 harness：57 条用例（41 合法 + 16 非法）

| 类别 | 用例 | 数量 | 最终提交实现 | 原参考实现 |
| --- | --- | --- | --- | --- |
| 题面示例 / 整程序 | 01–03 | 3 | 3/3 | 0/3 |
| if / else / while | 04–12 | 9 | 9/9 | 7/9 |
| 块 / break / continue / 空语句 | 13–15 | 3 | 3/3 | 1/3 |
| return / 赋值 / 数组下标 | 16–21 | 6 | 6/6 | 3/6 |
| 一元 / 括号 / 浮点 | 22–25 | 4 | 4/4 | 1/4 |
| 函数调用 / 实参链表 | 26–31 | 6 | 6/6 | 0/6 |
| 关系 / 相等 / 逻辑 | 32–38 | 7 | 7/7 | 6/7 |
| 直接调用 rd_call_paras | 39–41 | 3 | 3/3 | 2/3 |
| 非法输入（应拒绝） | E01–E16 | 16 | 16/16 | 11/16 |
| **合计** |  | **57** | **57/57** | **31/57** |

原始文件：`自建用例_最终提交实现.txt`、`自建用例_原参考实现.txt`。
用例定义与运行器：`测试用例_tests/run_tests.py`。

### 3.1 原参考实现失败用例归类（26 条）

| 差异类别 | 用例 | 说明 |
| --- | --- | --- |
| 块相关（7） | 01, 02, 03, 09, 10, 13, 14 | 参考先消费 `{` 再调用 `rd_block()`，并要求其停在 `}`；自建 harness 的 `rd_block()` 按 Block 产生式消费 `{...}` → 参考的块无法解析。属 **helper 调用约定假设差异**，不能直接推断官方平台行为 |
| 数组下标（3） | 19, 20, 21 | 参考在 `Y_ID` 处调用 `rd_array_subscripts()`，而按产生式该函数进入时应看到 `[`；自建 harness 中数组下标未被消费。同上，属约定差异 |
| 一元运算结点类型（3） | 22, 23, 41 | 参考用 `BINARY_OPERATOR` + `left=NULL`；本实现用 `UNARY_OPERATOR`。属 AST 约定选择，调试库未检查一元 |
| 浮点（1） | 25 | 参考在 `advance()` **之后**才读 `cur_token.attr.fvalue`，且不设 `nodeType`；实测得到 `(NODE type=0 ivalue=0)`。确定性缺陷 |
| 函数调用（6） | 26–31 | 参考 `rd_primary_exp` 对 `Y_ID` 恒返回非空，`rd_unary_exp` 中函数调用分支（`while(node==NULL)`）不可达；且未消费 `)`；`params` 未初始化（编译警告）。确定性缺陷 |
| 关系链结合方向（1） | 33 | `a < b < c`：`sysy.y` 的 `RelExp -> AddExp op RelExp` 是右递归（右结合），参考用 while 循环得到 `(a<b)<c`（左结合）。本实现按 `sysy.y` 的右递归构造 `a<(b<c)` |
| 非法输入未拒绝（5） | E03, E05, E09, E11, E14 | 参考对 `a = ;`、`x = (a + b;`、`if () ...`、缺循环体、`else` 后缺语句均返回“成功”的结点。错误处理不足 |

> 归类说明：块/数组两项取决于官方 `rd_block`/`rd_array_subscripts` 的真实调用约定，
> 本实验资料未提供官方实现，因此这两项只能算“在自建 harness 约定下不通过”，
> 不作为参考实现确定缺陷的结论。其余类别由代码与调试库/自建用例直接支撑。
>
> 修正前的对照版本曾把 Add/Mul 改成右结合、赋值用 `'='`，得到“最终 20/20、57/57；参考 18/20、28/57”；
> 经复核 `sysy.y` 左递归与 100 分参考/PLUS-WAVE 口径后，已改回左结合 + `Y_ASSIGN`，
> 因此现在是“最终与参考在调试库同为 18/20；自建 57/57 vs 31/57”。

## 4. 关键实测输出摘录

- 题面示例：`int main(){return 3;}` → `(BLOCK (RETURN (INT 3)))`
- `if(a+b<100) if(a-b>10) d=e+100; else d=e-100;` →
  `(IF (BIN < (BIN + (REF a) (REF b)) (INT 100)) (IF (BIN > (BIN - (REF a) (REF b)) (INT 10)) (BIN = (REF d) (BIN + (REF e) (INT 100))) (BIN = (REF d) (BIN - (REF e) (INT 100)))))`
  （else 就近绑定到内层 if）
- `while(i<10){ i=i+1; if(i==5) break; else continue; }` →
  `(WHILE (BIN < (REF i) (INT 10)) (BLOCK (BIN = (REF i) (BIN + (REF i) (INT 1))) (IF (BIN == (REF i) (INT 5)) (BREAK) (CONTINUE))))`
- `a[i+1] = b[0];` → `(BIN = (REF a (SUBS (BIN + (REF i) (INT 1)))) (REF b (SUBS (INT 0))))`
- `return foo(a, bar(b, c));` → `(RETURN (CALL foo (REF a) (CALL bar (REF b) (REF c))))`
- `a+b*c-d` → `(BIN - (BIN + (REF a) (BIN * (REF b) (REF c))) (REF d))`
  （Add/Mul 左结合，符合 sysy.y 与参考实现；调试库 #5 期望根为 `+`）
- `a < b < c` → `(BIN < (REF a) (BIN < (REF b) (REF c)))`（RelExp 按 sysy.y 右递归）
- `x = 1.5 + 2.25;` → `(BIN = (REF x) (BIN + (FLOAT 1.5) (FLOAT 2.25)))`
- 非法 `a = ;` → 最终 exit=1（拒绝）；原参考 exit=0 并返回 `(BIN = (REF a) (NIL))`
- 非法 `if(a < b c = 1;` → 最终 exit=1（残留记号报错）

## 5. 诚实结论

- 本实验**无法给出官方在线评测（icoding）的真实得分**：官方 `rdlab2.h`、`librdlab2.a`
  与在线判题规则未随资料提供，也没有可用的平台登录/提交。以上 18/20、57/57 仅指
  本地重建的官方风格调试库与自建 harness 的实测结果，不代表官方通过率。
- 调试库 20 条只覆盖 CallParams/RelExp/Stmt 的函数级断言；块、数组、整程序、错误输入
  由自建 harness 验证，后者依赖本报告第 6 节说明的 helper 调用约定假设。
- 调试库 #5/#28 未通过是本实现按 `sysy.y`/参考实现口径的主动取舍，不是回归：
  同一调试库上，原 100 分参考实现同样只过 18/20（同样失败 #5、#28）。
