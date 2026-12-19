# 实验五　三地址码基本块优化（tac-optimization）

用 C 语言实现的单基本块三地址码优化器：从 stdin 读入 n 条三地址码，严格按照
**常量传播 → 拷贝传播 → 常量折叠 → 代数化简 → 死代码删除** 的顺序反复优化到不动点，
向 stdout 输出优化后的代码（不输出 n）。本目录同时包含 33 个边界自测、独立 Python 参考模型、
1000 例随机差分、解释执行语义验证、3000 行压力测试、真实运行结果与中文实验报告。

- 上传源码：[提交_submission/tac_optimizer.c](提交_submission/tac_optimizer.c)（**无注释干净版**）、[提交_submission/Makefile](提交_submission/Makefile)
- 学习版源码：[提交_submission/tac_optimizer_annotated.c](提交_submission/tac_optimizer_annotated.c)（同代码 + 详细中文注释；**不要上传**）
- 实验报告（公开版）：[提交_submission/实验五_三地址码优化_实验报告.docx](提交_submission/实验五_三地址码优化_实验报告.docx)（23 页；源稿见 [验证_verification/报告源稿_report-source/](验证_verification/报告源稿_report-source/)）
- 验证汇总：[验证_verification/结果_results/测试结果汇总_summary.md](验证_verification/结果_results/测试结果汇总_summary.md)
- 机器可读统计：[验证_verification/结果_results/测试统计_statistics.json](验证_verification/结果_results/测试统计_statistics.json)

## 验证状态（2026-12-19 整理时实测）

| 测试集 | 用例数 | 结果 |
|---|---:|---|
| 公开样例（与 `.out` 逐字节比较） | 4 | **4/4 通过** |
| 静态自测（边界 / 失效 / 多轮 / 格式） | 33 | **33/33 通过**（期望、幂等、参考模型、结构检查全通过） |
| 随机合法程序（参考模型 + 幂等 + 语义 + 结构） | 1000 | **1000/1000 全通过**（每例 3 组随机初值解释执行） |
| 3000 行压力用例 | 3 | **3/3 通过**（常量链 2999 个有效轮次约 117 ms；拷贝链 1 轮；随机混合 3 轮） |
| 另一独立参考模型交叉抽查 | 400 | **400/400 一致**（额外交叉验证） |

- 编译：Windows 宿主机 gcc 15.2.0（`-O2 -std=c11 -Wall -Wextra -Wpedantic -Werror`，零告警）；WSL Ubuntu 22.04 gcc 11.4.0 + GNU Make 4.3 复验公开样例 4/4。
- 构建产物放在课程外 `D:\ScholarWuKong\.compilers-work\lab5-tac\`；`提交_submission/` **不含任何二进制或临时文件**。
- 公开版报告的封面个人信息留空；带真实信息的个人提交版另存于本机被 `.gitignore` 忽略的 `iCoding提交_*_private/` 目录，不随本公开目录发布。

## 目录结构

所有可见子目录均采用“中文_英文”命名；测试输入/输出与验证结果均为真实运行产物。

```text
实验五_三地址码优化_tac-optimization/
├── 题目_problem.md                          （平台题面，已整理为 Markdown）
├── 测试数据_test-data/公开样例_public-samples/   （opt.2 / 8 / 12 / 18 的 .in/.out，未改动）
├── README.md
├── 提交_submission/
│   ├── tac_optimizer.c                          C11 单文件优化器（无注释干净提交版）
│   ├── tac_optimizer_annotated.c                同代码 + 详细中文注释（学习版，不上传）
│   ├── Makefile                                 make / make OUT=... / make clean
│   └── 实验五_三地址码优化_实验报告.docx         中文报告（23 页）
└── 验证_verification/
    ├── 脚本_scripts/
    │   ├── reference_model.py                  独立 Python 参考模型 + 解释器 + 随机生成器
    │   ├── make_selftests.py                   生成 33 对静态自测与清单 CSV
    │   ├── run_verification.py                 全量验证（公开/自测/随机/压力/统计/汇总）
    │   ├── verify_make_wsl.sh                  WSL 下 Makefile 构建并复验公开样例
    │   ├── make_figure.py                      报告流程图（Pillow）
    │   └── build_report.py                     Markdown 源稿 → docx（python-docx）
    ├── 测试用例_test-cases/
    │   ├── selftest_01_... ~ selftest_33_...   33 对 .in / .out（共 66 个）
    │   └── 用例清单_manifest.csv                用例 id、类别、说明、条数
    ├── 结果_results/
    │   ├── 测试结果汇总_summary.md              逐用例结果与统计（推荐先看）
    │   ├── 测试统计_statistics.json             机器可读统计（含每例轮次/哈希）
    │   ├── 运行日志_run-log.txt / 构建日志_build-log.txt / 构建_wsl-make-log.txt
    │   ├── 实际输出_actual/                     4 公开 + 33 自测的实际 stdout
    │   ├── 逐轮轨迹_traces/                     4 公开 + 33 自测的 --trace 完整输出
    │   ├── 随机差分_random-diff/               1000 例的输入、参考输出、实际输出与元数据（JSONL）
    │   └── 压力用例_stress/                     3 个 3000 行用例的 .in / 实际输出 / 期望或模型结果
    └── 报告源稿_report-source/
        ├── 实验五_三地址码优化_实验报告.md
        └── figure_optimization_pipeline.png
```

`验证_verification/结果_results/测试结果汇总_summary.md` 是验证总入口；报告源稿与 `README.md`
中的数字均取自同一次完整运行（`测试统计_statistics.json`）。

## 构建与运行

### 方式 A：gcc 直接构建（Windows 宿主机验证所用方式）

```powershell
# 在实验目录下；构建到课程外，避免在提交目录留下二进制
$WORK = "D:\ScholarWuKong\.compilers-work\lab5-tac"
gcc -O2 -std=c11 -Wall -Wextra -Wpedantic -Werror `
  -o "$WORK\tac_optimizer.exe" .\提交_submission\tac_optimizer.c

# 运行：stdin 输入，stdout 输出
Get-Content .\测试数据_test-data\公开样例_public-samples\opt.12.in |
  & "$WORK\tac_optimizer.exe"          # => print 7

# 可选：--trace 把逐轮各阶段计数与改动计数写到 stderr（stdout 不变）
& "$WORK\tac_optimizer.exe" --trace < .\测试数据_test-data\公开样例_public-samples\opt.12.in
```

### 方式 B：Makefile（WSL / Linux，或装有 GNU make 的环境）

```bash
cd 提交_submission
make                                   # 默认生成 tac_optimizer
./tac_optimizer < ../测试数据_test-data/公开样例_public-samples/opt.12.in
make clean

# 或把产物输出到课程外（推荐；验证脚本即如此使用）
make -C 提交_submission OUT=/mnt/d/ScholarWuKong/.compilers-work/lab5-tac/tac_optimizer_wsl
```

`Makefile` 支持 `CC`、`CFLAGS`、`OUT` 覆盖；`make OUT=/path/to/bin` 不会在提交目录留下文件。
`verify_make_wsl.sh` 记录了 WSL 下 `make` + 4 个公开样例全部一致的日志（`构建_wsl-make-log.txt`）。

### 输入 / 输出格式

- 输入第一行 `n`，随后 `n` 行：`x = y op z`（`op ∈ {+, -, *, /}`）、`x = y`、`print x`。
  支持有符号十进制常量、任意空白、紧凑写法（`a=1`）与 CRLF；变量名 `[A-Za-z_][A-Za-z0-9_]*`，长度不限。
- 输出每条指令单独一行，单空格规范化：`x = y`、`x = y op z`、`print x`；**不输出 n**，LF 换行。
- 常量按数值规范化：`+5 → 5`、`-0 → 0`；整数除法采用 C 语义（向零截断）。

## 算法说明

### 一轮固定点

```text
本轮改动计数 = 0
1. 常量传播：前向状态表 C[var]=常量；重定义覆盖/清除；print 操作数同样传播；二元结果留给折叠
2. 拷贝传播：前向“变量→根”关系，链压平到根；重定义时先替换使用、再杀死旧事实、最后登记新事实
3. 常量折叠：两个操作数均为常量 → 编译期求值并改写为赋值
4. 代数化简：仅执行题目列出的 0/1 恒等式（见下表）
5. 死代码删除：后向活跃变量分析；print 永不删除
若本轮改动计数 > 0，回到第 1 步；否则输出当前未删除指令
```

每阶段只对当前代码做一遍前向/后向扫描（不单独在阶段内迭代到不动点），依赖外层的“整轮重复”收敛。
这与题目“重复执行以下步骤直到代码不再变化”的规定一致；公开样例 `opt.12` 需要 3 个有效轮次
（+1 个无变化确认轮）才收敛，自测 23 需 4 个有效轮次，最长压力链需 2999 个有效轮次。

### 五类优化与边界口径

| 优化 | 关键规则 |
|---|---|
| 常量传播 | `x=c` 或 `x=y` 且 `y` 已知常量 → 记录 `x`；`x=y op z` 只替换已知操作数，不在此阶段求值；`x` 被赋值即覆盖/清除旧常量；`print x` 的 `x` 也替换为常量（公开样例 opt.12/18 证实） |
| 拷贝传播 | `x=y` 且 `y` 解析到根 `r`，则 `x→r`（链压平，如 `a=b; c=a` 后 `c→b`）；重定义 `x` 时删除“目标为 x”和“根为 x”的全部事实（用根的依赖双向链表，均摊 O(1)）；使用点先按旧状态替换再失效；`x=x` 在 `x` 仍活跃时保留 |
| 常量折叠 | 两边均为常量：`+ - * /` 按 C 整数语义求值；有符号除法向零截断（`-7/2=-3`、`7/-2=-3`、`-7/-2=3`）；内部用 64 位有符号整数保存；0 除数按题设不会出现（代码中仍保护：不折叠） |
| 代数化简 | `y+0→y`、`0+y→y`、`y-0→y`、`y*1→y`、`1*y→y`、`y*0→0`、`0*y→0`、`y/1→y`；**不化简** `0-y`、`0/y`；不引入 `x-x`、`x/x`、`y*(-1)` 等题目未列规则 |
| 死代码删除 | 后向活跃变量：`print x` 加入 live；`x=...` 若 `x∉live` 删除且不标记右部；否则 `live -= {x}` 后加入右部变量。覆盖赋值、级联死代码、自引用死代码一次扫描覆盖；`print` 永不删除 |

要点：

- **依赖顺序**：常量折叠把 `b=10+5` 变成 `b=15` 后，下一轮常量传播才能继续传播；代数化简把 `x=y+0`
  变成拷贝后，下一轮拷贝传播才能继续；DCE 删掉重定义后，原本失效的拷贝可在下一轮“再生”（自测 08）。
- **失效优先级**：赋值/运算先按**旧状态**替换右部，再做杀死（`x` 作为目标与作为根都失效），最后登记新拷贝；
  源变量重赋值时以它为根的所有拷贝一起失效（自测 06、07、24、27）。
- **不使用题目未授权的变换**，因此 `x=x`、`0-y`、`0/y` 等按题面保守保留；这既符合“严格按五类规则”，也避免输出唯一性争议。
- **复杂度**：单轮 O(n+V)（V ≤ 3n；拷贝失效均摊 O(1)）；最坏轮数 O(n)（常量链），总 O(n²) 但常数很小。
  轮次上限 `200000 + 10n` 仅作防御，正常/压力输入远未触及。

## 验证方法与结果

### 一键复现

```powershell
# Windows 宿主机（bundled Python 3.12 或任意 Python 3.9+ 均可；仅标准库）
python .\验证_verification\脚本_scripts\run_verification.py
# 约 1 分钟：重新生成 33 自测 → gcc 构建到课程外 → 4 公开 → 33 自测 → 1000 随机 → 3 压力
```

脚本会重新生成 `测试用例_test-cases` 并覆盖 `结果_results/` 下的实际输出、trace、统计与汇总；
构建输出在 `TAC_WORK_DIR`（默认 `D:\ScholarWuKong\.compilers-work\lab5-tac`）。在 WSL 中运行
`python3 验证_verification/脚本_scripts/run_verification.py` 亦可（编译器自动选择 gcc）。

### 验证内容

1. **公开样例 4 个**：以二进制方式读取 `.in`，与 `.out` 逐字节比较；另查幂等、参考模型、结构约束。
2. **静态自测 33 个**（`selftest_01`～`selftest_33`，输入 0～20 条：空程序 0 条，其余 3～20 条；含仅 print）：
   常量基本/失效/后向不传播、带符号与 32 位边界、负数除法、链式拷贝、拷贝源/目标重定义、
   DCE 后拷贝再生、全部代数规则与不化简边界、`x=x` 三种情形、覆盖赋值、级联与自引用死代码、
   `print` 保留与位置、常量规范化、紧凑空白、CRLF。期望输出为按题面手工推导，不依赖被测程序回填。
3. **随机差分 1000 例**（`seed = 20261219 + i`）：每例 8～30 条操作 + 1～4 条 print；与独立 Python
   参考模型逐字节比较；再检查幂等、结构与在 3 组随机初值下解释执行的语义等价。随机生成器对除法
   只使用非零字面常量作除数；变量作除数 / `0/y` / 边界常量由静态自测覆盖。
4. **结构约束**：输出可解析、单空格规范格式、变量集合不新增（不重命名/不引入临时变量）、
   未删除指令的锚点序列为输入的子序列（保持相对顺序与 print 位置）、参考模型再优化不变。
5. **压力**：`const_add_chain_3000`（3000 行，2999 有效轮，约 117 ms 含进程启动与 trace）、
   `copy_chain_3000`（1 有效轮，约 15 ms）、`random_mixed_3000`（3 有效轮，约 12 ms，与参考模型一致）。

### 关键统计（来自真实运行）

- 公开 4/4；自测 33/33；随机：差分 1000/1000、幂等 1000/1000、语义 1000/1000、结构 1000/1000，失败 0。
- 确定性 37 例总轮次：1 轮 2 例、2 轮 18 例、3 轮 13 例、4 轮 3 例、5 轮 1 例；均值 2.541。
- 随机 1000 例总轮次：2 轮 743、3 轮 236、4 轮 19、5 轮 2；中位数 2，均值 2.28，最大 5。
- 各阶段在随机 1000 例中的活跃轮数/改写计数：常量传播 969/2610、拷贝传播 520/844、
  常量折叠 925/3047、代数化简 728/1335、死代码删除 1280/18573（共 2280 轮，可多阶段同轮活跃）。
- 另由独立参考模型抽查 400 例，400/400 一致。

逐用例结果、每例实际输出、每轮 trace 与随机 JSONL 均在 `验证_verification/结果_results/`。

## 已知边界、口径与限制

- **`x = x`**：题目未把“删除自赋值”列为优化。本实现：`x` 之后仍被使用则保留（如 `x=x; print x` → 原样；
  `x=x+0` 化为 `x=x` 后仍活跃也保留）；`x` 之后不活跃则由 DCE 删除。若评测要求无条件删除仍活跃的
  `x=x`，需以题面/评测补充规则为准调整一条规则即可（参考模型中同样如此实现）。
- **拷贝压平口径**：`a=b; c=a` 时按“在 `c=a` 处立即用 `b` 替换 `a`”的字面语义记录 `c→b`；若之后重定义 `b`，
  `c→b` 失效，不会重新推导 `c` 与 `a` 仍等值（用例 24 说明重定义 `a` 时根 `b` 仍稳定）。这是“拷贝传播只做
  语法直接拷贝”的保守口径；更强的等值类分析不在题目要求内。
- **不引入额外恒等式**：`x-x`、`x/x`、`y*(-1)`、`y/(-1)`、交换律、公共子表达式等不做。两边均为常量时
  `0/5`、`0-5` 由常量折叠正常计算（分别得 0、-5）；一边为变量的 `0/y`、`0-y` 不化简。
- **常量格式**：按数值规范化（`+5→5`、`-0→0`）；若期望逐字符保留非规范写法，需额外约定。
- **整数语义**：内部 64 位保存与求值，保证题目 32 位有符号结果范围内结果一致；除法向零截断（C99/C11）。
  不处理范围外溢出/回绕；不处理除零（题设保证不存在）。
- **单基本块**：无跳转/标号/跨块数据流/循环/数组/函数调用；仅实现题目要求的五类优化。
- **随机生成器限制**：随机程序的除法只用非零字面常量作除数；变量除数、`y/1`、`0/y` 等由 33 个静态自测覆盖，
  `0/y` 不化简与 `0-5` 折叠等边界在自测 13、22 中明确断言。
- **性能**：最坏 O(n) 轮（构造的常量链实测 2999 有效轮、约 117 ms）；普通程序 2～5 轮。轮次上限仅作防御性保护。

## 提交清单

| 文件 | 说明 |
|---|---|
| `提交_submission/tac_optimizer.c` | **上传源码（无注释干净版）**：C11 单文件优化器；stdin→stdout；可选 `--trace`（ stderr，不影响结果）；动态变量表/数组 |
| `提交_submission/tac_optimizer_annotated.c` | **学习版（不上传）**：与干净版代码相同，保留详细注释 |
| `提交_submission/Makefile` | `make` / `make OUT=...` / `make clean`；`-O2 -std=c11 -Wall -Wextra -Wpedantic` |
| `提交_submission/实验五_三地址码优化_实验报告.docx` | 公开版中文报告 23 页：封面（公开版个人信息留空）、目的、原理、内容、器材、步骤、结果与分析、总结、改进建议、附录 |
| `README.md` | 本文件：题目要点、目录、构建运行、算法、验证结果、限制、提交清单 |
| `验证_verification/` | 33 对自测、Python 参考模型/生成器/解释器、验证与报告脚本、真实结果（不含编译产物） |

> 命名：本实验目录下所有可见子目录均为“中文_英文”（`提交_submission`、`验证_verification`、
> `脚本_scripts`、`测试用例_test-cases`、`结果_results`、`实际输出_actual`、`逐轮轨迹_traces`、
> `随机差分_random-diff`、`压力用例_stress`、`报告源稿_report-source`）。临时构建与中间文件只写入
> 课程外 `D:\ScholarWuKong\.compilers-work\lab5-tac\`；提交目录无二进制。
