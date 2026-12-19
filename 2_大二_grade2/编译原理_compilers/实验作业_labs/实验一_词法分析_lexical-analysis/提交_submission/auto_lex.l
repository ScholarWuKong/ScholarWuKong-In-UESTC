/*
 * ============================================================================
 *  实验一  词法分析  ——  Flex 自动识别程序  auto_lex.l
 * ============================================================================
 *  功能：从标准输入（或 argv[1] 指定的文件）读入 SysY 源程序，按题面规定的
 *        单词类别输出 `<类别编号, 附加信息>`，每行一个单词。
 *  构建：flex auto_lex.l && gcc -o auto_lex lex.yy.c
 *        （已用 %option noyywrap，无需 -lfl；也兼容 gcc -o auto_lex lex.yy.c -lfl）
 *  运行：./auto_lex < input.sy        或        ./auto_lex input.sy
 *
 *  设计约定（详见 README.md 与实验报告）：
 *   1. 单词编号与 token.h / 题面完全一致（num_INT=258 ... Y_FLOAT=293），
 *      本文件自包含 enum 与 _YYLVAL，不依赖外部 token.h 即可编译。
 *   2. 关键字的附加信息为 KEYWORD（含 Y_FLOAT=293 对应关键字 `float`）；
 *      运算符 270..284 为 OPERATOR；符号 285..292 为 SYMBOL；
 *      Y_ID 原样输出；num_INT 以 %d 输出 int_value；num_FLOAT 以 %f 输出
 *      float_value（与 token.h 联合体的 int / float 类型一致）。
 *   3. 整数字面量：十进制、0 开头八进制、0x/0X 十六进制；浮点字面量：
 *      十进制（含 1. 与 .5）、科学计数（1e9 / 1e-6 / .33E+5）、C99 十六进制
 *      浮点（0x1.921fb6p+1 / 0x.AP-3，p 指数必需）。
 *   4. 一元 +/- 号折叠：仅当 + / - 处于“期待操作数”的上下文（文件开头、
 *      运算符/左括号/逗号/分号/关键字之后）且紧跟数值字面量时，才并入数值，
 *      如 `return -5`、`a = -5`、`a - -5`、`-.33E+5`；在 `a-b`、`i-1`、
 *      `arr[j+1]`、`e-1` 等二元上下文中，+/- 一律作为 OPERATOR 单独输出，
 *      从而修掉参考程序中 `e-1` 被误合并为 `e` 与 `-1` 的贪心匹配问题。
 *   5. 注释按 C 语义处理（不嵌套）：`//` 到行尾（含 EOF 前无换行），
 *      块注释以“斜杠 + 星号”开始，到第一次出现“星号 + 斜杠”的结束符时结束；
 *      块注释未闭合时报错并正常结束。
 *   6. 非法字符、畸形八进制/十六进制、数值溢出、未闭合块注释均写入 stderr
 *      （不影响 stdout 的 `<编号, 属性>` 格式），任一错误使退出码为 1；
 *      无错误时退出码为 0。
 *   7. 空白含空格、TAB、换行、回车、换页、垂直制表，天然兼容 CRLF 与 CR。
 * ============================================================================
 */

%{
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ---------------------------------------------------------------------------
 * 单词类别：与题面 / 参考程序 token.h 中的 enum yytokentype 完全一致。
 * ------------------------------------------------------------------------- */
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
    Y_LBRACKET = 287,   /* 注意：按 token.h，Y_LBRACKET 对应 '{' */
    Y_RBRACKET = 288,   /* 注意：按 token.h，Y_RBRACKET 对应 '}' */
    Y_LSQUARE = 289,    /* '[' */
    Y_RSQUARE = 290,    /* ']' */
    Y_COMMA = 291,
    Y_SEMICOLON = 292,

    Y_FLOAT = 293
};

/* ---------------------------------------------------------------------------
 * 与 token.h 中 _YYLVAL 一致的语义值联合体：yylex 通过 yylval 返回属性。
 * ------------------------------------------------------------------------- */
typedef union _YYLVAL {
    int token;
    int int_value;
    float float_value;
    char *id_name;
} _YYLVAL;

_YYLVAL yylval;

/* ------------------------------ 扫描状态 ---------------------------------- */
static int g_lex_errors = 0;       /* 词法错误计数，决定退出码 */
static int g_line = 1;             /* 当前扫描位置的行号（从 1 开始） */
static int g_col = 1;              /* 当前扫描位置的列号（从 1 开始） */
static int g_token_line = 1;       /* 当前记号起始行号 */
static int g_token_col = 1;        /* 当前记号起始列号 */
static int g_comment_line = 1;     /* 当前块注释起始行号（用于报错） */
static int g_comment_col = 1;
static int g_expect_operand = 1;   /* 1：下一个 +/- 可视为数值的一元符号 */

/*
 * 每个规则动作执行前，记录当前记号的起始行列，并按 yytext 推进行列计数。
 * yyleng 与 yytext 由 flex 在动作前设置；块注释逐字符匹配，因此行号准确。
 */
#define YY_USER_ACTION \
    do { \
        g_token_line = g_line; \
        g_token_col = g_col; \
        for (int yy_i = 0; yy_i < yyleng; ++yy_i) { \
            if (yytext[yy_i] == '\n') { \
                ++g_line; \
                g_col = 1; \
            } else { \
                ++g_col; \
            } \
        } \
    } while (0);

/* ------------------------------- 错误报告 --------------------------------- */
static void lexical_error(int line, int column, const char *message)
{
    fprintf(stderr, "auto_lex: lexical error at line %d, column %d: %s\n",
            line, column, message);
    ++g_lex_errors;
}

static void lexical_errorf(int line, int column, const char *fmt, const char *arg)
{
    char message[256];
    snprintf(message, sizeof(message), fmt, arg);
    lexical_error(line, column, message);
}

/* --------------------------- 数值属性与符号折叠 --------------------------- */

/*
 * 二元上下文：数值规则匹配到的开头 +/- 不是一元符号，而应作为运算符。
 * 该宏只能出现在 yylex 的规则动作中（yyless 依赖 yylex 的局部变量）：
 *  - 仅当 g_expect_operand == 0 且首字符为 +/- 时触发；
 *  - yyless(1) 只消费符号本身，把后面的数字退回流中重新扫描；
 *  - 行列计数回退到“只消费了 1 个符号”的位置，再返回 Y_SUB / Y_ADD。
 */
#define REJECT_BINARY_SIGN() \
    do { \
        if (!g_expect_operand && (yytext[0] == '+' || yytext[0] == '-')) { \
            int sign_op_ = (yytext[0] == '-') ? Y_SUB : Y_ADD; \
            yyless(1); \
            g_line = g_token_line; \
            g_col = g_token_col + 1; \
            return sign_op_; \
        } \
    } while (0)

/*
 * 解析整数字面量（base=0 自动识别十进制/0 开头八进制/0x 十六进制）；
 * 结果写入 yylval.int_value（int，与 token.h 一致），溢出时饱和并报错。
 */
static int finish_integer(const char *text, int base)
{
    char *end = NULL;
    long long value;

    errno = 0;
    value = strtoll(text, &end, base);
    if (end == text || *end != '\0') {
        lexical_errorf(g_token_line, g_token_col,
                       "malformed integer constant '%s'", text);
        yylval.int_value = 0;
        return num_INT;
    }
    if (errno == ERANGE || value > INT_MAX || value < INT_MIN) {
        lexical_errorf(g_token_line, g_token_col,
                       "integer constant '%s' is out of 32-bit int range", text);
        value = (value > 0) ? INT_MAX : INT_MIN;
    }
    yylval.int_value = (int)value;
    return num_INT;
}

/*
 * 0 开头但含 8/9 的非法八进制常量：报错并按十进制恢复，保证后续仍可扫描。
 */
static int finish_invalid_octal(const char *text)
{
    lexical_errorf(g_token_line, g_token_col,
                   "invalid digit 8/9 in octal constant '%s' (read as decimal)", text);
    return finish_integer(text, 10);
}

/*
 * 解析浮点字面量（strtof 支持 C99 十进制/科学计数/十六进制浮点），
 * 结果写入 yylval.float_value（float，与 token.h 一致）。
 */
static int finish_float(const char *text)
{
    char *end = NULL;
    float value;

    errno = 0;
    value = strtof(text, &end);
    if (end == text || *end != '\0') {
        lexical_errorf(g_token_line, g_token_col,
                       "malformed floating constant '%s'", text);
        value = 0.0f;
    } else if (errno == ERANGE) {
        lexical_errorf(g_token_line, g_token_col,
                       "floating constant '%s' is out of 32-bit float range", text);
    }
    yylval.float_value = value;
    return num_FLOAT;
}

/* ----------------------------- 类别判定辅助 ------------------------------- */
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

/*
 * 主循环在打印一个记号后调用：判断下一个 +/- 能否作为一元符号折叠。
 * ID、数值、')'、']'、'}' 之后为 0；其余（运算符、关键字、左括号、
 * 逗号、分号等）为 1。
 */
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
%}

%option noyywrap nounput noinput 8bit warn never-interactive

/* lexical pattern definitions */
DIGIT       [0-9]
HEXDIGIT    [0-9a-fA-F]
SIGN        [+-]
EXP         [eE][+-]?{DIGIT}+
HEXEXP      [pP][+-]?{DIGIT}+

DEC_FLOAT   ((({DIGIT}+"."{DIGIT}*)|("."{DIGIT}+))({EXP})?|{DIGIT}+{EXP})
HEX_FLOAT   (0[xX](({HEXDIGIT}+"."{HEXDIGIT}*)|("."{HEXDIGIT}+)|({HEXDIGIT}+)){HEXEXP})
HEX_INT     0[xX]{HEXDIGIT}+
OCT_INT     0[0-7]*
DEC_INT     [1-9]{DIGIT}*
INVALID_OCT 0[0-9]+

IDENT       [A-Za-z_][A-Za-z0-9_]*

%x COMMENT

%%
    /* ============================ rules ============================ */

    /* comments: C semantics, non-nested; block comments use start condition */
"//"[^\r\n]*            { /* 单行注释：到行尾（\r 或 \n）或 EOF */ }
"/*"                    {
                            g_comment_line = g_token_line;
                            g_comment_col = g_token_col;
                            BEGIN(COMMENT);
                        }
<COMMENT>"*/"           { BEGIN(INITIAL); }
<COMMENT>(.|\n)         { /* 块注释内容：逐字符跳过，行列由 YY_USER_ACTION 维护 */ }
<COMMENT><<EOF>>        {
                            char message[192];
                            snprintf(message, sizeof(message),
                                     "unterminated block comment (opened at line %d, column %d)",
                                     g_comment_line, g_comment_col);
                            lexical_error(g_comment_line, g_comment_col, message);
                            BEGIN(INITIAL);
                            yyterminate();
                        }

    /* whitespace: space, TAB, CR, LF, FF, VT; CRLF is skipped as a whole */
[ \t\r\n\f\v]+          { /* 忽略空白 */ }

    /* keywords: must precede IDENT (first rule wins on equal-length match) */
"float"                 { return Y_FLOAT; }
"int"                   { return Y_INT; }
"void"                  { return Y_VOID; }
"const"                 { return Y_CONST; }
"if"                    { return Y_IF; }
"else"                  { return Y_ELSE; }
"while"                 { return Y_WHILE; }
"break"                 { return Y_BREAK; }
"continue"              { return Y_CONTINUE; }
"return"                { return Y_RETURN; }

    /* identifiers */
{IDENT}                 { yylval.id_name = yytext; return Y_ID; }

    /* numeric literals: optional unary +/-; finish_* decides folding by context */
{SIGN}?{HEX_FLOAT}      { REJECT_BINARY_SIGN(); return finish_float(yytext); }
{SIGN}?{DEC_FLOAT}      { REJECT_BINARY_SIGN(); return finish_float(yytext); }
{SIGN}?{HEX_INT}        { REJECT_BINARY_SIGN(); return finish_integer(yytext, 0); }
{SIGN}?{OCT_INT}        { REJECT_BINARY_SIGN(); return finish_integer(yytext, 0); }
{SIGN}?{DEC_INT}        { REJECT_BINARY_SIGN(); return finish_integer(yytext, 0); }
{SIGN}?{INVALID_OCT}    { REJECT_BINARY_SIGN(); return finish_invalid_octal(yytext); }
{SIGN}?0[xX]            {
                            REJECT_BINARY_SIGN();
                            lexical_errorf(g_token_line, g_token_col,
                                           "hexadecimal constant '%s' has no digits", yytext);
                            /* 不返回记号，继续扫描后续输入 */
                        }

    /* operators: two-char rules listed first; flex still uses longest match */
"<="                    { return Y_LESSEQ; }
">="                    { return Y_GREATEQ; }
"=="                    { return Y_EQ; }
"!="                    { return Y_NOTEQ; }
"&&"                    { return Y_AND; }
"||"                    { return Y_OR; }
"+"                     { return Y_ADD; }
"-"                     { return Y_SUB; }
"*"                     { return Y_MUL; }
"/"                     { return Y_DIV; }
"%"                     { return Y_MODULO; }
"<"                     { return Y_LESS; }
">"                     { return Y_GREAT; }
"!"                     { return Y_NOT; }
"="                     { return Y_ASSIGN; }

    /* symbols: per token.h, Y_LBRACKET/Y_RBRACKET are the brace tokens */
"("                     { return Y_LPAR; }
")"                     { return Y_RPAR; }
"{"                     { return Y_LBRACKET; }
"}"                     { return Y_RBRACKET; }
"["                     { return Y_LSQUARE; }
"]"                     { return Y_RSQUARE; }
","                     { return Y_COMMA; }
";"                     { return Y_SEMICOLON; }

    /* illegal characters: report, skip, and continue scanning */
.                       {
                            char message[96];
                            unsigned char ch = (unsigned char)yytext[0];
                            if (ch >= 32 && ch < 127) {
                                snprintf(message, sizeof(message),
                                         "illegal character '%c' (0x%02X)", ch, ch);
                            } else {
                                snprintf(message, sizeof(message),
                                         "illegal character 0x%02X", ch);
                            }
                            lexical_error(g_token_line, g_token_col, message);
                        }

<<EOF>>                 { yyterminate(); }

%%
/* ============================== 用户代码段 ================================ */

static void print_token(int token)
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
            fprintf(stderr, "auto_lex: internal error: unknown token code %d\n", token);
            ++g_lex_errors;
        }
        break;
    }
}

int main(int argc, char **argv)
{
    int token;

    if (argc > 2) {
        fprintf(stderr, "usage: %s [source-file]\n", argv[0]);
        return 2;
    }
    if (argc == 2 && strcmp(argv[1], "-") != 0) {
        yyin = fopen(argv[1], "rb");
        if (yyin == NULL) {
            fprintf(stderr, "auto_lex: cannot open '%s': %s\n", argv[1], strerror(errno));
            return 2;
        }
    }

    while ((token = yylex()) != 0) {
        print_token(token);
        g_expect_operand = token_begins_operand(token);
    }

    if (yyin != NULL && yyin != stdin) {
        fclose(yyin);
    }

    if (g_lex_errors != 0) {
        fprintf(stderr, "auto_lex: %d lexical error(s) found\n", g_lex_errors);
        return 1;
    }
    return 0;
}
