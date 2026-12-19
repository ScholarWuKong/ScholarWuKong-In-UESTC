# -*- coding: utf-8 -*-
"""生成 32 个静态自测用例（.in / .out）及用例清单 CSV。

每个用例的输入正文与期望输出均显式写在本文件中；输入首行 n 由正文行数自动
计算，避免手写条数出错。期望输出是对照题目规则手工推导的，不依赖被测程序回填。
"""
from __future__ import annotations

import csv
from pathlib import Path

LAB_ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = LAB_ROOT / "验证_verification" / "测试用例_test-cases"
MANIFEST = CASES_DIR / "用例清单_manifest.csv"


def case(cid, category, title, body, expected, eol="\n"):
    body = body.strip("\n")
    lines = [ln for ln in body.splitlines() if ln.strip() != ""]
    inp = ("%d\n" % len(lines) + ("\n".join(lines) + "\n" if lines else ""))
    if eol != "\n":
        inp = inp.replace("\n", eol)
    expected = expected.strip("\n")
    if expected:
        expected += "\n"
    return {"id": cid, "category": category, "title": title,
            "input": inp, "expected": expected, "eol": eol}


CASES = [
    case("01_const_basic", "常量传播", "常量传播与常量折叠、死代码删除的基本联动",
         """
a = 10
b = a + 5
print b
""", "print 15"),

    case("02_const_kill_and_copy", "常量失效/拷贝", "源变量重赋值使常量失效；重赋值后形成的新拷贝仍可传播",
         """
a = 10
b = a + 1
a = x
c = a + 1
print b
print c
""", """
c = x + 1
print 11
print c
"""),

    case("03_const_use_before_def", "前向/后向", "使用在定义之前不得后向传播；死定义随后被删除",
         """
print a
a = 7
b = a + 1
a = 9
print b
""", """
print a
print 8
"""),

    case("04_const_signed_copy", "带符号常量", "负数常量、正负号相邻写法、常量经拷贝传播",
         """
a = -5
b = a
c = b + -3
print c
print a
""", """
print -8
print -5
"""),

    case("05_copy_chain", "链式拷贝", "多级链式拷贝一次性解析到根变量",
         """
a = b
c = a
d = c
e = d
print e
""", "print b"),

    case("06_copy_src_redefined", "拷贝失效/覆盖定义", "拷贝源被重赋值后失效，但旧值经另一变量仍活；死赋值删除后二次传播",
         """
a = b
c = a + 1
b = 5
d = a + 1
print c
print d
""", """
c = b + 1
d = b + 1
print c
print d
"""),

    case("07_copy_target_redefined", "拷贝目标重定义", "拷贝目标 a 被重赋值后旧拷贝失效，print 分别取不同源",
         """
a = b
print a
a = c
print a
""", """
print b
print c
"""),

    case("08_copy_revive_after_dce", "迭代/DCE 后再生", "重赋值 b=c+1 被 DCE 删除后，拷贝 a=b、c=b 重新生效，需多轮迭代",
         """
a = b
c = a
b = c + 1
print a
print c
""", """
print b
print b
"""),

    case("09_const_copy_mix", "常量+拷贝+链式", "常量经拷贝赋值传播、折叠、代数化简的跨轮联动",
         """
a = 4
b = a
c = b * 2
d = c + 0
e = d - 8
print e
print b
""", """
print 0
print 4
"""),

    case("10_dce_overwrite", "覆盖赋值/死代码", "a 的旧定义被覆盖；新定义折叠后删除；仅保留真正需要的定义",
         """
a = x + y
b = a * 2
a = 5
c = a + 1
print b
print c
""", """
a = x + y
b = a * 2
print b
print 6
"""),

    case("11_dce_cascade", "死代码级联", "仅被死指令使用的定义也应级联删除；print 保留",
         """
a = x + y
b = a * 2
c = b - 3
print z
""", "print z"),

    case("12_algebra_zero_kills_dep", "代数化简/乘零", "a*0 与 0*a 化为 0，从而消除对 a 的依赖并让 a=x+y 变成死代码",
         """
a = x + y
b = a * 0
c = b + 7
d = 0 * a
print c
print d
""", """
print 7
print 0
"""),

    case("13_algebra_rules_and_nonrules", "代数化简全规则", "全部加法/减法/乘法/除法规则；0-y 与 0/y 必须保留",
         """
t1 = a + 0
t2 = 0 + a
t3 = a - 0
t4 = a * 1
t5 = 1 * a
t6 = a / 1
t7 = a * 0
t8 = 0 * a
t9 = 0 - a
t10 = 0 / a
print t1
print t2
print t3
print t4
print t5
print t6
print t7
print t8
print t9
print t10
""", """
t9 = 0 - a
t10 = 0 / a
print a
print a
print a
print a
print a
print a
print 0
print 0
print t9
print t10
"""),

    case("14_algebra_self_identity", "x=x 边界", "x+0、x*1 化成 x=x 后，若 x 仍活跃则题目未授权删除，应保留",
         """
x = x + 0
y = y * 1
print x
print y
""", """
x = x
y = y
print x
print y
"""),

    case("15_self_assign_dead", "x=x 边界", "x=x 本身不主动删除；但 x 不再被使用时按死代码删除",
         """
a = x
a = a
print y
""", "print y"),

    case("16_self_assign_live_mixed", "x=x 边界", "a+0 化成 a=a；a 仍被 print 使用，故自赋值保留（保守策略）",
         """
a = x + 1
a = a + 0
print a
""", """
a = x + 1
a = a
print a
"""),

    case("17_all_dead_keep_print_const", "print 保留/全死代码", "所有赋值均死，但 print 常量必须保留",
         """
a = 1
b = a + 2
c = b * 3
d = c - 4
print 9
""", "print 9"),

    case("18_prints_literals_identifiers", "输出格式/字面量", "仅 print：0、普通变量、INT_MIN/INT_MAX、下划线开头变量均原样保留",
         """
print 0
print a
print -2147483648
print 2147483647
print _x1
""", """
print 0
print a
print -2147483648
print 2147483647
print _x1
"""),

    case("19_constant_format_canonicalize", "常量规范化", "带 + 号与 -0 的十进制字面量按数值规范化输出（+5→5，-0→0）",
         """
a = +5
b = -0
print a
print b
""", """
print 5
print 0
"""),

    case("20_int_bounds", "32 位边界", "INT_MIN、INT_MAX 附近常量折叠与除法、乘法边界",
         """
a = -2147483648
b = a / 2
c = 46340 * 46340
d = -2147483648 + 1
print b
print c
print d
""", """
print -1073741824
print 2147395600
print -2147483647
"""),

    case("21_div_negative_trunc", "负数除法", "有符号除法向零截断：-7/2=-3，7/-2=-3，-7/-2=3，1/-2=0，-1/2=0",
         """
a = -7 / 2
b = 7 / -2
c = -7 / -2
d = 1 / -2
e = -1 / 2
print a
print b
print c
print d
print e
""", """
print -3
print -3
print 3
print 0
print 0
"""),

    case("22_zero_fold_vs_algebra", "0-y/0/y 边界", "两边常量时 0/5、0-5 正常折叠；一边为变量时 0/y、0-y 不化简",
         """
t = 0 / 5
u = 0 / y
v = 0 - 5
w = 0 - y
print t
print u
print v
print w
""", """
u = 0 / y
w = 0 - y
print 0
print u
print -5
print w
"""),

    case("23_multiround_chain", "多轮迭代", "常量折叠→代数→DCE→再传播，共 5 个有效轮次收敛",
         """
a = 2
b = 3
c = a + b
d = c * 1
e = d + 0
f = e * 0
g = f + 7
h = 0 - g
i = h / 1
print i
""", "print -7"),

    case("24_copy_survives_root_kill", "拷贝失效/压平根", "a=b,c=a 后重定义 a：c 的根 b 仍稳定；e=a+c 应化成 d+b",
         """
a = b
c = a
a = d
e = a + c
print e
""", """
e = d + b
print e
"""),

    case("25_print_before_redef", "print 位置/覆盖", "先 print 旧 a，随后 a=1、a=2；旧定义均为死代码，首条 print 保留",
         """
print a
a = 1
a = 2
print a
""", """
print a
print 2
"""),

    case("26_copy_then_overwrite_print", "拷贝/重赋值", "同一变量两次拷贝后重赋值，两次 print 分别传播到不同源",
         """
a = x
print a
a = y
print a
""", """
print x
print y
"""),

    case("27_copy_through_binary_root", "拷贝+二元表达式", "c=a*2、d=c 后 a 被重赋值；e=d+1 经 c 传播到 b；DCE 删除旧拷贝",
         """
a = b
c = a * 2
d = c
a = 9
e = d + 1
print e
""", """
c = b * 2
e = c + 1
print e
"""),

    case("28_dce_self_use", "自引用死代码", "a=a+b 结果未被使用，删除时不把 a、b 计入活跃集，故 b 的依赖仍可简化",
         """
a = x
b = a + 1
a = a + b
print b
""", """
b = x + 1
print b
"""),

    case("29_overwrite_after_use", "覆盖/活跃区间", "print a 之后重定义 a=y；旧 a=x 仅服务第一次 print，两轮后化为 print x ...",
         """
a = x
print a
a = y
b = a + 1
print b
print a
""", """
print x
b = y + 1
print b
print y
"""),

    case("30_dce_only_uses_in_dead", "死指令中的使用", "仅出现在死指令中的使用不能使定义存活；整条依赖链删除",
         """
a = x + 1
b = a * 2
print z
c = b + a
""", "print z"),

    case("31_empty_program", "边界/空程序", "n=0 时应输出空文件（0 字节）",
         "", ""),

    case("32_compact_whitespace", "输入健壮性/规范化", "无空格、多个空格混合的合法输入也能解析，输出统一为单空格规范格式",
         """
a=1
b =a+ 2
print   b
""", "print 3"),

    case("33_crlf_line_endings", "输入健壮性/CRLF", "CRLF 行尾输入与 LF 输入结果一致",
         """
a = 1
b = a + 2
print b
""", "print 3", eol="\r\n"),
]


def main():
    CASES_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for c in CASES:
        in_path = CASES_DIR / ("selftest_%s.in" % c["id"])
        out_path = CASES_DIR / ("selftest_%s.out" % c["id"])
        in_path.write_bytes(c["input"].encode("utf-8"))
        out_path.write_bytes(c["expected"].encode("utf-8"))
        rows.append({
            "id": c["id"],
            "类别_category": c["category"],
            "说明_title": c["title"],
            "输入条数_n": str(len([x for x in c["input"].splitlines() if x.strip()]) - 1),
            "输入文件": in_path.name,
            "期望输出文件": out_path.name,
        })
    with MANIFEST.open("w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    print("wrote %d selftests to %s" % (len(rows), CASES_DIR))


if __name__ == "__main__":
    main()
