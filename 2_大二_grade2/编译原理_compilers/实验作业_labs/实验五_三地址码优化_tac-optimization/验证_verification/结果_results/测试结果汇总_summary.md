# 实验五 三地址码优化 验证结果汇总

- 生成时间：2026-12-19T22:39:16+08:00；总耗时：10.86 s
- 编译器：gcc (Ubuntu 11.4.0-1ubuntu1~22.04.5) 11.4.0
- 构建命令：`/usr/bin/gcc -O2 -std=c11 -Wall -Wextra -Wpedantic -Werror -o /mnt/d/ScholarWuKong/.compilers-work/lab5-tac/tac_optimizer /mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验五_三地址码优化_tac-optimization/提交_submission/tac_optimizer.c`
- 构建返回码：0（-Werror 下零告警）；构建产物在课程外目录
- 总体结论：**全部通过**

## 1. 公开样例（4/4）

| 样例 | 输入条数 | 输出条数 | 与 .out 逐字节一致 | 幂等 | 参考模型一致 | 结构检查 | 总轮次(含确认轮) | 有效轮次 | 实际输出 |
|---|---:|---:|---|---|---|---|---:|---:|---|
| opt.2 | 3 | 1 | PASS | PASS | PASS | PASS | 2 | 1 | `print x /` |
| opt.8 | 3 | 1 | PASS | PASS | PASS | PASS | 2 | 1 | `print 2 /` |
| opt.12 | 8 | 1 | PASS | PASS | PASS | PASS | 4 | 3 | `print 7 /` |
| opt.18 | 5 | 1 | PASS | PASS | PASS | PASS | 2 | 1 | `print 1 /` |

## 2. 静态自测（33 个）

| 序号 | 用例 id | 类别 | 说明 | 输入→输出条数 | 期望一致 | 幂等 | 参考模型 | 结构 | 总轮次 |
|---:|---|---|---|---|---|---|---|---|---:|
| 1 | `01_const_basic` | 常量传播 | 常量传播与常量折叠、死代码删除的基本联动 | 3→1 | PASS | PASS | PASS | PASS | 3 |
| 2 | `02_const_kill_and_copy` | 常量失效/拷贝 | 源变量重赋值使常量失效；重赋值后形成的新拷贝仍可传播 | 6→3 | PASS | PASS | PASS | PASS | 3 |
| 3 | `03_const_use_before_def` | 前向/后向 | 使用在定义之前不得后向传播；死定义随后被删除 | 5→2 | PASS | PASS | PASS | PASS | 3 |
| 4 | `04_const_signed_copy` | 带符号常量 | 负数常量、正负号相邻写法、常量经拷贝传播 | 5→2 | PASS | PASS | PASS | PASS | 3 |
| 5 | `05_copy_chain` | 链式拷贝 | 多级链式拷贝一次性解析到根变量 | 5→1 | PASS | PASS | PASS | PASS | 2 |
| 6 | `06_copy_src_redefined` | 拷贝失效/覆盖定义 | 拷贝源被重赋值后失效，但旧值经另一变量仍活；死赋值删除后二次传播 | 6→4 | PASS | PASS | PASS | PASS | 3 |
| 7 | `07_copy_target_redefined` | 拷贝目标重定义 | 拷贝目标 a 被重赋值后旧拷贝失效，print 分别取不同源 | 4→2 | PASS | PASS | PASS | PASS | 2 |
| 8 | `08_copy_revive_after_dce` | 迭代/DCE 后再生 | 重赋值 b=c+1 被 DCE 删除后，拷贝 a=b、c=b 重新生效，需多轮迭代 | 5→2 | PASS | PASS | PASS | PASS | 3 |
| 9 | `09_const_copy_mix` | 常量+拷贝+链式 | 常量经拷贝赋值传播、折叠、代数化简的跨轮联动 | 7→2 | PASS | PASS | PASS | PASS | 4 |
| 10 | `10_dce_overwrite` | 覆盖赋值/死代码 | a 的旧定义被覆盖；新定义折叠后删除；仅保留真正需要的定义 | 6→4 | PASS | PASS | PASS | PASS | 3 |
| 11 | `11_dce_cascade` | 死代码级联 | 仅被死指令使用的定义也应级联删除；print 保留 | 4→1 | PASS | PASS | PASS | PASS | 2 |
| 12 | `12_algebra_zero_kills_dep` | 代数化简/乘零 | a*0 与 0*a 化为 0，从而消除对 a 的依赖并让 a=x+y 变成死代码 | 6→2 | PASS | PASS | PASS | PASS | 4 |
| 13 | `13_algebra_rules_and_nonrules` | 代数化简全规则 | 全部加法/减法/乘法/除法规则；0-y 与 0/y 必须保留 | 20→12 | PASS | PASS | PASS | PASS | 3 |
| 14 | `14_algebra_self_identity` | x=x 边界 | x+0、x*1 化成 x=x 后，若 x 仍活跃则题目未授权删除，应保留 | 4→4 | PASS | PASS | PASS | PASS | 2 |
| 15 | `15_self_assign_dead` | x=x 边界 | x=x 本身不主动删除；但 x 不再被使用时按死代码删除 | 3→1 | PASS | PASS | PASS | PASS | 2 |
| 16 | `16_self_assign_live_mixed` | x=x 边界 | a+0 化成 a=a；a 仍被 print 使用，故自赋值保留（保守策略） | 3→3 | PASS | PASS | PASS | PASS | 2 |
| 17 | `17_all_dead_keep_print_const` | print 保留/全死代码 | 所有赋值均死，但 print 常量必须保留 | 5→1 | PASS | PASS | PASS | PASS | 2 |
| 18 | `18_prints_literals_identifiers` | 输出格式/字面量 | 仅 print：0、普通变量、INT_MIN/INT_MAX、下划线开头变量均原样保留 | 5→5 | PASS | PASS | PASS | PASS | 1 |
| 19 | `19_constant_format_canonicalize` | 常量规范化 | 带 + 号与 -0 的十进制字面量按数值规范化输出（+5→5，-0→0） | 4→2 | PASS | PASS | PASS | PASS | 2 |
| 20 | `20_int_bounds` | 32 位边界 | INT_MIN、INT_MAX 附近常量折叠与除法、乘法边界 | 7→3 | PASS | PASS | PASS | PASS | 3 |
| 21 | `21_div_negative_trunc` | 负数除法 | 有符号除法向零截断：-7/2=-3，7/-2=-3，-7/-2=3，1/-2=0，-1/2=0 | 10→5 | PASS | PASS | PASS | PASS | 3 |
| 22 | `22_zero_fold_vs_algebra` | 0-y/0/y 边界 | 两边常量时 0/5、0-5 正常折叠；一边为变量时 0/y、0-y 不化简 | 8→6 | PASS | PASS | PASS | PASS | 3 |
| 23 | `23_multiround_chain` | 多轮迭代 | 常量折叠→代数→DCE→再传播，共 5 个有效轮次收敛 | 10→1 | PASS | PASS | PASS | PASS | 5 |
| 24 | `24_copy_survives_root_kill` | 拷贝失效/压平根 | a=b,c=a 后重定义 a：c 的根 b 仍稳定；e=a+c 应化成 d+b | 5→2 | PASS | PASS | PASS | PASS | 2 |
| 25 | `25_print_before_redef` | print 位置/覆盖 | 先 print 旧 a，随后 a=1、a=2；旧定义均为死代码，首条 print 保留 | 4→2 | PASS | PASS | PASS | PASS | 2 |
| 26 | `26_copy_then_overwrite_print` | 拷贝/重赋值 | 同一变量两次拷贝后重赋值，两次 print 分别传播到不同源 | 4→2 | PASS | PASS | PASS | PASS | 2 |
| 27 | `27_copy_through_binary_root` | 拷贝+二元表达式 | c=a*2、d=c 后 a 被重赋值；e=d+1 经 c 传播到 b；DCE 删除旧拷贝 | 6→3 | PASS | PASS | PASS | PASS | 2 |
| 28 | `28_dce_self_use` | 自引用死代码 | a=a+b 结果未被使用，删除时不把 a、b 计入活跃集，故 b 的依赖仍可简化 | 4→2 | PASS | PASS | PASS | PASS | 2 |
| 29 | `29_overwrite_after_use` | 覆盖/活跃区间 | print a 之后重定义 a=y；旧 a=x 仅服务第一次 print，两轮后化为 print x ... | 6→4 | PASS | PASS | PASS | PASS | 2 |
| 30 | `30_dce_only_uses_in_dead` | 死指令中的使用 | 仅出现在死指令中的使用不能使定义存活；整条依赖链删除 | 4→1 | PASS | PASS | PASS | PASS | 2 |
| 31 | `31_empty_program` | 边界/空程序 | n=0 时应输出空文件（0 字节） | 0→0 | PASS | PASS | PASS | PASS | 1 |
| 32 | `32_compact_whitespace` | 输入健壮性/规范化 | 无空格、多个空格混合的合法输入也能解析，输出统一为单空格规范格式 | 3→1 | PASS | PASS | PASS | PASS | 3 |
| 33 | `33_crlf_line_endings` | 输入健壮性/CRLF | CRLF 行尾输入与 LF 输入结果一致 | 3→1 | PASS | PASS | PASS | PASS | 3 |

## 3. 随机差分（1000 例）

- 随机种子：`seed = 20261219 + i, i = 1..1000`；生成器见 `脚本_scripts/reference_model.py` 的 `generate_random`。
- 与 Python 参考模型逐字节一致：**1000/1000**
- 幂等（输出再喂入仍相同）：**1000/1000**
- 解释执行语义等价（每例 3 组随机初值）：**1000/1000**
- 结构约束（规范格式/不新增变量/顺序子序列/不动点）：**1000/1000**
- 失败数：0；随机用例与真实输出保存在 `随机差分_random-diff/随机用例与结果_random-cases.jsonl`。

随机用例轮次分布（总轮次，含最后无变化确认轮）：min=2, median=2.0, mean=2.28, max=5；直方图：`{2: 743, 3: 236, 4: 19, 5: 2}`。

## 4. 3000 行压力用例

| 用例 | 输入条数 | 输出条数 | 总轮次 | 有效轮次 | 耗时(ms) | 幂等 | 期望匹配 | 参考模型 | 输出摘要 |
|---|---:|---:|---:|---:|---:|---|---|---|---|
| `const_add_chain_3000` | 3000 | 1 | 3000 | 2999 | 67.7 | PASS | PASS | N/A | `print 2999` |
| `copy_chain_3000` | 3000 | 1 | 2 | 1 | 4.8 | PASS | PASS | N/A | `print seed` |
| `random_mixed_3000` | 3000 | 2 | 4 | 3 | 4.8 | PASS | N/A | PASS | `print -16 / print -3` |

## 5. 五阶段触发统计

说明：统计“该阶段在多少轮中产生了改动”与“累计改写计数”；一次指令改写或一次操作数替换均计 1。

| 阶段 | 公开+自测 有效轮次中的活跃轮数 | 公开+自测 累计改写计数 | 随机 1000 例 活跃轮数 | 随机 1000 例 累计改写计数 |
|---|---:|---:|---:|---:|
| 常量传播 `const_prop` | 36 | 53 | 969 | 2610 |
| 拷贝传播 `copy_prop` | 16 | 35 | 520 | 844 |
| 常量折叠 `const_fold` | 20 | 27 | 925 | 3047 |
| 代数化简 `algebraic` | 7 | 21 | 728 | 1335 |
| 死代码删除 `dce` | 52 | 108 | 1280 | 18573 |

公开+自测的轮次统计：共 37 个确定性用例，总轮次 min=1 / median=2 / max=5 / mean=2.541。

## 6. 失败明细

无。全部公开样例、静态自测、随机差分与压力用例均通过。


## 7. 复现

```powershell
# Windows 宿主机（bundled Python 或任意 Python 3.9+）
python 验证_verification/脚本_scripts/run_verification.py
```

等价地，在 WSL 中：`python3 验证_verification/脚本_scripts/run_verification.py`（编译器自动选择 gcc）。

