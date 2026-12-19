/*
 * ============================================================================
 *  实验一  词法分析  ——  手写扫描器（手动识别程序）  man_lex.c
 * ============================================================================
 *  背景：iCoding 题面只要求提交 auto_lex.l；但《实验1 词法分析.pdf》（陈安龙）
 *        第 4 页还列出了“手动识别程序 man_lex.c”，为防漏交，本文件按与
 *        auto_lex.l 完全相同的单词表、数值/符号折叠规则和输出格式手写实现，
 *        不依赖 flex。
 *  构建：gcc -Wall -Wextra -O2 -o man_lex man_lex.c
 *  运行：./man_lex < input.sy        或        ./man_lex input.sy
 *
 *  行为约定（与 auto_lex.l 一致）：
 *    - 单词编号同 token.h：num_INT=258, num_FLOAT=259, Y_ID=260, Y_INT=261...
 *      Y_FLOAT=293（关键字 float）；关键字 -> KEYWORD，运算符 -> OPERATOR，
 *      符号 -> SYMBOL；Y_ID 原样；num_INT 以 %d 输出 int_value；num_FLOAT 以
 *      %f 输出 float_value（float 与 token.h 的联合体一致）。
 *    - 支持十进制/八进制/十六进制整数，十进制/科学计数/C99 十六进制浮点；
 *      注释 `//` 与块注释（斜杠+星号开始、星号+斜杠结束，C 语义、不嵌套）；
 *      CRLF 空白。
 *    - 一元 +/- 只在“期待操作数”的上下文且紧跟数字时并入数值（return -5、
 *      a = -5、a - -5、-.33E+5）；在 a-b、i-1、arr[j+1]、e-1 中作为二元
 *      运算符单独输出。
 *    - 诊断信息写 stderr，与 auto_lex.l 的消息文本一致（前缀分别为
 *      auto_lex / man_lex）；有错误时退出码 1，否则 0。
 *
 *  实现方式：一次读入整个输入（动态缓冲区），用下标扫描；数字先按“最长匹配”
 *  求出词素结尾，再按上下文决定符号并入还是作为运算符；数值用 strtoll /
 *  strtof 转换。所有规则与 auto_lex.l 的 flex 规则一一对应。
 * ============================================================================
 */

#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ----------------------------- 单词类别（同 token.h） ---------------------- */
enum yytokentype {
    num_INT = 258,
    num_FLOAT = 259,

    Y_ID = 260,

    Y_INT = 261,
    Y_VOID = 262,
    Y_CONST = 263,
    Y_IF = 264,
    Y_ELSE = 265,
    Y_WHILE = 266,
    Y_BREAK = 267,
    Y_CONTINUE = 268,
    Y_RETURN = 269,

    Y_ADD = 270,
    Y_SUB = 271,
    Y_MUL = 272,
    Y_DIV = 273,
    Y_MODULO = 274,
    Y_LESS = 275,
    Y_LESSEQ = 276,
    Y_GREAT = 277,
    Y_GREATEQ = 278,
    Y_NOTEQ = 279,
    Y_EQ = 280,
    Y_NOT = 281,
    Y_AND = 282,
    Y_OR = 283,
    Y_ASSIGN = 284,

    Y_LPAR = 285,
    Y_RPAR = 286,
    Y_LBRACKET = 287,   /* '{' */
    Y_RBRACKET = 288,   /* '}' */
    Y_LSQUARE = 289,    /* '[' */
    Y_RSQUARE = 290,    /* ']' */
    Y_COMMA = 291,
    Y_SEMICOLON = 292,

    Y_FLOAT = 293
};

/* 与 token.h 中 _YYLVAL 一致的语义值联合体（本文件自包含，不依赖外部头文件）。 */
typedef union _YYLVAL {
    int token;
    int int_value;
    float float_value;
    char *id_name;
} _YYLVAL;

static _YYLVAL yylval;

/* ------------------------------- 全局状态 ---------------------------------- */
static int g_lex_errors = 0;       /* 词法错误计数，决定退出码 */
static int g_expect_operand = 1;   /* 1：下一个 +/- 可视为数值的一元符号 */

/* ------------------------------- 扫描器状态 -------------------------------- */
typedef struct Scanner {
    unsigned char *data;   /* 整个输入（末尾有 '\0' 哨兵，便于临时截断） */
    size_t len;
    size_t cap;
    size_t pos;
    int line;              /* 当前行列（从 1 开始） */
    int col;
} Scanner;

/* ------------------------------- 字符判断 ---------------------------------- */
static int is_digit(unsigned char c)
{
    return c >= '0' && c <= '9';
}

static int is_hex_digit(unsigned char c)
{
    return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
}

static int is_ident_start(unsigned char c)
{
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '_';
}

static int is_ident_char(unsigned char c)
{
    return is_ident_start(c) || is_digit(c);
}

static int is_space_char(unsigned char c)
{
    return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\f' || c == '\v';
}

/* ------------------------------- 位置推进 ---------------------------------- */
static void advance(Scanner *sc)
{
    unsigned char c;

    if (sc->pos >= sc->len) {
        return;
    }
    c = sc->data[sc->pos++];
    if (c == '\n') {
        ++sc->line;
        sc->col = 1;
    } else {
        ++sc->col;
    }
}

static void advance_n(Scanner *sc, size_t n)
{
    while (n-- > 0) {
        advance(sc);
    }
}

/* ------------------------------- 错误报告 ---------------------------------- */
static void lexical_error(int line, int column, const char *message)
{
    fprintf(stderr, "man_lex: lexical error at line %d, column %d: %s\n",
            line, column, message);
    ++g_lex_errors;
}

static void lexical_errorf(int line, int column, const char *fmt, const char *arg)
{
    char message[256];
    snprintf(message, sizeof(message), fmt, arg);
    lexical_error(line, column, message);
}

/* ----------------------------- 类别判定辅助 -------------------------------- */
static int is_keyword(int token)
{
    return (token >= Y_INT && token <= Y_RETURN) || token == Y_FLOAT;
}

static int is_operator(int token)
{
    return token >= Y_ADD && token <= Y_ASSIGN;
}

static int is_symbol(int token)
{
    return token >= Y_LPAR && token <= Y_SEMICOLON;
}

static int token_begins_operand(int token)
{
    switch (token) {
    case Y_ID:
    case num_INT:
    case num_FLOAT:
    case Y_RPAR:
    case Y_RBRACKET:
    case Y_RSQUARE:
        return 0;
    default:
        return 1;
    }
}

/* 输出一个记号并更新“期待操作数”状态。所有输出格式与 auto_lex.l 相同。 */
static void emit_token(int token)
{
    switch (token) {
    case Y_ID:
        printf("<%d, %s>\n", token, yylval.id_name);
        break;
    case num_INT:
        printf("<%d, %d>\n", token, yylval.int_value);
        break;
    case num_FLOAT:
        printf("<%d, %f>\n", token, yylval.float_value);
        break;
    default:
        if (is_keyword(token)) {
            printf("<%d, KEYWORD>\n", token);
        } else if (is_operator(token)) {
            printf("<%d, OPERATOR>\n", token);
        } else if (is_symbol(token)) {
            printf("<%d, SYMBOL>\n", token);
        } else {
            fprintf(stderr, "man_lex: internal error: unknown token code %d\n", token);
            ++g_lex_errors;
        }
        break;
    }
    g_expect_operand = token_begins_operand(token);
}

/* ------------------------------- 关键字识别 -------------------------------- */
static int keyword_code(const unsigned char *s, size_t n)
{
    static const struct {
        const char *name;
        int code;
    } keywords[] = {
        {"float", Y_FLOAT},
        {"int", Y_INT},
        {"void", Y_VOID},
        {"const", Y_CONST},
        {"if", Y_IF},
        {"else", Y_ELSE},
        {"while", Y_WHILE},
        {"break", Y_BREAK},
        {"continue", Y_CONTINUE},
        {"return", Y_RETURN}
    };
    size_t i;

    for (i = 0; i < sizeof(keywords) / sizeof(keywords[0]); ++i) {
        if (strlen(keywords[i].name) == n &&
            memcmp(keywords[i].name, s, n) == 0) {
            return keywords[i].code;
        }
    }
    return 0;
}

/* --------------------------- 数值字面量的最长匹配 -------------------------- */
enum NumKind {
    NUM_DEC_INT,
    NUM_OCT_INT,
    NUM_HEX_INT,
    NUM_INVALID_OCT,     /* 0 开头且含 8/9：报错后按十进制恢复 */
    NUM_DEC_FLOAT,
    NUM_HEX_FLOAT,
    NUM_HEX_PREFIX_BAD   /* 0x / 0X 后没有合法数字 */
};

/*
 * 尝试在 pos 处匹配指数部分 [eEpP][+-]?digit+；成功返回 1 并写回结束位置。
 */
static int parse_exponent(const unsigned char *s, size_t n, size_t pos,
                          size_t *end_out)
{
    size_t j = pos + 1;

    if (j < n && (s[j] == '+' || s[j] == '-')) {
        ++j;
    }
    if (j >= n || !is_digit(s[j])) {
        return 0;
    }
    while (j < n && is_digit(s[j])) {
        ++j;
    }
    *end_out = j;
    return 1;
}

/*
 * 从 start（符号之后的第一位）开始，按 C99 / SysY 规则求数值词素的最长匹配。
 * 六种形态与 auto_lex.l 的 HEX_FLOAT / DEC_FLOAT / HEX_INT / OCT_INT /
 * DEC_INT / INVALID_OCT / 0[xX] 规则一致：
 *   HEX_FLOAT: 0x ( hex+ . hex* | . hex+ | hex+ ) [pP][+-]?digit+
 *   DEC_FLOAT: ( digit+ . digit* | . digit+ ) [eE][+-]?digit+ | digit+ [eE][+-]?digit+
 *   HEX_INT:   0x hex+
 *   OCT_INT:   0[0-7]*
 *   DEC_INT:   [1-9][0-9]*
 *   INVALID_OCT: 0[0-9]+
 */
static void scan_number(const Scanner *sc, size_t start,
                        size_t *end_out, enum NumKind *kind_out)
{
    const unsigned char *s = sc->data;
    size_t n = sc->len;
    size_t p = start;

    if (p + 1 < n && s[p] == '0' && (s[p + 1] == 'x' || s[p + 1] == 'X')) {
        size_t q = p + 2;
        size_t hex_end = q;
        size_t r;
        size_t exp_end;

        while (hex_end < n && is_hex_digit(s[hex_end])) {
            ++hex_end;
        }

        /* 0x1.8p2 / 0x1.p2 */
        if (hex_end > q && hex_end < n && s[hex_end] == '.') {
            r = hex_end + 1;
            while (r < n && is_hex_digit(s[r])) {
                ++r;
            }
            if (r < n && (s[r] == 'p' || s[r] == 'P') &&
                parse_exponent(s, n, r, &exp_end)) {
                *end_out = exp_end;
                *kind_out = NUM_HEX_FLOAT;
                return;
            }
        } else if (hex_end == q && q < n && s[q] == '.') {
            /* 0x.8p2：小数点前没有十六进制数字，点后至少一位 */
            r = q + 1;
            while (r < n && is_hex_digit(s[r])) {
                ++r;
            }
            if (r > q + 1 && r < n && (s[r] == 'p' || s[r] == 'P') &&
                parse_exponent(s, n, r, &exp_end)) {
                *end_out = exp_end;
                *kind_out = NUM_HEX_FLOAT;
                return;
            }
        } else if (hex_end > q && hex_end < n &&
                   (s[hex_end] == 'p' || s[hex_end] == 'P')) {
            /* 0x1p2：没有小数点，但有 p 指数 */
            if (parse_exponent(s, n, hex_end, &exp_end)) {
                *end_out = exp_end;
                *kind_out = NUM_HEX_FLOAT;
                return;
            }
        }

        if (hex_end > q) {
            *end_out = hex_end;
            *kind_out = NUM_HEX_INT;
        } else {
            *end_out = q;             /* 只消费 0x / 0X 前缀，报错用 */
            *kind_out = NUM_HEX_PREFIX_BAD;
        }
        return;
    }

    {
        size_t q = p;
        size_t r;
        size_t exp_end;

        while (q < n && is_digit(s[q])) {
            ++q;
        }

        if (q < n && s[q] == '.') {
            r = q + 1;
            while (r < n && is_digit(s[r])) {
                ++r;
            }
            if (r < n && (s[r] == 'e' || s[r] == 'E') &&
                parse_exponent(s, n, r, &exp_end)) {
                r = exp_end;
            }
            *end_out = r;
            *kind_out = NUM_DEC_FLOAT;
            return;
        }

        if (q < n && (s[q] == 'e' || s[q] == 'E') &&
            parse_exponent(s, n, q, &exp_end)) {
            *end_out = exp_end;
            *kind_out = NUM_DEC_FLOAT;
            return;
        }

        *end_out = q;
        if (q - p > 1 && s[p] == '0') {
            size_t i;
            int bad = 0;
            for (i = p + 1; i < q; ++i) {
                if (s[i] == '8' || s[i] == '9') {
                    bad = 1;
                    break;
                }
            }
            *kind_out = bad ? NUM_INVALID_OCT : NUM_OCT_INT;
        } else {
            *kind_out = NUM_DEC_INT;
        }
    }
}

/* --------------------------- 数值转换与输出辅助 ---------------------------- */

/*
 * 把 [start, end) 临时用 '\0' 截断，供 strtoll / strtof 使用，结束后恢复。
 * 返回的指针只在恢复前有效；调用者必须先完成解析与报错再恢复。
 */
static void temporarily_terminate(Scanner *sc, size_t end, unsigned char *saved)
{
    *saved = sc->data[end];
    sc->data[end] = '\0';
}

static void restore_terminator(Scanner *sc, size_t end, unsigned char saved)
{
    sc->data[end] = saved;
}

static void set_int_from_text(const char *text, int base, int line, int col)
{
    char *end = NULL;
    long long value;

    errno = 0;
    value = strtoll(text, &end, base);
    if (end == text || *end != '\0') {
        lexical_errorf(line, col, "malformed integer constant '%s'", text);
        yylval.int_value = 0;
        return;
    }
    if (errno == ERANGE || value > INT_MAX || value < INT_MIN) {
        lexical_errorf(line, col, "integer constant '%s' is out of 32-bit int range", text);
        value = (value > 0) ? INT_MAX : INT_MIN;
    }
    yylval.int_value = (int)value;
}

static void set_float_from_text(const char *text, int line, int col)
{
    char *end = NULL;
    float value;

    errno = 0;
    value = strtof(text, &end);
    if (end == text || *end != '\0') {
        lexical_errorf(line, col, "malformed floating constant '%s'", text);
        value = 0.0f;
    } else if (errno == ERANGE) {
        lexical_errorf(line, col, "floating constant '%s' is out of 32-bit float range", text);
    }
    yylval.float_value = value;
}

static void emit_int_token(Scanner *sc, size_t start, size_t end,
                           int base, int line, int col)
{
    unsigned char saved;
    const char *text;

    temporarily_terminate(sc, end, &saved);
    text = (const char *)(sc->data + start);
    set_int_from_text(text, base, line, col);
    restore_terminator(sc, end, saved);
    emit_token(num_INT);
}

static void emit_invalid_octal_token(Scanner *sc, size_t start, size_t end,
                                     int line, int col)
{
    unsigned char saved;
    const char *text;

    temporarily_terminate(sc, end, &saved);
    text = (const char *)(sc->data + start);
    lexical_errorf(line, col,
                   "invalid digit 8/9 in octal constant '%s' (read as decimal)", text);
    set_int_from_text(text, 10, line, col);
    restore_terminator(sc, end, saved);
    emit_token(num_INT);
}

static void emit_float_token(Scanner *sc, size_t start, size_t end,
                             int line, int col)
{
    unsigned char saved;
    const char *text;

    temporarily_terminate(sc, end, &saved);
    text = (const char *)(sc->data + start);
    set_float_from_text(text, line, col);
    restore_terminator(sc, end, saved);
    emit_token(num_FLOAT);
}

static void report_hex_prefix_error(Scanner *sc, size_t start, size_t end,
                                    int line, int col)
{
    unsigned char saved;
    const char *text;

    temporarily_terminate(sc, end, &saved);
    text = (const char *)(sc->data + start);
    lexical_errorf(line, col, "hexadecimal constant '%s' has no digits", text);
    restore_terminator(sc, end, saved);
}

static void report_illegal_char(const Scanner *sc, int line, int col)
{
    char message[96];
    unsigned char ch = sc->data[sc->pos];

    if (ch >= 32 && ch < 127) {
        snprintf(message, sizeof(message),
                 "illegal character '%c' (0x%02X)", ch, ch);
    } else {
        snprintf(message, sizeof(message), "illegal character 0x%02X", ch);
    }
    lexical_error(line, col, message);
}

/* ------------------------------- 主扫描循环 -------------------------------- */
static void scan_all(Scanner *sc)
{
    while (sc->pos < sc->len) {
        unsigned char c = sc->data[sc->pos];
        int start_line = sc->line;
        int start_col = sc->col;

        /* 1. 空白（空格、TAB、CR、LF、FF、VT；CRLF 被整体跳过） */
        if (is_space_char(c)) {
            advance(sc);
            continue;
        }

        /* 2. 注释：C 语义，不嵌套 */
        if (c == '/' && sc->pos + 1 < sc->len && sc->data[sc->pos + 1] == '/') {
            advance_n(sc, 2);
            while (sc->pos < sc->len &&
                   sc->data[sc->pos] != '\n' && sc->data[sc->pos] != '\r') {
                advance(sc);
            }
            continue;
        }
        if (c == '/' && sc->pos + 1 < sc->len && sc->data[sc->pos + 1] == '*') {
            int closed = 0;
            advance_n(sc, 2);
            while (sc->pos < sc->len) {
                if (sc->data[sc->pos] == '*' && sc->pos + 1 < sc->len &&
                    sc->data[sc->pos + 1] == '/') {
                    advance_n(sc, 2);
                    closed = 1;
                    break;
                }
                advance(sc);
            }
            if (!closed) {
                char message[192];
                snprintf(message, sizeof(message),
                         "unterminated block comment (opened at line %d, column %d)",
                         start_line, start_col);
                lexical_error(start_line, start_col, message);
                return;
            }
            continue;
        }

        /* 3. 标识符 / 关键字 */
        if (is_ident_start(c)) {
            size_t start = sc->pos;
            size_t end;
            int kw;

            advance(sc);
            while (sc->pos < sc->len && is_ident_char(sc->data[sc->pos])) {
                advance(sc);
            }
            end = sc->pos;
            kw = keyword_code(sc->data + start, end - start);
            if (kw != 0) {
                emit_token(kw);
            } else {
                unsigned char saved;
                temporarily_terminate(sc, end, &saved);
                yylval.id_name = (char *)(sc->data + start);
                emit_token(Y_ID);
                restore_terminator(sc, end, saved);
            }
            continue;
        }

        /* 4. 数值字面量（可带一元 +/-） */
        if (is_digit(c) ||
            (c == '.' && sc->pos + 1 < sc->len && is_digit(sc->data[sc->pos + 1])) ||
            ((c == '+' || c == '-') && g_expect_operand &&
             sc->pos + 1 < sc->len &&
             (is_digit(sc->data[sc->pos + 1]) ||
              (sc->data[sc->pos + 1] == '.' && sc->pos + 2 < sc->len &&
               is_digit(sc->data[sc->pos + 2]))))) {
            size_t token_start = sc->pos;
            size_t num_start = token_start;
            size_t end = token_start;
            enum NumKind kind = NUM_DEC_INT;

            if (c == '+' || c == '-') {
                num_start = token_start + 1;
            }
            scan_number(sc, num_start, &end, &kind);

            if (kind == NUM_HEX_PREFIX_BAD) {
                /* 不产生记号，只报错并消费 0x / 0X（含可能的符号） */
                report_hex_prefix_error(sc, token_start, end, start_line, start_col);
            } else if (kind == NUM_INVALID_OCT) {
                emit_invalid_octal_token(sc, token_start, end, start_line, start_col);
            } else if (kind == NUM_DEC_FLOAT || kind == NUM_HEX_FLOAT) {
                emit_float_token(sc, token_start, end, start_line, start_col);
            } else {
                emit_int_token(sc, token_start, end, 0, start_line, start_col);
            }
            advance_n(sc, end - sc->pos);
            continue;
        }

        /* 5. 双字符运算符（最长匹配）与单字符运算符 */
        if (c == '<' && sc->pos + 1 < sc->len && sc->data[sc->pos + 1] == '=') {
            advance_n(sc, 2);
            emit_token(Y_LESSEQ);
            continue;
        }
        if (c == '>' && sc->pos + 1 < sc->len && sc->data[sc->pos + 1] == '=') {
            advance_n(sc, 2);
            emit_token(Y_GREATEQ);
            continue;
        }
        if (c == '=' && sc->pos + 1 < sc->len && sc->data[sc->pos + 1] == '=') {
            advance_n(sc, 2);
            emit_token(Y_EQ);
            continue;
        }
        if (c == '!' && sc->pos + 1 < sc->len && sc->data[sc->pos + 1] == '=') {
            advance_n(sc, 2);
            emit_token(Y_NOTEQ);
            continue;
        }
        if (c == '&' && sc->pos + 1 < sc->len && sc->data[sc->pos + 1] == '&') {
            advance_n(sc, 2);
            emit_token(Y_AND);
            continue;
        }
        if (c == '|' && sc->pos + 1 < sc->len && sc->data[sc->pos + 1] == '|') {
            advance_n(sc, 2);
            emit_token(Y_OR);
            continue;
        }

        switch (c) {
        case '+': advance(sc); emit_token(Y_ADD); continue;
        case '-': advance(sc); emit_token(Y_SUB); continue;
        case '*': advance(sc); emit_token(Y_MUL); continue;
        case '/': advance(sc); emit_token(Y_DIV); continue;
        case '%': advance(sc); emit_token(Y_MODULO); continue;
        case '<': advance(sc); emit_token(Y_LESS); continue;
        case '>': advance(sc); emit_token(Y_GREAT); continue;
        case '!': advance(sc); emit_token(Y_NOT); continue;
        case '=': advance(sc); emit_token(Y_ASSIGN); continue;

        /* 符号：按 token.h，Y_LBRACKET/Y_RBRACKET 对应花括号 */
        case '(': advance(sc); emit_token(Y_LPAR); continue;
        case ')': advance(sc); emit_token(Y_RPAR); continue;
        case '{': advance(sc); emit_token(Y_LBRACKET); continue;
        case '}': advance(sc); emit_token(Y_RBRACKET); continue;
        case '[': advance(sc); emit_token(Y_LSQUARE); continue;
        case ']': advance(sc); emit_token(Y_RSQUARE); continue;
        case ',': advance(sc); emit_token(Y_COMMA); continue;
        case ';': advance(sc); emit_token(Y_SEMICOLON); continue;
        default: break;
        }

        /* 6. 非法字符：报错、消费 1 个字符，继续扫描 */
        report_illegal_char(sc, start_line, start_col);
        advance(sc);
    }
}

/* ------------------------------- 输入与主函数 ------------------------------ */
static int scanner_read_all(FILE *fp, Scanner *sc)
{
    size_t cap = 65536;

    memset(sc, 0, sizeof(*sc));
    sc->data = (unsigned char *)malloc(cap + 1);
    if (sc->data == NULL) {
        return -1;
    }
    sc->cap = cap;
    sc->line = 1;
    sc->col = 1;
    sc->pos = 0;

    for (;;) {
        size_t n;

        if (sc->len == sc->cap) {
            size_t new_cap = sc->cap * 2;
            unsigned char *grown = (unsigned char *)realloc(sc->data, new_cap + 1);
            if (grown == NULL) {
                return -1;
            }
            sc->data = grown;
            sc->cap = new_cap;
        }
        n = fread(sc->data + sc->len, 1, sc->cap - sc->len, fp);
        sc->len += n;
        if (n == 0) {
            if (ferror(fp)) {
                return -1;
            }
            break;
        }
    }
    sc->data[sc->len] = '\0';
    return 0;
}

int main(int argc, char **argv)
{
    FILE *fp = stdin;
    Scanner sc;

    if (argc > 2) {
        fprintf(stderr, "usage: %s [source-file]\n", argv[0]);
        return 2;
    }
    if (argc == 2 && strcmp(argv[1], "-") != 0) {
        fp = fopen(argv[1], "rb");
        if (fp == NULL) {
            fprintf(stderr, "man_lex: cannot open '%s': %s\n", argv[1], strerror(errno));
            return 2;
        }
    }
    if (scanner_read_all(fp, &sc) != 0) {
        fprintf(stderr, "man_lex: cannot read input: %s\n", strerror(errno));
        if (fp != stdin) {
            fclose(fp);
        }
        return 2;
    }
    if (fp != stdin) {
        fclose(fp);
    }

    scan_all(&sc);
    free(sc.data);

    if (g_lex_errors != 0) {
        fprintf(stderr, "man_lex: %d lexical error(s) found\n", g_lex_errors);
        return 1;
    }
    return 0;
}
