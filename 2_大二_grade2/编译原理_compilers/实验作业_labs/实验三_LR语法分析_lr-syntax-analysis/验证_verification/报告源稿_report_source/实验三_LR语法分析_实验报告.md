# 实验三 LR 语法分析 实验报告

**课程名称：** 编译原理（编译技术）　　**实验名称：** 实验三 LR 语法分析

**姓名：** ________________　　**学号：** ________________　　**班级：** ________________

**指导教师：** ________________　　**实验日期：** ________________　　**成绩：** ________________

<!-- pagebreak -->

## 一、实验目的

1. 理解 LR 分析法（LALR(1)）的基本思想，掌握“移进—归约”分析过程以及语法分析器自动生成工具 Bison 的使用方法。
2. 学习 SysY 语言的文法，掌握用 Bison 描述上下文无关文法、用 Flex 描述词法规则，并把两者结合成完整语法分析器的方法。
3. 掌握在语法分析过程中构造抽象语法树（AST）的方法：在产生式归约时执行语义动作，用结点类型 `nodeType` 与 `left/right/if_cond/next` 链接关系表示源程序结构。
4. 以参考实现为蓝本，定位并修复真实存在的缺陷（词法缓冲区溢出、空语句空指针、八进制与浮点字面量、块注释、数组下标与初始化列表等），并用可复现的批量测试与定向测试给出真实统计。
5. 学会分析 Bison 的移进/归约冲突，明确默认处理策略与文法改写策略，并如实记录已知限制。

## 二、实验原理

### 2.1 从词法分析到语法分析

Flex 生成词法分析器 `yylex()`：它按最长匹配识别标识符、关键字、整数（十进制、八进制、十六进制）、浮点、运算符、分隔符与注释，并把记号属性写入全局变量 `yylval`（在 Bison 中是 `%union` 定义的联合体）。Bison 生成 LALR(1) 语法分析器 `yyparse()`：它不断向 `yylex()` 索取记号，按“移进—归约”构造语法树。

本实验 `%union` 的字段为：

```c
%union {
    int iValue;          /* INTEGER_LITERAL 的值、运算符记号或类型记号 */
    struct _ast *pAst;   /* 非终结符对应的 AST 结点 */
    float fValue;        /* FLOATING_LITERAL 的值 */
    char *name;          /* 标识符名字 */
}
```

### 2.2 LR 分析、LALR(1) 与 Bison

LR 分析器由一个状态栈和一个文法符号栈驱动。分析表由项目集规范族与 FOLLOW 集构造；LALR(1) 在 LR(1) 的基础上合并同心项目集，状态数接近 SLR，但能力强于 SLR。Bison 默认生成 LALR(1) 分析表（`lrparser.tab.c`），用 `-d` 同时生成记号头文件 `lrparser.tab.h`。

对于文法中的冲突，Bison 的默认处理是：**移进/归约冲突默认移进，归约/归约冲突默认用先出现的规则**。如果不加说明，冲突会被静默解决；本实验用 `bison -v` 生成 `lrparser.output`，检查冲突状态并显式声明：

- 全文法只有 **1 处移进/归约冲突**，位于“悬空 else”状态：  
  `Stmt: Y_IF Y_LPAR LOrExp Y_RPAR Stmt •` 与 `Stmt: Y_IF Y_LPAR LOrExp Y_RPAR Stmt • Y_ELSE Stmt` 在展望符 `Y_ELSE` 上冲突。
- 取默认“移进”，即 `else` 与最近的 `if` 配对，符合 C/SysY 的语义。用 `%expect 1` 明确声明这一处已知冲突，构建时不再出现冲突告警。
- 没有归约/归约冲突。表达式按 `MulExp → AddExp → RelExp → EqExp → LAndExp → LOrExp` 分层书写，运算符优先级和结合性由文法层次直接决定，不需要 `%left/%right` 优先级声明；参考实现里无用的 `%left Y_ID`、`%left Y_LPAR` 已被删除。

### 2.3 语法制导的抽象语法树构造

抽象语法树结点参考题面设计：

```c
struct _ast {
    int ivalue; float fvalue; char *svalue;
    node_type nodeType;
    past left, right, if_cond, next;
};
```

在每条产生式归约时，语义动作调用 `ast.c` 中的构造函数生成结点并返回给 `$$`。`showAst(node, 0, false)` 按“先序、层号+结点类型”的格式输出：先输出自身，再依次递归 `if_cond`（仅 `IF_STMT` 在 switch 内输出）、`left`、`right`，最后按同一层号输出 `next` 兄弟链表。题面示例要求输出：

```c
0FUNCTION_DECL 'main'
1COMPOUND_STMT
2RETURN_STMT
3INTEGER_LITERAL 3
```

## 三、实验内容

1. 阅读参考实现（`参考实现_reference/` 中的 `ast.c/ast.h/Irparser.y/lrlex.l/main.c`）与实验 PPT 给出的 SysY 文法，整理出可编译、可复现的最终提交源码（统一为小写文件名 `lrparser.y`、`lrlex.l`、`ast.c`、`ast.h`、`main.c`，补 `node_type.h` 与 `Makefile`）。
2. 在 WSL Ubuntu 中用 **bison 3.8.2 + flex 2.6.4 + gcc 11.4.0** 实际构建；分析 `bison -v` 的冲突报告，消除无谓告警。
3. 以题面示例核对输出；对实验一 `测试数据_test-data` 的 125 个文件做批量运行（实际源程序是 100 个 `.sy`，另外 24 个 `.in` 是运行输入、1 个 `.gitkeep` 是占位文件，均只读引用），真实记录成功/语法错误/崩溃/超时。
4. 另设计覆盖 if/else、while、数组、函数调用、声明、初始化列表、一元/二元/逻辑表达式、浮点、注释、数组形参、空语句等的定向用例，并保存真实输出；同时设计负向用例验证错误处理。
5. 分析参考实现的缺陷并修复，对修复前后结果做逐文件对比；用 AddressSanitizer + UndefinedBehaviorSanitizer 检查内存与未定义行为。
6. 撰写实验报告与 README。

## 四、实验器材与环境

| 项目 | 版本 / 说明 |
|---|---|
| 操作系统 | Windows 宿主机 + WSL2 Ubuntu 22.04 LTS（Linux 6.6.87.2-microsoft-standard-WSL2） |
| 语法分析器生成器 | GNU Bison 3.8.2 |
| 词法分析器生成器 | Flex 2.6.4 |
| 编译器 | gcc (Ubuntu 11.4.0-1ubuntu1~22.04.5) 11.4.0 |
| 辅助工具 | GNU Make、python3 3.10（批量测试脚本）、ASan/UBSan、PowerShell（文件整理） |
| 实验数据 | 实验一 `测试数据_test-data/`：100 个 `.sy` 源程序 + 24 个 `.in` 输入 + 1 个 `.gitkeep` |
| 原始模板 | 实验三 `原始模板_original-template/`；`node_type.h` 取自同课程实验二模板（与实验三模板 `ast.h` 中枚举完全一致） |

## 五、实验步骤

1. **基线复现**：把 `参考实现_reference/` 复制到课程外临时目录，补入 `node_type.h`，用 `bison -d Irparser.y`、`flex -o lex.yy.c lrlex.l`、`gcc -O2 -g ... -lfl -lm` 构建参考实现。题面示例输出正确（4 行完全匹配），但 `bison -Wall` 报“1 shift/reduce conflict”和两条无用优先级告警。
2. **批量基线测试**：编写 `run_batch.py`，对 100 个 `.sy` 逐个以子进程运行（stdin 重定向、10 s 超时、记录退出码/信号/stderr/stdout），得到基线：**61 OK、30 CRASH、9 SYNTAX_ERROR**。崩溃中 29 个是 `SIGABRT: *** buffer overflow detected ***`，1 个是 `SIGSEGV`。
3. **定位缺陷**：逐一查看崩溃样本与错误样本的 stderr 及源码，结合 `gdb`/阅读代码确定根因（详见 6.4 节）。
4. **整理最终实现**：重写/整理 `ast.c`、`ast.h`、`lrparser.y`、`lrlex.l`、`main.c`、`Makefile`；保留参考实现的 AST 约定（对 49 个原本成功的用例，输出逐字节不变），只修正明确缺陷。
5. **构建与核对**：`make` 零编译告警；`make check` 核对题面示例；`bison -v` 确认仅 1 处悬空 else 冲突。
6. **批量复测**：同一套 `run_batch.py` 跑最终实现：**100/100 OK**，0 崩溃、0 超时、0 语法错误；无 `NOT Implemented` 兜底行。
7. **对比与内存检查**：`compare_runs.py` 对比基线与最终实现；用 `-fsanitize=address,undefined` 重新构建并跑 100 例，100 例全部 OK 且输出与最终实现逐字节相同。
8. **定向测试**：21 个用例（15 正向 + 6 负向）全部通过；正向精确比对期望输出，负向断言退出码为 1、stdout 为空、stderr 含指定错误信息与行号。
9. **一键复现**：把上述步骤固化为 `验证_verification/脚本_scripts/reproduce_all.sh`，默认输出到课程外的工作目录，课程内只保留精简摘要、关键输出和定向用例输出。

## 六、实验结果与分析

### 6.1 题面示例核对

输入 `int main(){ return 3; }`，`make check` 实际输出（与题面要求逐字节一致）：

```c
0FUNCTION_DECL 'main'
1COMPOUND_STMT
2RETURN_STMT
3INTEGER_LITERAL 3
```

### 6.2 核心文法设计

最终 `lrparser.y` 以 PPT 的 SysY 文法为准，主要产生式如下（省略动作；`{}` 与 `[]` 在 PPT 中分别记作 `Y_LBRACKET/Y_RBRACKET` 与 `Y_LSQUARE/Y_RSQUARE`）：

```text
CompUnits : CompUnit | CompUnit CompUnits
CompUnit  : Decl | FuncDef
Decl      : ConstDecl | VarDecl
ConstDecl : const Type ConstDefs ';'
ConstDef  : ID '=' ConstInitVal | ID ConstExps '=' ConstInitVal
VarDecl   : Type VarDecls ';'
VarDef    : ID | ID '=' InitVal | ID ConstExps | ID ConstExps '=' InitVal
FuncDef   : Type ID '(' ')' Block | Type ID '(' FuncParams ')' Block
FuncParam : Type ID | Type ID ParamDims
ParamDims : '[' ']' | '[' Exp ']' | '[' ']' ParamDims | '[' Exp ']' ParamDims
Block     : '{' BlockItems '}' | '{' '}'
BlockItem : Decl | Stmt
Stmt      : LVal '=' Exp ';' | ';' | Exp ';' | Block
          | while '(' LOrExp ')' Stmt
          | if '(' LOrExp ')' Stmt
          | if '(' LOrExp ')' Stmt else Stmt
          | break ';' | continue ';'
          | return Exp ';' | return ';'
Exp       : AddExp
LVal      : ID | ID ArraySubscripts
ArraySubscripts : '[' Exp ']' | '[' Exp ']' ArraySubscripts
PrimaryExp: '(' Exp ')' | LVal | num_INT | num_FLOAT
UnaryExp  : PrimaryExp | FuncCall | '+' UnaryExp | '-' UnaryExp | '!' UnaryExp
FuncCall  : ID '(' ')' | ID '(' CallParams ')'
CallParams: Exp | Exp ',' CallParams
MulExp    : UnaryExp | MulExp ('*'|'/'|'%') UnaryExp
AddExp    : MulExp | AddExp ('+'|'-') MulExp
RelExp    : AddExp | AddExp ('<'|'>'|'<='|'>=') RelExp
EqExp     : RelExp | RelExp ('=='|'!=') EqExp
LAndExp   : EqExp | EqExp '&&' LAndExp
LOrExp    : LAndExp | LAndExp '||' LOrExp
Type      : int | float | void
```

设计要点：

- **优先级与结合性**：由分层非终结符实现：`Mul > Add > Rel > Eq > And > Or`；关系/相等/逻辑层沿用 PPT 的右递归写法（`a < b < c` 解析为 `a < (b < c)`，`a && b && c` 解析为 `a && (b && c)`），与参考实现对简单表达式的结果一致。
- **关系表达式补齐链式比较**：参考实现为 `RelExp: Exp op Exp`（`Exp=AddExp`），`a < b < c` 会报语法错；最终改为 `AddExp op RelExp`，与 PPT 一致。
- **条件表达式**：`if`/`while` 的条件是 `LOrExp`，与 PPT 的 SysY 文法一致；因此 `int x = a < b;` 这类写法不属于 SysY 文法（关系/逻辑表达式只出现在条件位置），定向用例也按此限制书写。这是文法限制，不是分析器缺陷，已在“已知限制”中说明。
- **空语句**：`;` 的语义值为 `NULL`；列表连接函数 `newNextNode` 对 `NULL` 做了防御，`{ ; }`、`if (c) ; else ...`、`while (0) ;` 均可正常处理。

### 6.3 AST 设计与关键语义动作

| 源语言结构 | 结点类型与链接方式 |
|---|---|
| 函数定义 `int f(int a, int b) {...}` | `FUNCTION_DECL 'f'`：`left`=形参链表（`PARM_DECL`），`right`=`COMPOUND_STMT` |
| 数组形参 `int a[]`、`int m[][3]` | `PARM_DECL` 的 `left` 为维度链表，每个维度是一个 `ARRAY_SUBSCRIPT_EXPR`；`right=NULL` 表示空维度 `[]`，非空为维度表达式 |
| 局部变量声明 | `DECL_STMT` → `left`= `VAR_DECL`（或其链表）；全局声明不包 `DECL_STMT`（与参考实现一致） |
| 常量声明 | 沿用参考实现约定：头一个 `VAR_DECL` 的 `ivalue=1` 作标记，**局部 const 声明不再包 `DECL_STMT`**，直接输出 `VAR_DECL` |
| 变量定义与初值 | `VAR_DECL: 'a'`，`right`=初值；数组声明的维度不进 AST（与参考实现一致） |
| 赋值 `a = 1;` | `BINARY_OPERATOR '='`：`left`=左值，`right`=表达式 |
| 二元/一元运算 | `BINARY_OPERATOR`/`UNARY_OPERATOR`，`ivalue` 为运算符记号，`left/right` 为运算对象；一元只有 `left` |
| `if` | `IF_STMT`：`if_cond`=条件，`left`=then 分支，`right`=else 分支（可空） |
| `while` | `WHILE_STMT`：`left`=条件，`right`=循环体 |
| `return` / `break` / `continue` | `RETURN_STMT`（`left`=返回值或 NULL）、`BREAK_STMT`、`CONTINUE_STMT` |
| 函数调用 | `CALL_EXPR`：`left`=`DECL_REF_EXPR`（被调函数名），`right`=实参链表 |
| 括号表达式 | `PAREN_EXPR`：`left`=内部表达式 |
| 数组下标 | `ARRAY_SUBSCRIPT_EXPR`：`left`=基表达式，`right`=下标；`a[i][j]` 左结合嵌套，结构与 clang 一致 |
| 初始化列表 | `INIT_LIST_EXPR`：`left`=元素/子列表链表；数组扁平初始化按最内维分组，显式花括号保持原样 |
| 整数字面量 | `INTEGER_LITERAL`，`ivalue` 为解析后的十进制数值（八/十六进制已转换） |
| 浮点字面量 | `FLOATING_LITERAL`，`fvalue` 为 `float` 值，`showAst` 用 `%f` 输出（补充了题面参考 `showAst` 未列出的分支） |

**调用与声明中的名字**：`newIDNode` 只作为“名字→`svalue`”的临时载体，不会残留在最终 AST 中；`FUNCTION_DECL`、`VAR_DECL`、`PARM_DECL`、`DECL_REF_EXPR` 直接保存 `svalue`。

**数组下标重构**：后缀 `[i][j][k]` 先建成 `right=index` 的临时结点链表，再由 `bindArraySubscripts` 折成左结合树并清空 `next`：

```text
a[i][j][k]  =>  ARRAY_SUBSCRIPT_EXPR
                  left: ARRAY_SUBSCRIPT_EXPR
                          left: ARRAY_SUBSCRIPT_EXPR
                                  left: DECL_REF_EXPR 'a'
                                  right: i
                          right: j
                  right: k
```

参考实现用“把 declref 挂到最内层结点的 left”的技巧，2 维结果恰好正确，但 3 维及以上会把下标次序弄乱（例如 `e[3][1][0]` 输出成 `e[0][3][1]` 的结构）。重构后 1/2 维输出与参考实现完全一致，3 维及以上变为正确顺序。

**初始化列表分组**：对 `int a[4][2] = {1,2,...,8}` 这类扁平初始化，按“最内维长度”把连续普通元素每 `row` 个包成一行 `INIT_LIST_EXPR`；显式 `{...}` 子列表原样保留；末尾不足一行也成一行。最内维长度通过 `evalConstInt`（支持字面量、括号、一元 `+ - !`、二元 `+ - * / %`）从 `ConstExps` 维度链表求得；若最内维含变量（如 `int a[2][N]`）则不做分组、原样保留，不会崩溃。参考实现依赖全局 `single_num/count/fvalue` 标记，遇到“显式子列表后还有扁平元素”会丢元素，且会把 `fvalue==1.0` 的浮点字面量误判为子列表；最终实现改为按 `nodeType == INIT_LIST_EXPR` 判断，已修复（见 6.4）。

### 6.4 参考实现缺陷、根因与修复

| # | 参考实现缺陷 | 现象（基线） | 根因 | 修复与验证 |
|---|---|---|---|---|
| 1 | 标识符 `malloc(sizeof(yytext))` | 29 个用例 `SIGABRT: buffer overflow detected` | `sizeof(char*)==8`，名字长度 ≥8 时 `strcpy` 堆溢出 | 改为 `malloc(strlen(yytext)+1)`；`P13_long_names` 与 29 个原崩溃用例通过 |
| 2 | `newNextNode` 未处理 NULL | `42_empty_stmt.sy` `SIGSEGV` | 空语句 `;` 的语义值为 NULL，`last->next` 解引用 | `newNextNode` 对 NULL 做链表拼接处理；`P15`、`42` 通过 |
| 3 | 数字规则 `[+-]?0` 吞符号、无八进制 | `41/47/51` 语法错误 | `a-0` 被切成 `a` 和 `-0`；`075` 被切成 `0`、`75` | 数字不带符号；增加 `0[0-7]+` 规则并用 `strtol(...,8)`；`P11` 验证 `a-0`、`a - -0`、`0 + +0`、`075` |
| 4 | 块注释未支持 | `45/68/75/80/81` 语法错误 | 只有 `//` 规则，`/*...*/` 被当 `/`、`*` | 增加 `COMMENT` start condition 处理块注释，支持跨行、`**/`，未闭合时报错；5 个用例通过 |
| 5 | 浮点字面量未赋值 `yylval.fValue`、`newFloat` 未设 `nodeType`；不支持指数/十六进制浮点 | `95_float.sy` 语法错误；`FLOATING_LITERAL` 会落到 `NOT Implemented` | 词法规则 `return num_FLOAT` 前没有赋值；`newFloat` 只填 `fvalue` | 用 `strtod` 赋值；`newFloat` 设 `FLOATING_LITERAL`；补充 `.5`、`2.`、`1e-6`、`0x1.9p+1`、`0x.AP-3` 等写法；`showAst` 增加 `FLOATING_LITERAL %f` 分支 |
| 6 | 数组下标多维结构错误 | `05/54/65/94` 的高维下标次序错乱 | 2 维“挂 declref”技巧在 ≥3 维时次序反转 | `bindArraySubscripts` 左结合折叠；1/2 维输出保持不变，3 维起正确 |
| 7 | 数组形参维度丢失 | `64/66/84/88/96–99` 中 `int a[]` 无维度；`int a[][3]` 只有 `[3]` | `newFuncParam` 只取 `id->svalue`，丢弃维度链表 | 用 `PARM_DECL.left` 保存每个维度（空维度 `right=NULL`）；`P14` 精确验证 |
| 8 | 初始化列表分组丢元素 | `54_hidden_var.sy` 中 `int c[2][8]={{0,9},8,3}` 丢失 `8,3` | 分组循环在遇到显式子列表后 `tmp/Node` 指针错乱 | `groupInitList` 顺序扫描 + `nodeType` 判断；`P09` 验证 `mixed/trailing/partial` 不丢元素 |
| 9 | 无用优先级与构建告警 | `bison -Wall` 报 2 条 useless precedence；flex 编译有未用函数告警；`main` 未用参数告警 | `%left Y_ID`、`%left Y_LPAR` 无实际作用；未用 `noinput/nounput`；`main(argc,argv)` 未用参数 | 删除无谓 `%left`；`%option noyywrap noinput nounput yylineno`；`main` 使用可选文件参数（或 `int main(void)` 风格）；`-std=gnu11` 消除 `fileno` 隐式声明；最终构建 0 编译告警 |
| 10 | 出错后仍输出并返回 0；退出码不可区分 | 语法错误用例 `rc=0`、可能残留部分 AST | `main` 忽略 `yyparse()` 返回值；`yyerror` 只打印 `error:syntax error` 无行号 | `main` 按 `rc`/`lexical_errors` 返回 1；`yyerror` 输出 Bison verbose 信息 + 行号；未闭合注释也返回 1；`N01–N06` 验证 |

### 6.5 批量测试结果（实验一 100 个 `.sy` 样例）

**数据口径**：`测试数据_test-data/` 共 125 个文件：`*.sy` 源程序 100 个、`*.in` 标准输入 24 个、`.gitkeep` 1 个。语法分析器读取的是源程序，所以批量脚本实际运行全部 100 个 `.sy`（125 个文件全部只读引用，未修改任何文件）。每个用例独立子进程、stdin 重定向、超时 10 s。状态判定：`OK`=退出码 0 且 stderr 无诊断且 stdout 非空；`SYNTAX_ERROR`=非 0 退出或 stderr 含 `syntax error/error:/lexical error`；`CRASH`=被信号杀死（返回码为负）；`TIMEOUT`=超过 10 s。

| 状态 | 参考实现基线 | 最终实现 | 变化 |
|---|---:|---:|---|
| OK（成功输出 AST） | 61 | **100** | +39 |
| SYNTAX_ERROR | 9 | 0 | −9 |
| CRASH（SIGABRT 29 + SIGSEGV 1） | 30 | 0 | −30 |
| TIMEOUT | 0 | 0 | 0 |
| 含 `NOT Implemented` 兜底行 | 0 | 0 | 0 |
| 合计 | 100 | 100 | — |

- 参考实现基线总耗时约 2.8 s；最终实现 100 例总耗时约 2.3 s（均远小于 10 s/例超时）。最慢单例约 0.02 s（`86_long_code2.sy` 等，输出约 4 万行）。
- **说明**：“OK” 仅表示**语法分析成功并输出 AST**，不代表语义正确（本实验不做类型/作用域检查）。
- 修复来源与数量可对上：标识符溢出 29 例；空语句空指针 1 例；八进制 3 例（41/47/51）；块注释 5 例（45/68/75/80/81）；浮点 1 例（95）；合计 39 例，与基线失败→最终成功的 39 例一致。

**基线→最终逐文件对比**（`compare_runs.py`）：

- 两者都 OK 且输出**逐字节相同**：49 例（说明没有引入回归）。
- 基线失败→最终成功：39 例；基线成功→最终失败：**0 例**。
- 两者都 OK 但输出有差异：12 例，全部是**有意的结构修正**：
  - 高维下标次序修正 4 例：`05_arr_defn4`、`54_hidden_var`、`65_color`、`94_nested_loops`；
  - 数组形参维度保留 8 例：`64_calculator`、`66_exgcd`、`84_long_array2`、`88_many_params2`、`96_matrix_add`、`97_matrix_sub`、`98_matrix_mul`、`99_matrix_tran`；
  - 其中 `54_hidden_var` 同时补回了初始化列表被丢弃的 `8,3` 两个元素；`05_arr_defn4` 的 3 维下标 `e[3][1][0]` 等变为正确结构。
- 除上述变化外，其他所有原本成功用例（49 个）的输出完全不变，题面示例 4 行完全一致。

### 6.6 内存与未定义行为检查

用 `gcc -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer` 重新构建最终实现（`ASAN_OPTIONS=detect_leaks=0`，因为 AST 结点在进程退出时统一由 OS 回收、不做逐个 `free`），对 100 个 `.sy` 重新批跑：

- 100/100 OK，无 AddressSanitizer 报告（无堆/栈越界、无 use-after-free），无 UndefinedBehaviorSanitizer 报告（无有符号溢出、非法移位等）。
- 与普通 `-O2` 构建的 100 份输出逐字节一致（100/100 identical）。
- 定向用例在 ASan 构建下同样全部通过。

### 6.7 定向用例与真实输出

`验证_verification/测试用例_test_cases/` 共 21 个用例：15 个正向（`P01`–`P15`）逐字节比对 `期望_expected/*.out`；6 个负向（`N01`–`N06`）断言退出码 1、stdout 为空、stderr 含指定片段。运行结果 **21/21 通过**。

| 正向用例 | 覆盖内容 | 输出行数 |
|---|---|---:|
| P01_example | 题面示例 `int main(){return 3;}` | 4 |
| P02_declarations | 全局/局部变量、const、多声明符、float、数组声明、局部 const | 26 |
| P03_arithmetic_unary_binary | 算术优先级、括号、一元 `+ - !`、六种比较运算（条件位置） | 100 |
| P04_logical | `&&` `\|\|` `!` 及与关系/相等运算的优先级组合（条件/while 位置） | 78 |
| P05_if_else | if / if-else / 嵌套 if / 悬空 else / 空 then 分支 | 47 |
| P06_while_break_continue | while、break、continue、空循环体 | 36 |
| P07_functions | 函数定义、形参、嵌套调用、void 函数、`return;` | 45 |
| P08_arrays | 1D/2D/3D 下标、数组赋值、全局/局部数组、显式三维初始化 | 123 |
| P09_init_lists | 扁平按行分组、混合显式+扁平、`{0,9},8,3` 丢元素回归、空/单元素/不足一行 | 88 |
| P10_floats | 浮点字面量、指数/十六进制浮点、`2.`/`.5`、负负号、浮点初始化分组 | 45 |
| P11_octal_hex_zero | `075`、`0x1F`、`a-0`、`a - -0`、`0 + +0`、`010` | 42 |
| P12_comments | `//` 行注释、跨行/行内块注释、注释夹在记号之间 | 23 |
| P13_long_names | 超 8 字节长标识符（堆溢出回归用例） | 18 |
| P14_array_params | `int a[]`、`int m[][3]` 形参维度、数组传参、二维调用 | 75 |
| P15_empty_blocks_scopes | 嵌套块、空块、连续空语句 `;;` | 15 |

负向用例实际 stderr（真实输出，节选）：

```text
N01_empty_input.sy          error: syntax error, unexpected end of file, expecting Y_INT or Y_FLOAT or Y_VOID or Y_CONST at line 2
N02_missing_semicolon.sy    error: syntax error, unexpected Y_RETURN, expecting Y_SEMICOLON at line 3
N03_bad_character.sy        error: lexical error: unexpected character '@' (0x40) at line 2
                            error: syntax error, unexpected Y_ERROR, expecting Y_SEMICOLON at line 2
N04_unterminated_comment.sy error: unterminated block comment at line 5
N05_unexpected_else.sy      error: syntax error, unexpected Y_ELSE at line 2
N06_missing_rbrace.sy       error: syntax error, unexpected end of file, expecting Y_RBRACKET at line 3
```

**P01（题面示例）真实输出**：

```c
0FUNCTION_DECL 'main'
1COMPOUND_STMT
2RETURN_STMT
3INTEGER_LITERAL 3
```

**P05 悬空 else 片段**（`if (a) if (b) b = 2; else b = 3;`，else 归内层 if）：

```c
2IF_STMT
3DECL_REF_EXPR: 'a'
3IF_STMT
4DECL_REF_EXPR: 'b'
4BINARY_OPERATOR '='
5DECL_REF_EXPR: 'b'
5INTEGER_LITERAL 2
4BINARY_OPERATOR '='
5DECL_REF_EXPR: 'b'
5INTEGER_LITERAL 3
```

**P08 三维下标真实输出片段**（`v[i][j][k]`，下标顺序为 i→j→k）：

```c
5ARRAY_SUBSCRIPT_EXPR
6ARRAY_SUBSCRIPT_EXPR
7ARRAY_SUBSCRIPT_EXPR
8DECL_REF_EXPR: 'v'
8DECL_REF_EXPR: 'i'
7DECL_REF_EXPR: 'j'
6DECL_REF_EXPR: 'k'
```

**P14 数组形参真实输出片段**（`int a[]` 与 `int m[][3]`）：

```c
1PARM_DECL 'a'
2ARRAY_SUBSCRIPT_EXPR
1PARM_DECL 'n'
...
1PARM_DECL 'm'
2ARRAY_SUBSCRIPT_EXPR
2ARRAY_SUBSCRIPT_EXPR
3INTEGER_LITERAL 3
```

**P10 浮点字面量真实输出片段**（`03.25`、`1e-3`、`0x1.8p+2`、`0x.8p+1`、`- -1e1`）：

```c
0VAR_DECL: 'B'
1FLOATING_LITERAL 3.250000
0VAR_DECL: 'C'
1FLOATING_LITERAL 0.001000
0VAR_DECL: 'D'
1FLOATING_LITERAL 6.000000
0VAR_DECL: 'E'
1FLOATING_LITERAL 1.000000
...
4UNARY_OPERATOR '-'
5UNARY_OPERATOR '-'
6FLOATING_LITERAL 10.000000
```

**实验一 `95_float.sy` 真实输出片段**（基线语法错误，最终成功；`FLOATING_LITERAL` 分支）：

```c
0VAR_DECL: 'RADIUS'
1FLOATING_LITERAL 5.500000
0VAR_DECL: 'PI'
1FLOATING_LITERAL 3.141593
0VAR_DECL: 'EPS'
1FLOATING_LITERAL 0.000001
0VAR_DECL: 'PI_HEX'
1FLOATING_LITERAL 3.141593
0VAR_DECL: 'HEX2'
1FLOATING_LITERAL 0.078125
0VAR_DECL: 'FACT'
1UNARY_OPERATOR '-'
2FLOATING_LITERAL 33000.000000
```

（`PI` 在源程序中写作 `03.141592653589793`，`0x.AP-3` 等写法也被正确解析为浮点数。）

**P09 初始化列表真实输出摘要**（不丢元素；按最内维分组）：

```text
flat[4][2]    = {1,2,3,4,5,6,7,8}   -> INIT_LIST_EXPR > [1,2] [3,4] [5,6] [7,8]
mixed[2][4]   = {{1,2},3,4,5,6}     -> INIT_LIST_EXPR > [1,2] [3,4,5,6]
trailing[2][8]= {{0,9},8,3}         -> INIT_LIST_EXPR > [0,9] [8,3]
empty[3][2]   = {}                  -> INIT_LIST_EXPR（空）
one[4]        = {7}                 -> INIT_LIST_EXPR > [7]
partial[2][3] = {1,2,3,4}           -> INIT_LIST_EXPR > [1,2,3] [4]
```

### 6.8 与参考实现的输出差异说明

- 49 个原本成功用例：逐字节一致（题面示例也一致）。
- 12 个原本成功但输出变化：`05/54/65/94` 的高维下标次序修正；`64/66/84/88/96–99` 的数组形参维度补全；`54` 还补回丢失的初始化元素。详见 `验证_verification/结果_results/对比_reference-vs-final.md` 中的逐行 diff 预览。
- 新增对局部 `const` 的说明：参考实现约定“局部 const 声明不包 `DECL_STMT`”，本实现保留该约定（`P02` 中 `local_c` 直接输出 `VAR_DECL`），以最大化与参考输出的一致性；若按 clang 结构严格要求，属于已知差异，见“已知限制”。

## 七、总结

本实验在参考实现基础上完成了一个可编译、可运行、可复现的 Bison + Flex SysY 语法分析器。最终版本：

1. 构建零编译告警；`bison -v` 仅有 1 处悬空 else 冲突（`%expect 1`，默认移进即 C/SysY 语义），无归约/归约冲突；题面示例输出逐字节匹配。
2. 对实验一 100 个 `.sy` 样例：参考实现基线 61 OK / 30 CRASH / 9 SYNTAX_ERROR；最终实现 **100/100 OK**，0 崩溃、0 超时、0 语法错误、0 `NOT Implemented`。
3. 修复了 10 类真实缺陷：标识符堆溢出（29 例 SIGABRT）、空语句空指针（1 例 SIGSEGV）、八进制与 `a-0` 词法错误（3 例）、块注释（5 例）、浮点字面量（1 例）、高维下标结构、数组形参维度丢失、初始化列表丢元素、构建告警、错误退出码。
4. ASan + UBSan 下 100/100 OK 且输出与正式构建逐字节一致；21 个定向用例（15 正向 + 6 负向）全部通过；49 个原成功用例输出不变、0 回归。
5. 如实记录了仅做语法分析、SysY 文法边界、`showAst` 浮点格式、const 约定、初始化分组限制等已知限制，未伪造任何通过率。

## 八、已知限制

1. **只做语法分析**：不做语义检查（未声明标识符、类型不匹配、重复定义、数组越界、函数实参个数等均不报错）；AST 中也不含类型与作用域信息。
2. **文法范围**：严格按 PPT 的 SysY 文法，不支持 `for`、`do-while`、`switch`、`goto`、`++/--`、复合赋值（`+=` 等）、三目运算符、指针、结构体、函数原型/声明、字符串与字符字面量、初始化尾随逗号；关系/相等/逻辑表达式只允许出现在 `if`/`while` 条件位置（`Exp` 只到 `AddExp`），`int x = a < b;`、`return a && b;` 等会报语法错误。
3. **`const` 约定**：局部 `const` 声明沿用参考实现，不包 `DECL_STMT`（直接输出 `VAR_DECL`）；与 clang 的 `DeclStmt > VarDecl` 结构不一致，但全局/局部普通变量声明与参考实现一致（局部包 `DECL_STMT`，全局不包）。
4. **数组声明维度**：与参考实现一致，`VAR_DECL`/`PARM_DECL` 不输出数组静态维度（形参维度是后续补全的，作为 `PARM_DECL.left` 的 `ARRAY_SUBSCRIPT_EXPR` 链表）；`int a[2][N]` 这类最内维含变量的初始化列表不做分组（原样保留扁平列表）。
5. **初始化列表分组**：只做最内层一维分组（按最内维长度），对 3 维以上全扁平初始化不会递归补全外层行；显式花括号原样保留；不检查元素个数是否与维度匹配（缺省补零等语义未实现）。
6. **浮点输出格式**：`FLOATING_LITERAL` 用 `%f`（6 位小数），题面参考 `showAst` 未给出该分支；值以 `float` 存储，精度有限（如 `03.141592653589793` 显示为 `3.141593`）。
7. **错误恢复**：遇到第一个语法/词法错误即停止（Bison 未启用错误恢复），只输出错误信息与行号，不产生部分 AST；空输入视为语法错误（退出码 1）。
8. **内存管理**：AST 与标识符字符串在进程生命周期内不释放（不调用 `free`）；ASan 检查时关闭 leak 检测。对一次性运行的语法分析器可接受，但若作为库循环调用需补释放逻辑。
9. **极端输入**：未对超大输入（数万行以上）或极深嵌套做专门的栈/性能优化，默认依赖系统栈；本地 100 例中最大输出约 4 万行、单例耗时约 0.02 s。
10. **参考实现原有输出差异**：12 个原成功用例的 AST 因高维下标/数组形参/初始化列表修正而变化（见 6.8）；其余 49 个不变。

## 九、改进建议

1. 把 `showAst` 的 `FLOATING_LITERAL` 输出格式（`%f` 还是 `%g`）与 `const` 声明是否包 `DECL_STMT` 两处约定与课程/助教确认，必要时统一为 clang 风格。
2. 把 `Exp` 扩展为包含完整的 `LOrExp` 层次（或按课程实际文法），可支持 `int x = a < b;`、`return a && b;` 等常见写法；代价是需要重新检查优先级与冲突。
3. 初始化列表按维度递归分组，并支持尾随逗号、缺省补零/字符串初始化等 C 语义。
4. 增加语义分析阶段（符号表、类型检查、作用域），并把变量类型、数组维度等属性写入 AST 结点，使 AST 更接近 clang。
5. 引入错误恢复（`error` 记号同步）与多错误报告；为 AST 增加源码位置（行/列）信息。
6. 增加 AST 释放函数与内存池；对超大输入采用迭代构造或增大栈，避免深递归。
7. 在 CI 中固化 `reproduce_all.sh` + 正/负向回归用例；对 `showAst` 输出与期望做快照测试。

## 十、附录

### 附录 A　复现命令

```bash
# 在 WSL Ubuntu 22.04 中（无需 root 安装额外依赖）：
cd "/mnt/d/ScholarWuKong/ScholarWuKong-In-UESTC/2_大二_grade2/编译原理_compilers/实验作业_labs/实验三_LR语法分析_lr-syntax-analysis"
bash 验证_verification/脚本_scripts/reproduce_all.sh
# 默认工作目录：/mnt/d/ScholarWuKong/.compilers-work/lab3-lr-work/reproduce
```

单独构建与核对：

```bash
# 把 提交_submission/ 复制到临时目录（避免构建产物污染提交目录），然后：
make            # bison 3.8.2 + flex 2.6.4 + gcc 11.4.0，0 编译告警
make check      # 题面示例 4 行逐字节比对：check OK
printf 'int main(){\n    return 3;\n}\n' | ./lrparser
```

### 附录 B　提交与验证文件清单

| 路径 | 说明 |
|---|---|
| `提交_submission/lrparser.y` | Bison 文法与 AST 语义动作（最终版） |
| `提交_submission/lrlex.l` | Flex 词法分析器（最终版） |
| `提交_submission/ast.c` / `ast.h` | AST 结点构造、`showAst`、下标折叠、初始化分组、常量求值 |
| `提交_submission/main.c` | 入口；stdin 或可选文件参数；按退出码区分成功/失败 |
| `提交_submission/node_type.h` | 课程提供的结点类型枚举（取自实验二模板，与实验三模板 `ast.h` 中枚举一致；题面称“无需上传”，本地构建必需） |
| `提交_submission/Makefile` | 可复现构建（`all`/`check`/`clean`） |
| `提交_submission/实验三_LR语法分析_实验报告.docx` | 本报告 |
| `验证_verification/脚本_scripts/` | `run_batch.py`、`compare_runs.py`、`run_directed.py`、`reproduce_all.sh` |
| `验证_verification/测试用例_test_cases/` | 15 正向 + 6 负向 `.sy` 用例及 `期望_expected/` 15 份期望输出 |
| `验证_verification/结果_results/` | 精简摘要、对比、ASan 摘要、关键输出、定向输出、汇总 JSON |
| `验证_verification/报告源稿_report_source/` | 本报告 Markdown 源稿与 docx 生成脚本（`build_report_docx.py` 位于 `脚本_scripts/`） |
| `README.md` | 实验目录总说明：文件地图、构建/运行、设计、验证、限制、提交清单 |

### 附录 C　参考实现基线时的真实错误（节选）

```text
# 29 个用例（如 21_if_test2、55_sort_test1、79_var_name、95_float 等）
*** buffer overflow detected ***: terminated   (SIGABRT, rc=-6)

# 42_empty_stmt.sy
（无 stderr，SIGSEGV, rc=-11）

# 9 个语法错误用例
41_unary_op2 / 45_comment1 / 47_hex_oct_add / 51_short_circuit3 / 68_brainfk /
75_max_flow / 80_chaos_token / 81_skip_spaces / 95_float
error:syntax error
```

参考实现可编译、题面示例正确；其批量失败均来自上述具体缺陷，而不是数据或环境问题（同一环境下最终实现 100/100 通过，且 ASan 无报告）。
