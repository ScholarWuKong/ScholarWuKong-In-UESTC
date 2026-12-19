#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验二 递归下降语法分析 —— 自建 harness 测试用例与运行器。

用法：
    python3 run_tests.py --driver /path/to/rd_driver_harness --result /path/to/result.txt

每个用例把源码通过 stdin 喂给 rd_driver_harness，比较其规范化 AST S 表达式；
expect_error=True 的用例要求驱动返回非零退出码（语法错误被拒绝）。
"""
import argparse
import difflib
import subprocess
import sys
from pathlib import Path

CASES = [
    # ---------------- 题面示例 / 整程序 ----------------
    dict(id="01_main_return3", title="题面示例 int main(){return 3;}", mode="program",
         source="int main(){return 3;}",
         expected="(BLOCK (RETURN (INT 3)))"),
    dict(id="02_main_decl", title="函数体内局部声明 + 赋值 + 浮点", mode="program",
         source="int main(){ int a; float x; a = 1; x = 1.5; return a; }",
         expected="(BLOCK (BIN = (REF a) (INT 1)) (BIN = (REF x) (FLOAT 1.5)) (RETURN (REF a)))"),
    dict(id="03_main_comments", title="整程序 + 行注释/块注释/空白", mode="program",
         source="int main(){ /* block comment */ return 3; // line comment\n}",
         expected="(BLOCK (RETURN (INT 3)))"),

    # ---------------- if / else / while ----------------
    dict(id="04_if_else", title="if/else 二分支", mode="stmt",
         source="if (a < b) c = 1; else c = 2;",
         expected="(IF (BIN < (REF a) (REF b)) (BIN = (REF c) (INT 1)) (BIN = (REF c) (INT 2)))"),
    dict(id="05_if_no_else", title="无 else 的 if（参考调试库用例）", mode="stmt",
         source="if(a+b<c) d = e+100;",
         expected="(IF (BIN < (BIN + (REF a) (REF b)) (REF c)) (BIN = (REF d) (BIN + (REF e) (INT 100))))"),
    dict(id="06_if_dangling_else", title="悬挂 else 就近匹配（参考调试库用例）", mode="stmt",
         source="if(a+b<100) if(a-b>10) d=e+100; else d=e-100;",
         expected="(IF (BIN < (BIN + (REF a) (REF b)) (INT 100)) (IF (BIN > (BIN - (REF a) (REF b)) (INT 10)) (BIN = (REF d) (BIN + (REF e) (INT 100))) (BIN = (REF d) (BIN - (REF e) (INT 100)))))"),
    dict(id="07_if_else_if", title="else if 链", mode="stmt",
         source="if (a) x = 1; else if (b) x = 2; else x = 3;",
         expected="(IF (REF a) (BIN = (REF x) (INT 1)) (IF (REF b) (BIN = (REF x) (INT 2)) (BIN = (REF x) (INT 3))))"),
    dict(id="08_while_assign", title="while + 赋值语句（参考调试库用例）", mode="stmt",
         source="while(a+b<c) d = e+100;",
         expected="(WHILE (BIN < (BIN + (REF a) (REF b)) (REF c)) (BIN = (REF d) (BIN + (REF e) (INT 100))))"),
    dict(id="09_while_block", title="while 块体 + 嵌套 if + break/continue", mode="stmt",
         source="while(i<10){ i=i+1; if(i==5) break; else continue; }",
         expected="(WHILE (BIN < (REF i) (INT 10)) (BLOCK (BIN = (REF i) (BIN + (REF i) (INT 1))) (IF (BIN == (REF i) (INT 5)) (BREAK) (CONTINUE))))"),
    dict(id="10_if_block_else", title="if/else 分支为代码块", mode="stmt",
         source="if (a) { b = 1; c = 2; } else { b = 3; }",
         expected="(IF (REF a) (BLOCK (BIN = (REF b) (INT 1)) (BIN = (REF c) (INT 2))) (BLOCK (BIN = (REF b) (INT 3))))"),
    dict(id="11_if_empty_body", title="if/else 的空语句分支", mode="stmt",
         source="if (a) ; else ;",
         expected="(IF (REF a) (NIL))"),
    dict(id="12_while_empty_body", title="while 的空语句循环体", mode="stmt",
         source="while (a) ;",
         expected="(WHILE (REF a) (NIL))"),

    # ---------------- 块 / break / continue / 空语句 ----------------
    dict(id="13_block_nested", title="嵌套代码块", mode="stmt",
         source="{ a=1; { b=2; c=3; } }",
         expected="(BLOCK (BIN = (REF a) (INT 1)) (BLOCK (BIN = (REF b) (INT 2)) (BIN = (REF c) (INT 3))))"),
    dict(id="14_block_break_continue", title="块内 break / continue", mode="stmt",
         source="{ break; continue; }",
         expected="(BLOCK (BREAK) (CONTINUE))"),
    dict(id="15_empty_stmt", title="空语句 ;（按参考约定返回 NULL）", mode="stmt",
         source=";",
         expected="(NIL)"),

    # ---------------- return / 赋值 / 数组下标 ----------------
    dict(id="16_return_expr", title="return 带表达式", mode="stmt",
         source="return a + b * 2;",
         expected="(RETURN (BIN + (REF a) (BIN * (REF b) (INT 2))))"),
    dict(id="17_return_empty", title="return; 无返回值", mode="stmt",
         source="return;",
         expected="(RETURN)"),
    dict(id="18_assignment_simple", title="简单赋值", mode="stmt",
         source="x = 42;",
         expected="(BIN = (REF x) (INT 42))"),
    dict(id="19_assignment_array", title="一维数组下标赋值", mode="stmt",
         source="a[i+1] = b[0];",
         expected="(BIN = (REF a (SUBS (BIN + (REF i) (INT 1)))) (REF b (SUBS (INT 0))))"),
    dict(id="20_array_multi_subscript", title="多维数组下标赋值", mode="stmt",
         source="a[i][j] = 1;",
         expected="(BIN = (REF a (SUBS (REF i) (REF j))) (INT 1))"),
    dict(id="21_array_read_expr", title="return 中的多维数组下标读取", mode="stmt",
         source="return a[i][j+1];",
         expected="(RETURN (REF a (SUBS (REF i) (BIN + (REF j) (INT 1)))))"),

    # ---------------- 一元 / 括号 / 浮点 ----------------
    dict(id="22_unary", title="一元 - 与 !", mode="stmt",
         source="x = -y + !z;",
         expected="(BIN = (REF x) (BIN + (UNARY - (REF y)) (UNARY ! (REF z))))"),
    dict(id="23_unary_chain", title="一元运算连用（- -a、+b）", mode="stmt",
         source="return - -a + +b;",
         expected="(RETURN (BIN + (UNARY - (UNARY - (REF a))) (UNARY + (REF b))))"),
    dict(id="24_paren", title="括号改变结合", mode="stmt",
         source="x = (a + b) * c;",
         expected="(BIN = (REF x) (BIN * (BIN + (REF a) (REF b)) (REF c)))"),
    dict(id="25_float_arith", title="浮点字面量与浮点算术", mode="stmt",
         source="x = 1.5 + 2.25;",
         expected="(BIN = (REF x) (BIN + (FLOAT 1.5) (FLOAT 2.25)))"),

    # ---------------- 函数调用 / 实参链表 ----------------
    dict(id="26_call_noargs", title="零实参函数调用语句", mode="stmt",
         source="foo();",
         expected="(CALL foo)"),
    dict(id="27_call_args", title="三实参函数调用（表达式实参）", mode="stmt",
         source="foo(a, b + 1, 3);",
         expected="(CALL foo (REF a) (BIN + (REF b) (INT 1)) (INT 3))"),
    dict(id="28_call_nested", title="嵌套函数调用作为实参", mode="stmt",
         source="return foo(a, bar(b, c));",
         expected="(RETURN (CALL foo (REF a) (CALL bar (REF b) (REF c))))"),
    dict(id="29_call_expr_arg", title="函数调用实参为算术表达式", mode="stmt",
         source="putint(a + b * c);",
         expected="(CALL putint (BIN + (REF a) (BIN * (REF b) (REF c))))"),
    dict(id="30_call_empty_args_return", title="return 中调用零实参函数", mode="stmt",
         source="return f();",
         expected="(RETURN (CALL f))"),
    dict(id="31_assign_call", title="赋值右值为函数调用（回溯消歧）", mode="stmt",
         source="a = f(x);",
         expected="(BIN = (REF a) (CALL f (REF x)))"),

    # ---------------- 关系 / 相等 / 逻辑 ----------------
    dict(id="32_rel_ops", title="关系运算符 <= 与算术优先级", mode="relexp",
         source="a + 1 <= b * 2",
         expected="(BIN <= (BIN + (REF a) (INT 1)) (BIN * (REF b) (INT 2)))"),
    dict(id="33_rel_chain", title="关系运算链（sysy.y 的 RelExp 右递归）", mode="relexp",
         source="a < b < c",
         expected="(BIN < (REF a) (BIN < (REF b) (REF c)))"),
    dict(id="34_arith_precedence", title="a+b*c-d（乘加优先级、AddExp 左结合）", mode="relexp",
         source="a+b*c-d",
         expected="(BIN - (BIN + (REF a) (BIN * (REF b) (REF c))) (REF d))"),
    dict(id="35_all_arith_ops", title="+ - * / % 全算术运算符（左结合）", mode="stmt",
         source="x = a + b - c * d / e % f;",
         expected="(BIN = (REF x) (BIN - (BIN + (REF a) (REF b)) (BIN % (BIN / (BIN * (REF c) (REF d)) (REF e)) (REF f))))"),
    dict(id="36_mul_chain", title="乘除链（MulExp 左结合）", mode="relexp",
         source="a * b / c",
         expected="(BIN / (BIN * (REF a) (REF b)) (REF c))"),
    dict(id="37_logical_cond", title="条件中的 && / || / >= 优先级", mode="stmt",
         source="if (a < b && c >= d || e) x = 1;",
         expected="(IF (BIN || (BIN && (BIN < (REF a) (REF b)) (BIN >= (REF c) (REF d))) (REF e)) (BIN = (REF x) (INT 1)))"),
    dict(id="38_eq_logic", title="条件中的 == / != / &&", mode="stmt",
         source="if (a == b && c != d) x = 1;",
         expected="(IF (BIN && (BIN == (REF a) (REF b)) (BIN != (REF c) (REF d))) (BIN = (REF x) (INT 1)))"),

    # ---------------- 直接调用 rd_call_paras ----------------
    dict(id="39_callparas_single", title="CallParams: 单个算术表达式", mode="callparas",
         source="a + 1000",
         expected="(ARGS (BIN + (REF a) (INT 1000)))"),
    dict(id="40_callparas_two_simple", title="CallParams: 两个变量实参 func(a,b)", mode="callparas",
         source="a, b",
         expected="(ARGS (REF a) (REF b))"),
    dict(id="41_callparas_multi_expr", title="CallParams: 三个含优先级实参", mode="callparas",
         source="a, b + c * 2, -d",
         expected="(ARGS (REF a) (BIN + (REF b) (BIN * (REF c) (INT 2))) (UNARY - (REF d)))"),

    # ---------------- 非法输入：应被拒绝 ----------------
    dict(id="E01_missing_rparen", title="if 条件缺少右括号", mode="stmt",
         source="if(a < b c = 1;", expect_error=True),
    dict(id="E02_missing_semicolon", title="return 缺分号", mode="stmt",
         source="return 1", expect_error=True),
    dict(id="E03_bad_rhs", title="赋值右值为空", mode="stmt",
         source="a = ;", expect_error=True),
    dict(id="E04_bad_call_args", title="实参列表尾随逗号", mode="stmt",
         source="foo(a, );", expect_error=True),
    dict(id="E05_unclosed_paren", title="括号表达式缺少右括号", mode="stmt",
         source="x = (a + b;", expect_error=True),
    dict(id="E06_dangling_operator", title="运算符后缺少操作数", mode="stmt",
         source="a * ;", expect_error=True),
    dict(id="E07_trailing_tokens", title="语句后有多余记号", mode="stmt",
         source="a = 1; b", expect_error=True),
    dict(id="E08_bad_else", title="孤立 else", mode="stmt",
         source="else x = 1;", expect_error=True),
    dict(id="E09_missing_cond", title="if 条件为空", mode="stmt",
         source="if () x = 1;", expect_error=True),
    dict(id="E10_unclosed_array", title="数组下标缺少右方括号", mode="stmt",
         source="a[0 = 1;", expect_error=True),
    dict(id="E11_missing_while_body", title="while 缺少循环体", mode="stmt",
         source="while (a < b)", expect_error=True),
    dict(id="E12_empty_input", title="空输入", mode="stmt",
         source="", expect_error=True),
    dict(id="E13_assign_rel", title="赋值 RHS 使用关系表达式（Exp 只到 AddExp）", mode="stmt",
         source="x = a < b;", expect_error=True),
    dict(id="E14_missing_else_body", title="else 后缺少语句", mode="stmt",
         source="if (a) x = 1; else", expect_error=True),
    dict(id="E15_call_missing_rparen", title="函数调用缺少右括号", mode="stmt",
         source="foo(a;", expect_error=True),
    dict(id="E16_return_rel", title="return 使用关系表达式（Exp 只到 AddExp）", mode="stmt",
         source="return a < b;", expect_error=True),
]


def run_case(driver, case):
    p = subprocess.run(
        [driver, "--mode", case["mode"]],
        input=case["source"].encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    out = p.stdout.decode("utf-8", "replace").strip()
    err = p.stderr.decode("utf-8", "replace").strip()
    expect_error = case.get("expect_error", False)
    if expect_error:
        ok = p.returncode != 0
        detail = "" if ok else "expected non-zero exit but got 0, stdout=%r" % out
    else:
        ok = p.returncode == 0 and out == case["expected"].strip()
        if ok:
            detail = ""
        elif p.returncode != 0:
            detail = "exit=%d stderr=%s" % (p.returncode, err)
        else:
            detail = "\n".join(difflib.unified_diff(
                [case["expected"].strip()], [out],
                fromfile="expected", tofile="actual", lineterm=""))
    return ok, out, err, detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", required=True)
    ap.add_argument("--result", default=None)
    args = ap.parse_args()

    lines = []
    passed = 0
    failed = 0
    valid_total = 0
    valid_pass = 0
    invalid_total = 0
    invalid_pass = 0
    lines.append("实验二 递归下降语法分析 —— 自建 harness 测试结果")
    lines.append("=" * 78)
    for case in CASES:
        ok, out, err, detail = run_case(args.driver, case)
        is_err = case.get("expect_error", False)
        if is_err:
            invalid_total += 1
            if ok:
                invalid_pass += 1
        else:
            valid_total += 1
            if ok:
                valid_pass += 1
        if ok:
            passed += 1
            lines.append("[PASS] %-28s %s" % (case["id"], case["title"]))
            if not is_err:
                lines.append("       AST: %s" % out)
            else:
                lines.append("       已按预期拒绝: %s" % (err or "exit != 0"))
        else:
            failed += 1
            lines.append("[FAIL] %-28s %s" % (case["id"], case["title"]))
            lines.append("       source: %r" % case["source"])
            lines.append("       " + detail.replace("\n", "\n       "))
    total = len(CASES)
    lines.append("=" * 78)
    lines.append("合计: %d/%d 通过（合法用例 %d/%d，非法用例 %d/%d）"
                 % (passed, total, valid_pass, valid_total, invalid_pass, invalid_total))
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    if args.result:
        Path(args.result).write_text(text, encoding="utf-8")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
