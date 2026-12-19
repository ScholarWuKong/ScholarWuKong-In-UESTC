/*
 * 实验五  三地址码基本块优化器（tac_optimizer）—— 学习注释版
 * 说明：本文件与同目录的 `tac_optimizer.c` 代码相同，仅保留详细注释；
 *       iCoding 提交用无注释的 `tac_optimizer.c`，本文件用于阅读学习。
 * ---------------------------------------------------------------------------
 * 输入：stdin。第一行为指令条数 n，随后 n 行三地址码，每行只可能是
 *         x = y op z      (op ∈ {+, -, *, /})
 *         x = y
 *         print x
 * 输出：stdout。按题目规定顺序反复优化至不再变化后的三地址码（不输出 n）。
 *
 * 每一轮严格按以下顺序执行（每一步只做一遍前向 / 后向扫描）：
 *         常量传播 -> 拷贝传播 -> 常量折叠 -> 代数化简 -> 死代码删除
 * 若本轮任意一步改动了代码，则进入下一轮；否则停止。
 *
 * 设计要点：
 *   1. 操作数显式区分为“常量”与“变量”，变量统一驻留（intern）为整数 id，
 *      因此不限制变量名长度与实际变量个数；常量使用 64 位有符号整数保存，
 *      足以容纳题目保证的 32 位有符号整数运算范围。
 *   2. 常量传播：前向维护“变量 -> 当前确定常量”表；赋值/运算的目标被重定义
 *      时立即覆盖或清除旧常量；print 的操作数同样参与传播（公开样例 opt.12、
 *      opt.18 表明 print 的变量会被替换为常量）。
 *   3. 拷贝传播：前向维护“变量 -> 等值根变量”表，并把所有拷贝事实压平到根
 *      （a=b, c=a 后记录 c->b）。遇到对 x 的赋值时，先按旧状态替换右部使用，
 *      再删除所有“以 x 为目标”与“以 x 为根”的拷贝事实，最后视右部是否为
 *      单个变量登记新事实。使用根变量的依赖链表，使失效操作均摊 O(1)。
 *   4. 常量折叠、代数化简只按题目列出的规则改写，不额外引入“x=x 删除”、
 *      “x-x=0”、“x/x=1”等未规定的变换。
 *   5. 死代码删除使用标准活跃变量分析（从后向前）：删除“定义在之后未被使用”
 *      的指令；删除时不把右部变量计入活跃集，从而一次后向扫描即可覆盖级联
 *      死代码与覆盖赋值。print 永远保留。
 *
 * 编译：gcc -O2 -std=c11 -Wall -Wextra -Wpedantic tac_optimizer.c -o tac_optimizer
 * 运行：./tac_optimizer < input.txt
 * 调试：./tac_optimizer --trace < input.txt   （逐轮统计写到 stderr，不影响 stdout）
 */

#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

/* ------------------------------------------------------------------------- */
/* 基础数据结构                                                              */
/* ------------------------------------------------------------------------- */

typedef enum {
    IR_ASSIGN = 0, /* x = y        */
    IR_BINARY = 1, /* x = y op z   */
    IR_PRINT  = 2  /* print x      */
} IRKind;

typedef struct {
    int is_const;      /* 1: 常量（value 有效）；0: 变量（var 有效） */
    long long value;   /* 常量值（十进制有符号整数） */
    int var;           /* 变量 id（驻留表中的下标） */
} Operand;

typedef struct {
    IRKind kind;
    int result;        /* 赋值/运算的目标变量 id；print 为 -1 */
    Operand a1;        /* 右部第一操作数；print 的被打印操作数 */
    Operand a2;        /* 右部第二操作数（仅 IR_BINARY 有效） */
    char op;           /* '+', '-', '*', '/'（仅 IR_BINARY 有效） */
    int deleted;       /* 1 表示已被死代码删除，不参与后续优化与输出 */
} Instruction;

static Instruction *code = NULL;
static int n = 0;                  /* 输入指令条数 */
static char **var_names = NULL;    /* 变量 id -> 名字（malloc 字符串） */
static int nvars = 0;
static int var_cap = 0;

/* 变量名驻留用的开放寻址哈希表：槽中保存 id + 1，0 表示空。 */
static int *hash_slots = NULL;
static size_t hash_cap = 0;

static int trace_enabled = 0;

/* ------------------------------------------------------------------------- */
/* 内存与错误处理                                                            */
/* ------------------------------------------------------------------------- */

static void fatal(const char *msg) {
    fprintf(stderr, "tac_optimizer: %s\n", msg);
    exit(1);
}

static void *xmalloc(size_t size) {
    void *p = malloc(size ? size : 1);
    if (p == NULL) fatal("out of memory");
    return p;
}

static void *xcalloc(size_t count, size_t size) {
    void *p = calloc(count ? count : 1, size ? size : 1);
    if (p == NULL) fatal("out of memory");
    return p;
}

static void *xrealloc(void *ptr, size_t size) {
    void *p = realloc(ptr, size ? size : 1);
    if (p == NULL) fatal("out of memory");
    return p;
}

static char *xstrndup(const char *s, size_t len) {
    char *p = (char *)xmalloc(len + 1);
    memcpy(p, s, len);
    p[len] = '\0';
    return p;
}

/* ------------------------------------------------------------------------- */
/* 变量名驻留（intern）                                                       */
/* ------------------------------------------------------------------------- */

static size_t hash_bytes(const char *s, size_t len) {
    /* FNV-1a 64-bit */
    unsigned long long h = 1469598103934665603ULL;
    size_t i;
    for (i = 0; i < len; i++) {
        h ^= (unsigned char)s[i];
        h *= 1099511628211ULL;
    }
    return (size_t)h;
}

static void intern_grow(void) {
    size_t old_cap = hash_cap;
    int *old_slots = hash_slots;
    size_t new_cap = old_cap ? old_cap * 2 : 1024;
    size_t i;

    hash_slots = (int *)xcalloc(new_cap, sizeof(int));
    hash_cap = new_cap;
    for (i = 0; i < old_cap; i++) {
        int id = old_slots[i] - 1;
        if (old_slots[i] != 0) {
            size_t h = hash_bytes(var_names[id], strlen(var_names[id])) & (hash_cap - 1);
            while (hash_slots[h] != 0) h = (h + 1) & (hash_cap - 1);
            hash_slots[h] = id + 1;
        }
    }
    free(old_slots);
}

/* 返回 s[0..len) 对应变量 id；不存在则登记新变量。 */
static int intern_var(const char *s, size_t len) {
    size_t h, mask;

    if (hash_cap == 0 || (size_t)(nvars + 1) * 10 >= hash_cap * 7) intern_grow();
    mask = hash_cap - 1;
    h = hash_bytes(s, len) & mask;
    while (hash_slots[h] != 0) {
        int id = hash_slots[h] - 1;
        if (strlen(var_names[id]) == len && memcmp(var_names[id], s, len) == 0) return id;
        h = (h + 1) & mask;
    }

    if (nvars == var_cap) {
        var_cap = var_cap ? var_cap * 2 : 64;
        var_names = (char **)xrealloc(var_names, (size_t)var_cap * sizeof(char *));
    }
    var_names[nvars] = xstrndup(s, len);
    hash_slots[h] = nvars + 1;
    nvars++;
    return nvars - 1;
}

/* ------------------------------------------------------------------------- */
/* 输入解析                                                                  */
/* ------------------------------------------------------------------------- */

static char *read_all(FILE *fp, size_t *out_len) {
    size_t cap = 65536;
    size_t len = 0;
    char *buf = (char *)xmalloc(cap);
    size_t got;

    for (;;) {
        if (len + 1 >= cap) {
            cap *= 2;
            buf = (char *)xrealloc(buf, cap);
        }
        got = fread(buf + len, 1, cap - len - 1, fp);
        len += got;
        if (got == 0) break;
    }
    buf[len] = '\0';
    if (out_len) *out_len = len;
    return buf;
}

static void skip_inline(const char **pp) {
    /* 行内空白：空格、制表符、回车（兼容 CRLF 输入） */
    while (**pp == ' ' || **pp == '\t' || **pp == '\r') (*pp)++;
}

static void skip_ws(const char **pp) {
    while (**pp != '\0' && isspace((unsigned char)**pp)) (*pp)++;
}

static void parse_error(const char *msg) {
    fprintf(stderr, "tac_optimizer: 输入解析失败：%s\n", msg);
    exit(1);
}

static Operand make_const(long long v) {
    Operand o;
    o.is_const = 1;
    o.value = v;
    o.var = -1;
    return o;
}

static Operand make_var(int var) {
    Operand o;
    o.is_const = 0;
    o.value = 0;
    o.var = var;
    return o;
}

static int parse_identifier(const char **pp, const char **start, size_t *len) {
    const char *s = *pp;
    if (!(isalpha((unsigned char)*s) || *s == '_')) return 0;
    s++;
    while (isalnum((unsigned char)*s) || *s == '_') s++;
    *start = *pp;
    *len = (size_t)(s - *pp);
    *pp = s;
    return 1;
}

static int parse_number(const char **pp, Operand *out) {
    const char *s = *pp;
    int neg = 0;
    unsigned long long mag;
    char *end = NULL;
    long long v;

    if (*s == '+' || *s == '-') {
        neg = (*s == '-');
        s++;
        skip_inline(&s);
    }
    if (!isdigit((unsigned char)*s)) return 0;

    errno = 0;
    mag = strtoull(s, &end, 10);
    if (errno == ERANGE || end == s) parse_error("整数常量超出可表示范围");
    if (neg) {
        if (mag > (unsigned long long)LLONG_MAX + 1ULL) parse_error("整数常量超出可表示范围");
        if (mag == (unsigned long long)LLONG_MAX + 1ULL) v = LLONG_MIN;
        else v = -(long long)mag;
    } else {
        if (mag > (unsigned long long)LLONG_MAX) parse_error("整数常量超出可表示范围");
        v = (long long)mag;
    }
    *pp = end;
    *out = make_const(v);
    return 1;
}

static int parse_operand(const char **pp, Operand *out) {
    const char *s;
    size_t len;

    skip_inline(pp);
    s = *pp;
    if (*s == '+' || *s == '-' || isdigit((unsigned char)*s)) {
        return parse_number(pp, out);
    }
    if (isalpha((unsigned char)*s) || *s == '_') {
        if (!parse_identifier(pp, &s, &len)) return 0;
        *out = make_var(intern_var(s, len));
        return 1;
    }
    return 0;
}

static void finish_line(const char **pp) {
    skip_inline(pp);
    if (**pp == '\n') {
        (*pp)++;
    } else if (**pp != '\0') {
        parse_error("指令末尾存在多余字符");
    }
}

/* 解析一条指令，写入 out。p 指向指令首字符。 */
static void parse_instruction(const char **pp, Instruction *out) {
    const char *id_start = NULL;
    size_t id_len = 0;
    const char *s;

    memset(out, 0, sizeof(*out));
    out->result = -1;

    skip_inline(pp);
    if (!parse_identifier(pp, &id_start, &id_len)) parse_error("期望变量名或 print");
    skip_inline(pp);

    /* 关键字 print 只在“其后不是 =”时作为输出指令；允许存在名为 print 的变量。 */
    if (id_len == 5 && memcmp(id_start, "print", 5) == 0 && **pp != '=') {
        Operand o;
        if (!parse_operand(pp, &o)) parse_error("print 后缺少操作数");
        out->kind = IR_PRINT;
        out->result = -1;
        out->a1 = o;
        out->a2 = make_const(0);
        out->op = 0;
        finish_line(pp);
        return;
    }

    {
        int lhs = intern_var(id_start, id_len);
        Operand first;
        if (**pp != '=') parse_error("赋值语句缺少 '='");
        (*pp)++;
        if (!parse_operand(pp, &first)) parse_error("'=' 后缺少操作数");
        skip_inline(pp);
        s = *pp;
        if (*s == '+' || *s == '-' || *s == '*' || *s == '/') {
            char op = *s;
            Operand second;
            (*pp)++;
            if (!parse_operand(pp, &second)) parse_error("二元运算符后缺少操作数");
            out->kind = IR_BINARY;
            out->result = lhs;
            out->a1 = first;
            out->a2 = second;
            out->op = op;
        } else {
            out->kind = IR_ASSIGN;
            out->result = lhs;
            out->a1 = first;
            out->a2 = make_const(0);
            out->op = 0;
        }
        finish_line(pp);
    }
}

static void read_program(void) {
    char *buf;
    const char *p;
    char *end = NULL;
    long count;

    buf = read_all(stdin, NULL);
    p = buf;
    skip_ws(&p);
    errno = 0;
    count = strtol(p, &end, 10);
    if (end == p || errno == ERANGE) parse_error("第一行应为一个整数 n");
    if (count < 0 || count > 100000000L) parse_error("指令条数 n 不合法");
    p = end;

    n = (int)count;
    code = (Instruction *)xcalloc((size_t)(n > 0 ? n : 1), sizeof(Instruction));
    {
        int i;
        for (i = 0; i < n; i++) {
            skip_ws(&p);
            if (*p == '\0') parse_error("实际指令条数少于 n");
            parse_instruction(&p, &code[i]);
        }
    }
    skip_ws(&p);
    if (*p != '\0') parse_error("实际指令条数多于 n");
    free(buf);
}

/* ------------------------------------------------------------------------- */
/* 第 1 步：常量传播                                                          */
/* ------------------------------------------------------------------------- */
/*
 * 前向扫描，维护 var -> 当前确定常量。
 *   - 读到赋值 x = y：若 y 为变量且常量表中有值，则把 y 替换为常量；随后
 *     若右部已是常量，则 x 成为新的确定常量，否则清除 x 的旧常量。
 *   - 读到二元运算 x = y op z：先把当前已知为常量的操作数替换为常量；x 的
 *     结果留给本轮的“常量折叠”计算，因此这里把 x 置为未知（这正是严格按
 *     题目顺序执行的含义）。
 *   - 读到 print x：若 x 已知为常量则替换。
 * 返回值为本轮实际改写的操作数个数（用于 trace 与迭代判定）。
 */
static int pass_const_prop(void) {
    int nv = nvars > 0 ? nvars : 1;
    int *has = (int *)xcalloc((size_t)nv, sizeof(int));
    long long *val = (long long *)xcalloc((size_t)nv, sizeof(long long));
    int changed = 0;
    int i;

    for (i = 0; i < n; i++) {
        Instruction *in = &code[i];
        if (in->deleted) continue;

        if (in->kind == IR_PRINT) {
            if (!in->a1.is_const && has[in->a1.var]) {
                in->a1 = make_const(val[in->a1.var]);
                changed++;
            }
            continue;
        }

        if (in->kind == IR_ASSIGN) {
            if (!in->a1.is_const && has[in->a1.var]) {
                in->a1 = make_const(val[in->a1.var]);
                changed++;
            }
            if (in->a1.is_const) {
                has[in->result] = 1;
                val[in->result] = in->a1.value;
            } else {
                has[in->result] = 0;
            }
            continue;
        }

        /* IR_BINARY */
        if (!in->a1.is_const && has[in->a1.var]) {
            in->a1 = make_const(val[in->a1.var]);
            changed++;
        }
        if (!in->a2.is_const && has[in->a2.var]) {
            in->a2 = make_const(val[in->a2.var]);
            changed++;
        }
        has[in->result] = 0; /* 折叠之前，二元结果不登记进常量表 */
    }

    free(has);
    free(val);
    return changed;
}

/* ------------------------------------------------------------------------- */
/* 第 2 步：拷贝传播                                                          */
/* ------------------------------------------------------------------------- */
/*
 * 源码拷贝事实压平为“变量 -> 根变量”：
 *     src[v] = r  表示当前 v 与根 r 的值相同；根满足 src[r] = -1。
 * 同一根的所有成员用双向链表维护（head[r] / next[v] / prev[v]），
 * 这样“重定义 x 时让所有与 x 相关的拷贝事实失效”只需摘除 x 自身以及
 * 根为 x 的整张依赖表，均摊 O(1)，不必每次扫描全部变量。
 *
 * 处理顺序（对一条指令）：
 *   1) 用赋值前的旧状态把右部变量解析到根；
 *   2) 杀死所有以 x 为目标或以 x 为根的拷贝事实（x 将被重新赋值）；
 *   3) 若右部是单个变量（解析后为 r 且 r != x），登记新事实 x -> r。
 * 对 x = x：解析后若 x 原本是某个根的成员，会先把右部替换成该根；否则不变。
 * 题目没有规定“删除 x=x”，因此仍活跃的自赋值会保留到死代码阶段再判定。
 */
typedef struct {
    int *src;
    int *head;
    int *next;
    int *prev;
} CopyState;

static void cs_init(CopyState *cs, int nv) {
    int v;
    cs->src = (int *)xmalloc((size_t)nv * sizeof(int));
    cs->head = (int *)xmalloc((size_t)nv * sizeof(int));
    cs->next = (int *)xmalloc((size_t)nv * sizeof(int));
    cs->prev = (int *)xmalloc((size_t)nv * sizeof(int));
    for (v = 0; v < nv; v++) {
        cs->src[v] = -1;
        cs->head[v] = -1;
        cs->next[v] = -1;
        cs->prev[v] = -1;
    }
}

static void cs_free(CopyState *cs) {
    free(cs->src);
    free(cs->head);
    free(cs->next);
    free(cs->prev);
}

static int cs_resolve(const CopyState *cs, int v) {
    /* 不变量：src[v] 要么为 -1，要么直接是根（根 src 为 -1）。 */
    return cs->src[v] >= 0 ? cs->src[v] : v;
}

static void cs_unlink(CopyState *cs, int v) {
    int r = cs->src[v];
    int pv, nx;
    if (r < 0) return;
    pv = cs->prev[v];
    nx = cs->next[v];
    if (pv >= 0) cs->next[pv] = nx;
    else cs->head[r] = nx;
    if (nx >= 0) cs->prev[nx] = pv;
    cs->src[v] = -1;
    cs->prev[v] = -1;
    cs->next[v] = -1;
}

static void cs_kill(CopyState *cs, int x) {
    int v;
    cs_unlink(cs, x);
    v = cs->head[x];
    while (v >= 0) {
        int nx = cs->next[v];
        cs->src[v] = -1;
        cs->prev[v] = -1;
        cs->next[v] = -1;
        v = nx;
    }
    cs->head[x] = -1;
}

static void cs_add(CopyState *cs, int x, int root) {
    cs->src[x] = root;
    cs->prev[x] = -1;
    cs->next[x] = cs->head[root];
    if (cs->head[root] >= 0) cs->prev[cs->head[root]] = x;
    cs->head[root] = x;
}

static int pass_copy_prop(void) {
    int nv = nvars > 0 ? nvars : 1;
    CopyState cs;
    int changed = 0;
    int i;

    cs_init(&cs, nv);

    for (i = 0; i < n; i++) {
        Instruction *in = &code[i];
        if (in->deleted) continue;

        if (in->kind == IR_PRINT) {
            if (!in->a1.is_const) {
                int r = cs_resolve(&cs, in->a1.var);
                if (r != in->a1.var) {
                    in->a1.var = r;
                    changed++;
                }
            }
            continue;
        }

        if (in->kind == IR_ASSIGN) {
            int x = in->result;
            if (!in->a1.is_const) {
                int y = in->a1.var;
                int r = cs_resolve(&cs, y);
                if (r != y) {
                    in->a1.var = r;
                    changed++;
                }
                cs_kill(&cs, x);
                if (r != x) cs_add(&cs, x, r);
            } else {
                cs_kill(&cs, x);
            }
            continue;
        }

        /* IR_BINARY：先按旧状态解析右部两个使用，再使 x 相关事实失效。 */
        if (!in->a1.is_const) {
            int r = cs_resolve(&cs, in->a1.var);
            if (r != in->a1.var) {
                in->a1.var = r;
                changed++;
            }
        }
        if (!in->a2.is_const) {
            int r = cs_resolve(&cs, in->a2.var);
            if (r != in->a2.var) {
                in->a2.var = r;
                changed++;
            }
        }
        cs_kill(&cs, in->result);
    }

    cs_free(&cs);
    return changed;
}

/* ------------------------------------------------------------------------- */
/* 第 3 步：常量折叠                                                          */
/* ------------------------------------------------------------------------- */

static long long eval_binary(char op, long long a, long long b) {
    switch (op) {
        case '+': return a + b;
        case '-': return a - b;
        case '*': return a * b;
        case '/': return a / b; /* C99 起有符号整数除法向零截断 */
        default:  return 0;
    }
}

static int pass_const_fold(void) {
    int changed = 0;
    int i;

    for (i = 0; i < n; i++) {
        Instruction *in = &code[i];
        if (in->deleted || in->kind != IR_BINARY) continue;
        if (!in->a1.is_const || !in->a2.is_const) continue;

        /* 题目保证输入不会除以 0；这里仍做保护：若出现 0 除数则不折叠。 */
        if (in->op == '/' && in->a2.value == 0) continue;

        {
            long long v = eval_binary(in->op, in->a1.value, in->a2.value);
            in->kind = IR_ASSIGN;
            in->a1 = make_const(v);
            in->a2 = make_const(0);
            in->op = 0;
            changed++;
        }
    }
    return changed;
}

/* ------------------------------------------------------------------------- */
/* 第 4 步：代数化简                                                          */
/* ------------------------------------------------------------------------- */
/*
 * 只实现题目明确列出的规则：
 *     x = y + 0  -> x = y        x = 0 + y  -> x = y
 *     x = y - 0  -> x = y        （0 - y 不化简）
 *     x = y * 1  -> x = y        x = 1 * y  -> x = y
 *     x = y * 0  -> x = 0        x = 0 * y  -> x = 0
 *     x = y / 1  -> x = y        （0 / y 不化简；除零输入不存在）
 * 两边均为常量的情形已由上一阶段常量折叠处理；此处只匹配常量 0 / 1。
 */
static void to_assign(Instruction *in, Operand src) {
    in->kind = IR_ASSIGN;
    in->a1 = src;
    in->a2 = make_const(0);
    in->op = 0;
}

static int is_const_value(const Operand *o, long long v) {
    return o->is_const && o->value == v;
}

static int pass_algebraic(void) {
    int changed = 0;
    int i;

    for (i = 0; i < n; i++) {
        Instruction *in = &code[i];
        Operand replacement;
        int has_replacement = 0;

        if (in->deleted || in->kind != IR_BINARY) continue;

        switch (in->op) {
            case '+':
                if (is_const_value(&in->a2, 0)) {
                    replacement = in->a1;
                    has_replacement = 1;
                } else if (is_const_value(&in->a1, 0)) {
                    replacement = in->a2;
                    has_replacement = 1;
                }
                break;
            case '-':
                /* 仅 y - 0 -> y；0 - y 必须保留。 */
                if (is_const_value(&in->a2, 0)) {
                    replacement = in->a1;
                    has_replacement = 1;
                }
                break;
            case '*':
                if (is_const_value(&in->a1, 0) || is_const_value(&in->a2, 0)) {
                    replacement = make_const(0);
                    has_replacement = 1;
                } else if (is_const_value(&in->a2, 1)) {
                    replacement = in->a1;
                    has_replacement = 1;
                } else if (is_const_value(&in->a1, 1)) {
                    replacement = in->a2;
                    has_replacement = 1;
                }
                break;
            case '/':
                /* 仅 y / 1 -> y；0 / y 必须保留，且不做其他除法恒等变换。 */
                if (is_const_value(&in->a2, 1)) {
                    replacement = in->a1;
                    has_replacement = 1;
                }
                break;
            default:
                break;
        }

        if (has_replacement) {
            to_assign(in, replacement);
            changed++;
        }
    }
    return changed;
}

/* ------------------------------------------------------------------------- */
/* 第 5 步：死代码删除（后向活跃变量分析）                                     */
/* ------------------------------------------------------------------------- */
/*
 * 从后向前扫描。live[v] 表示变量 v 在当前指令之后是否仍会被读取。
 *   print x        : live[x] = 1（print 永不删除）。
 *   赋值/运算 x=...:
 *      若 x 不在 live 中：该定义的结果之后从未被使用，删除；且不把其右部
 *      操作数加入 live（这样级联死代码与“被覆盖的旧定义”都会被删掉）。
 *      否则：定义 x 杀死了 x 的旧活跃性，再将右部变量加入 live。
 * 一次后向扫描即可把当前代码中的全部死定义删干净；后续轮次会在常量/拷贝
 * 传播与化简改写代码后继续删除新产生的死代码。
 */
static int pass_dce(void) {
    int nv = nvars > 0 ? nvars : 1;
    unsigned char *live = (unsigned char *)xcalloc((size_t)nv, 1);
    int changed = 0;
    int i;

    for (i = n - 1; i >= 0; i--) {
        Instruction *in = &code[i];
        if (in->deleted) continue;

        if (in->kind == IR_PRINT) {
            if (!in->a1.is_const) live[in->a1.var] = 1;
            continue;
        }

        if (!live[in->result]) {
            in->deleted = 1;
            changed++;
            continue;
        }

        live[in->result] = 0;
        if (!in->a1.is_const) live[in->a1.var] = 1;
        if (in->kind == IR_BINARY && !in->a2.is_const) live[in->a2.var] = 1;
    }

    free(live);
    return changed;
}

/* ------------------------------------------------------------------------- */
/* 输出                                                                      */
/* ------------------------------------------------------------------------- */

static void print_operand(const Operand *o) {
    if (o->is_const) printf("%lld", o->value);
    else fputs(var_names[o->var], stdout);
}

static void print_program(void) {
    int i;
    for (i = 0; i < n; i++) {
        const Instruction *in = &code[i];
        if (in->deleted) continue;

        if (in->kind == IR_ASSIGN) {
            fputs(var_names[in->result], stdout);
            fputs(" = ", stdout);
            print_operand(&in->a1);
            putchar('\n');
        } else if (in->kind == IR_BINARY) {
            fputs(var_names[in->result], stdout);
            fputs(" = ", stdout);
            print_operand(&in->a1);
            printf(" %c ", in->op);
            print_operand(&in->a2);
            putchar('\n');
        } else { /* IR_PRINT */
            fputs("print ", stdout);
            print_operand(&in->a1);
            putchar('\n');
        }
    }
}

/* ------------------------------------------------------------------------- */
/* 主流程：五步一轮，重复到不动点                                              */
/* ------------------------------------------------------------------------- */

static int count_live(void) {
    int i, c = 0;
    for (i = 0; i < n; i++) if (!code[i].deleted) c++;
    return c;
}

static void optimize(void) {
    int rounds = 0;
    long long total_changes = 0;
    int round_cap = 200000 + 10 * n;

    for (;;) {
        int c1, c2, c3, c4, c5, total;

        rounds++;
        c1 = pass_const_prop();
        c2 = pass_copy_prop();
        c3 = pass_const_fold();
        c4 = pass_algebraic();
        c5 = pass_dce();
        total = c1 + c2 + c3 + c4 + c5;
        total_changes += total;

        if (trace_enabled) {
            fprintf(stderr,
                    "[trace] round %d: const_prop=%d copy_prop=%d const_fold=%d "
                    "algebraic=%d dce=%d changed=%d live=%d\n",
                    rounds, c1, c2, c3, c4, c5, total, count_live());
        }

        if (total == 0) break;
        if (rounds >= round_cap) {
            if (trace_enabled) {
                fprintf(stderr, "[trace] warning: reached round cap %d, stopping\n", round_cap);
            }
            break;
        }
    }

    if (trace_enabled) {
        fprintf(stderr,
                "[trace] summary: rounds=%d effective_rounds=%d total_changes=%lld "
                "output_instructions=%d\n",
                rounds, rounds > 0 ? rounds - 1 : 0, total_changes, count_live());
    }
}

int main(int argc, char **argv) {
    int i;

#ifdef _WIN32
    /* 保证 Windows 下 stdout 也使用 LF，与公开 .out 的字节格式一致。 */
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif

    for (i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--trace") == 0) trace_enabled = 1;
    }

    read_program();
    optimize();
    print_program();

    free(code);
    for (i = 0; i < nvars; i++) free(var_names[i]);
    free(var_names);
    free(hash_slots);
    return 0;
}
