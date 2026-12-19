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

typedef enum {
    IR_ASSIGN = 0,
    IR_BINARY = 1,
    IR_PRINT  = 2
} IRKind;

typedef struct {
    int is_const;
    long long value;
    int var;
} Operand;

typedef struct {
    IRKind kind;
    int result;
    Operand a1;
    Operand a2;
    char op;
    int deleted;
} Instruction;

static Instruction *code = NULL;
static int n = 0;
static char **var_names = NULL;
static int nvars = 0;
static int var_cap = 0;

static int *hash_slots = NULL;
static size_t hash_cap = 0;

static int trace_enabled = 0;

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

static size_t hash_bytes(const char *s, size_t len) {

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

static void parse_instruction(const char **pp, Instruction *out) {
    const char *id_start = NULL;
    size_t id_len = 0;
    const char *s;

    memset(out, 0, sizeof(*out));
    out->result = -1;

    skip_inline(pp);
    if (!parse_identifier(pp, &id_start, &id_len)) parse_error("期望变量名或 print");
    skip_inline(pp);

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

        if (!in->a1.is_const && has[in->a1.var]) {
            in->a1 = make_const(val[in->a1.var]);
            changed++;
        }
        if (!in->a2.is_const && has[in->a2.var]) {
            in->a2 = make_const(val[in->a2.var]);
            changed++;
        }
        has[in->result] = 0;
    }

    free(has);
    free(val);
    return changed;
}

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

static long long eval_binary(char op, long long a, long long b) {
    switch (op) {
        case '+': return a + b;
        case '-': return a - b;
        case '*': return a * b;
        case '/': return a / b;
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
        } else {
            fputs("print ", stdout);
            print_operand(&in->a1);
            putchar('\n');
        }
    }
}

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
