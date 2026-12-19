# -*- coding: utf-8 -*-
"""独立于 C 实现的 Python 参考模型（用于差分验证）。

本文件包含：
  * 三地址码的行解析 / 规范化输出；
  * 与 C 程序同语义的五阶段优化器（字典/集合实现，便于对照检查）；
  * 一个按 C 语义（整数除法向零截断）执行三地址码的小解释器；
  * 随机合法三地址码生成器（用于随机差分与语义等价性测试）。

仅依赖 Python 标准库。约定：print 的结果以整数列表返回。
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 数据模型
# ---------------------------------------------------------------------------

@dataclass
class Operand:
    is_const: bool
    value: int = 0
    var: str = ""

    @staticmethod
    def const(v: int) -> "Operand":
        return Operand(True, int(v), "")

    @staticmethod
    def variable(name: str) -> "Operand":
        return Operand(False, 0, name)


@dataclass
class Instr:
    kind: str                 # 'assign' | 'binary' | 'print'
    res: str = ""             # print 时为空串
    a1: Operand = field(default_factory=lambda: Operand.const(0))
    a2: Operand = field(default_factory=lambda: Operand.const(0))
    op: str = ""
    deleted: bool = False

    def clone(self) -> "Instr":
        return Instr(
            self.kind, self.res,
            Operand(self.a1.is_const, self.a1.value, self.a1.var),
            Operand(self.a2.is_const, self.a2.value, self.a2.var),
            self.op, self.deleted,
        )


_LEFT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_INT = re.compile(r"[+-]?\d+")


class ParseError(ValueError):
    pass


def _parse_operand(s: str, i: int) -> Tuple[Operand, int]:
    n = len(s)
    while i < n and s[i] in " \t\r":
        i += 1
    if i >= n:
        raise ParseError("缺少操作数")
    if s[i] in "+-" or s[i].isdigit():
        j = i
        sign = 1
        if s[j] == "+":
            j += 1
        elif s[j] == "-":
            sign = -1
            j += 1
        while j < n and s[j] in " \t\r":
            j += 1
        k = j
        while k < n and s[k].isdigit():
            k += 1
        if k == j:
            raise ParseError("常量缺少数字: %r" % s)
        return Operand.const(sign * int(s[j:k])), k
    m = _LEFT.match(s, i)
    if not m:
        raise ParseError("无法解析操作数: %r" % s[i:])
    return Operand.variable(m.group(0)), m.end()


def _finish_line(s: str, i: int) -> None:
    while i < len(s) and s[i] in " \t\r":
        i += 1
    if i != len(s):
        raise ParseError("指令末尾有多余字符: %r" % s[i:])


def parse_instruction(line: str) -> Instr:
    s = line.rstrip("\n")
    i = 0
    while i < len(s) and s[i] in " \t\r":
        i += 1
    m = _LEFT.match(s, i)
    if not m:
        raise ParseError("无法解析指令: %r" % line)
    word = m.group(0)
    i = m.end()
    j = i
    while j < len(s) and s[j] in " \t\r":
        j += 1

    # 与 C 程序一致：print 仅在其后不是 '=' 时按输出指令处理。
    if word == "print" and not (j < len(s) and s[j] == "="):
        opnd, i = _parse_operand(s, j)
        _finish_line(s, i)
        return Instr("print", "", opnd, Operand.const(0), "")

    if j >= len(s) or s[j] != "=":
        raise ParseError("赋值语句缺少 '=': %r" % line)
    lhs = word
    a1, i = _parse_operand(s, j + 1)
    while i < len(s) and s[i] in " \t\r":
        i += 1
    if i < len(s) and s[i] in "+-*/":
        op = s[i]
        a2, i = _parse_operand(s, i + 1)
        _finish_line(s, i)
        return Instr("binary", lhs, a1, a2, op)
    _finish_line(s, i)
    return Instr("assign", lhs, a1, Operand.const(0), "")


def parse_program(text: str) -> List[Instr]:
    """解析带首行 n 的输入。"""
    lines = text.splitlines()
    k = 0
    while k < len(lines) and lines[k].strip() == "":
        k += 1
    if k >= len(lines):
        raise ParseError("空输入（缺少 n）")
    try:
        count = int(lines[k].strip())
    except ValueError as exc:
        raise ParseError("第一行不是整数 n") from exc
    k += 1
    out: List[Instr] = []
    for line in lines[k:]:
        if line.strip() == "":
            continue
        out.append(parse_instruction(line))
        if len(out) == count:
            break
    if len(out) != count:
        raise ParseError("实际指令数 %d 与 n=%d 不符" % (len(out), count))
    return out


def parse_output(text: str) -> List[Instr]:
    """解析不带 n 的输出（每行一条指令）。"""
    out: List[Instr] = []
    for line in text.splitlines():
        if line.strip() == "":
            continue
        out.append(parse_instruction(line))
    return out


def format_operand(o: Operand) -> str:
    return str(o.value) if o.is_const else o.var


def format_instr(ins: Instr) -> str:
    if ins.kind == "assign":
        return "%s = %s" % (ins.res, format_operand(ins.a1))
    if ins.kind == "binary":
        return "%s = %s %s %s" % (ins.res, format_operand(ins.a1), ins.op, format_operand(ins.a2))
    if ins.kind == "print":
        return "print %s" % format_operand(ins.a1)
    raise ValueError(ins.kind)


def format_program(instrs: List[Instr]) -> str:
    lines = [format_instr(ins) for ins in instrs if not ins.deleted]
    return "".join(line + "\n" for line in lines)


def with_count(text: str) -> str:
    """给“无 n 的输出”补上首行条数，便于再次喂给优化器做幂等性检查。"""
    lines = [ln for ln in text.splitlines() if ln.strip() != ""]
    return "%d\n%s" % (len(lines), "".join(ln + "\n" for ln in lines))


# ---------------------------------------------------------------------------
# 五阶段优化（逐轮；与 C 程序保持同一语义，但用最直白的字典/集合实现）
# ---------------------------------------------------------------------------

def _op_const(o: Operand, v: int) -> bool:
    return o.is_const and o.value == v


def pass_const_prop(code: List[Instr]) -> int:
    constants: Dict[str, int] = {}
    changed = 0
    for ins in code:
        if ins.deleted:
            continue
        if ins.kind == "print":
            if not ins.a1.is_const and ins.a1.var in constants:
                ins.a1 = Operand.const(constants[ins.a1.var])
                changed += 1
            continue
        if ins.kind == "assign":
            if not ins.a1.is_const and ins.a1.var in constants:
                ins.a1 = Operand.const(constants[ins.a1.var])
                changed += 1
            if ins.a1.is_const:
                constants[ins.res] = ins.a1.value
            else:
                constants.pop(ins.res, None)
            continue
        # binary
        for which in ("a1", "a2"):
            o: Operand = getattr(ins, which)
            if not o.is_const and o.var in constants:
                setattr(ins, which, Operand.const(constants[o.var]))
                changed += 1
        constants.pop(ins.res, None)  # 结果留给常量折叠
    return changed


def pass_copy_prop(code: List[Instr]) -> int:
    # src[v] = root；保持所有 source 为根（不出现 source 本身还有 source）。
    src: Dict[str, str] = {}
    changed = 0

    def resolve(v: str) -> str:
        return src.get(v, v)

    def kill(x: str) -> None:
        for v in [v for v, r in src.items() if v == x or r == x]:
            del src[v]

    for ins in code:
        if ins.deleted:
            continue
        if ins.kind == "print":
            if not ins.a1.is_const:
                r = resolve(ins.a1.var)
                if r != ins.a1.var:
                    ins.a1.var = r
                    changed += 1
            continue
        if ins.kind == "assign":
            x = ins.res
            if not ins.a1.is_const:
                r = resolve(ins.a1.var)
                if r != ins.a1.var:
                    ins.a1.var = r
                    changed += 1
                kill(x)
                if r != x:
                    src[x] = r
            else:
                kill(x)
            continue
        # binary：先解析使用，再杀死 x 相关事实
        for which in ("a1", "a2"):
            o = getattr(ins, which)
            if not o.is_const:
                r = resolve(o.var)
                if r != o.var:
                    setattr(ins, which, Operand.variable(r))
                    changed += 1
        kill(ins.res)
    return changed


def _trunc_div(a: int, b: int) -> int:
    if b == 0:
        raise ZeroDivisionError("三地址码中出现了除以 0")
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q


def _eval_op(op: str, a: int, b: int) -> int:
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return _trunc_div(a, b)
    raise ValueError("未知运算符 %r" % op)


def pass_const_fold(code: List[Instr]) -> int:
    changed = 0
    for ins in code:
        if ins.deleted or ins.kind != "binary":
            continue
        if not (ins.a1.is_const and ins.a2.is_const):
            continue
        if ins.op == "/" and ins.a2.value == 0:
            continue
        v = _eval_op(ins.op, ins.a1.value, ins.a2.value)
        ins.kind = "assign"
        ins.a1 = Operand.const(v)
        ins.a2 = Operand.const(0)
        ins.op = ""
        changed += 1
    return changed


def pass_algebraic(code: List[Instr]) -> int:
    changed = 0
    for ins in code:
        if ins.deleted or ins.kind != "binary":
            continue
        rep: Optional[Operand] = None
        if ins.op == "+":
            if _op_const(ins.a2, 0):
                rep = ins.a1
            elif _op_const(ins.a1, 0):
                rep = ins.a2
        elif ins.op == "-":
            if _op_const(ins.a2, 0):   # 0 - y 不化简
                rep = ins.a1
        elif ins.op == "*":
            if _op_const(ins.a1, 0) or _op_const(ins.a2, 0):
                rep = Operand.const(0)
            elif _op_const(ins.a2, 1):
                rep = ins.a1
            elif _op_const(ins.a1, 1):
                rep = ins.a2
        elif ins.op == "/":
            if _op_const(ins.a2, 1):   # 0 / y 不化简
                rep = ins.a1
        if rep is not None:
            ins.kind = "assign"
            ins.a1 = Operand(rep.is_const, rep.value, rep.var)
            ins.a2 = Operand.const(0)
            ins.op = ""
            changed += 1
    return changed


def pass_dce(code: List[Instr]) -> int:
    live = set()
    changed = 0
    for ins in reversed(code):
        if ins.deleted:
            continue
        if ins.kind == "print":
            if not ins.a1.is_const:
                live.add(ins.a1.var)
            continue
        if ins.res not in live:
            ins.deleted = True
            changed += 1
            continue
        live.discard(ins.res)
        if not ins.a1.is_const:
            live.add(ins.a1.var)
        if ins.kind == "binary" and not ins.a2.is_const:
            live.add(ins.a2.var)
    return changed


def optimize(instrs: List[Instr], keep_trace: bool = False):
    """返回 (优化后的指令列表, 轮次信息)；不修改传入对象。"""
    code = [ins.clone() for ins in instrs]
    rounds = 0
    trace: List[dict] = []
    total_changes = 0
    while True:
        rounds += 1
        c1 = pass_const_prop(code)
        c2 = pass_copy_prop(code)
        c3 = pass_const_fold(code)
        c4 = pass_algebraic(code)
        c5 = pass_dce(code)
        total = c1 + c2 + c3 + c4 + c5
        total_changes += total
        trace.append({"round": rounds, "const_prop": c1, "copy_prop": c2,
                      "const_fold": c3, "algebraic": c4, "dce": c5,
                      "changed": total})
        if total == 0:
            break
    info = {"rounds_total": rounds, "rounds_effective": rounds - 1,
            "total_changes": total_changes, "trace": trace}
    if keep_trace:
        return code, info
    return code


def optimize_text(text: str, keep_trace: bool = False):
    return optimize(parse_program(text), keep_trace=keep_trace)


# ---------------------------------------------------------------------------
# 解释器（语义等价验证）
# ---------------------------------------------------------------------------

def execute(instrs: List[Instr], initial: Dict[str, int]) -> List[int]:
    """按 C 语言整数语义（除法向零截断）执行三地址码，返回 print 的值序列。

    initial 为“块入口处所有变量的初始值”。对未在 initial 中出现的变量，
    视为运行时输入，执行时报错，便于测试生成器确保覆盖。
    """
    env = dict(initial)
    prints: List[int] = []

    def value(o: Operand) -> int:
        if o.is_const:
            return o.value
        return env[o.var]

    for ins in instrs:
        if ins.deleted:
            continue
        if ins.kind == "print":
            prints.append(value(ins.a1))
        elif ins.kind == "assign":
            env[ins.res] = value(ins.a1)
        elif ins.kind == "binary":
            env[ins.res] = _eval_op(ins.op, value(ins.a1), value(ins.a2))
        else:
            raise ValueError(ins.kind)
    return prints


# ---------------------------------------------------------------------------
# 随机程序生成器
# ---------------------------------------------------------------------------

_GENERIC_VARS = ["a", "b", "c", "d"]
_TEMPS = ["t0", "t1", "t2", "t3", "t4", "t5", "t6", "t7"]
_NONZERO_CONSTS = [-3, -2, -1, 1, 2, 3, 4, 5]
_GENERAL_CONSTS = [-5, -3, -2, -1, 0, 0, 1, 1, 2, 3, 4, 5, 7, 8]


def generate_random(seed: int, n_min: int = 8, n_max: int = 30,
                    exact_n: Optional[int] = None) -> str:
    """生成一个语法合法、不会除以 0 的随机三地址码程序（含首行 n）。

    exact_n 不为 None 时，先生成确定条数的 print，再补足其余操作，使总条数
    恰为 exact_n（用于 3000 行压力用例）。
    """
    rng = random.Random(seed)
    variables = _GENERIC_VARS + _TEMPS
    n_prints = rng.randint(1, 4) if exact_n is not None else None
    n_ops = (exact_n - n_prints) if exact_n is not None else rng.randint(n_min, n_max)
    n_prints = n_prints if n_prints is not None else rng.randint(1, 4)
    lines: List[str] = []

    def operand(allow_const: bool = True) -> str:
        if allow_const and rng.random() < 0.42:
            return str(rng.choice(_GENERAL_CONSTS))
        return rng.choice(variables)

    for _ in range(n_ops):
        r = rng.random()
        if r < 0.27:
            # 简单赋值 / 拷贝 / 自赋值
            x = rng.choice(variables)
            y = operand()
            lines.append("%s = %s" % (x, y))
        elif r < 0.34:
            # 自赋值或自增零，专门覆盖 x=x 与 x=x+0 路径
            x = rng.choice(variables)
            if rng.random() < 0.5:
                lines.append("%s = %s" % (x, x))
            else:
                lines.append("%s = %s + 0" % (x, x))
        elif r < 0.48:
            # 常量赋值（含覆盖）
            x = rng.choice(variables)
            lines.append("%s = %d" % (x, rng.choice(_GENERAL_CONSTS)))
        else:
            x = rng.choice(variables)
            op = rng.choice(["+", "-", "*", "/", "+", "-", "*"])
            if op == "/":
                # 除数用非零字面常量，保证随机程序不会除零
                left = operand()
                right = str(rng.choice(_NONZERO_CONSTS))
                lines.append("%s = %s / %s" % (x, left, right))
            else:
                left = operand()
                right = operand()
                lines.append("%s = %s %s %s" % (x, left, op, right))

    # 插入 1~4 条 print；既可能打印变量也可能打印常量
    for _ in range(n_prints):
        pos = rng.randint(0, len(lines))
        text = str(rng.choice(_GENERAL_CONSTS)) if rng.random() < 0.2 else rng.choice(variables)
        lines.insert(pos, "print %s" % text)

    return "%d\n%s\n" % (len(lines), "\n".join(lines))


def all_variable_names(instrs: List[Instr]) -> List[str]:
    names = set()
    for ins in instrs:
        if ins.res:
            names.add(ins.res)
        for o in (ins.a1, ins.a2):
            if not o.is_const and o.var:
                names.add(o.var)
    return sorted(names)


def initial_values(names: List[str], seed: int) -> Dict[str, int]:
    """确定性的非零小整数初值（避免任何潜在的除以 0）。"""
    rng = random.Random(seed)
    pool = [-9, -7, -5, -3, -2, -1, 1, 2, 3, 5, 7, 9]
    return {name: rng.choice(pool) for name in names}


if __name__ == "__main__":
    import sys

    text = sys.stdin.read() if not sys.argv[1:] else open(sys.argv[1], encoding="utf-8").read()
    result, info = optimize_text(text, keep_trace=True)
    sys.stdout.write(format_program(result))
    sys.stderr.write("model info: %r\n" % info)
