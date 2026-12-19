# 初始版本前置缺陷复核

| 项 | 实际结果 |
| --- | --- |
| A 初始 Makefile | exit=0；calc 生成=True；/evecode/include 存在=False；/evecode/libs 存在=False；stderr 末尾：`make: warning:  Clock skew detected.  Your build may be incomplete.` |
| B 初始 SINGLE_COMMENT 规则 | flex exit=1；`lrlex.l:110: missing quote lrlex.l:111: unrecognized rule` |
| C 空白规则不含 \r + CRLF 输入 | make exit=0；calc 生成=True；原始测试数据为 CRLF=True；LF 输入 exit=0；CRLF 输入 exit=1；CRLF stdout 空=True；stderr=`Lexical error at line 2  : Unrecognized character 0x0D   Lexical error at line 3  : Unrecognized character 0x0D   Lexical error at line 4  : Unrecognized character 0x0D   Lexical e` |

