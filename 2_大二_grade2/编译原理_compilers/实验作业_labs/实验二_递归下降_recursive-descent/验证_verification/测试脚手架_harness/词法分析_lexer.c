/*
 * 本地测试 harness 的 SysY 子集词法分析器（仅测试用，不属于提交源码）。
 * 支持的记号与 rdlab2.h 的 enum yytokentype 一一对应：
 *   - 关键字：int void const float if else while break continue return
 *   - 标识符、十进制/十六进制整数、浮点字面量
 *   - 运算符与分隔符：+ - * / % < <= > >= == != ! && || = ( ) { } [ ] , ;
 *   - 行注释（双斜杠）与块注释，以及空白
 */
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "harness.h"

static int is_ident_start(int c)
{
    return isalpha((unsigned char)c) || c == '_';
}

static int is_ident_char(int c)
{
    return isalnum((unsigned char)c) || c == '_';
}

static int keyword_token(const char *s, size_t len)
{
    static const struct {
        const char *word;
        int token;
    } keywords[] = {
        { "int", Y_INT },
        { "void", Y_VOID },
        { "const", Y_CONST },
        { "float", Y_FLOAT },
        { "if", Y_IF },
        { "else", Y_ELSE },
        { "while", Y_WHILE },
        { "break", Y_BREAK },
        { "continue", Y_CONTINUE },
        { "return", Y_RETURN },
    };
    size_t i;
    for (i = 0; i < sizeof(keywords) / sizeof(keywords[0]); ++i) {
        if (strlen(keywords[i].word) == len && memcmp(keywords[i].word, s, len) == 0) {
            return keywords[i].token;
        }
    }
    return Y_ID;
}

static void set_token(TokenType *t, int token)
{
    memset(t, 0, sizeof(*t));
    t->token = (enum yytokentype)token;
}

int rd_lex(const char *source, TokenType *tokens, int capacity)
{
    const char *p = source;
    int count = 0;

    while (*p != '\0') {
        /* 空白 */
        if (isspace((unsigned char)*p)) {
            ++p;
            continue;
        }
        /* 行注释 */
        if (p[0] == '/' && p[1] == '/') {
            p += 2;
            while (*p != '\0' && *p != '\n') {
                ++p;
            }
            continue;
        }
        /* 块注释 */
        if (p[0] == '/' && p[1] == '*') {
            p += 2;
            while (*p != '\0' && !(p[0] == '*' && p[1] == '/')) {
                ++p;
            }
            if (*p == '\0') {
                fprintf(stderr, "lex error: unterminated block comment\n");
                return -1;
            }
            p += 2;
            continue;
        }
        if (count >= capacity - 1) {
            fprintf(stderr, "lex error: too many tokens (limit %d)\n", capacity - 1);
            return -1;
        }

        /* 标识符 / 关键字 */
        if (is_ident_start((unsigned char)*p)) {
            const char *start = p;
            int token;
            while (is_ident_char((unsigned char)*p)) {
                ++p;
            }
            token = keyword_token(start, (size_t)(p - start));
            set_token(&tokens[count], token);
            if (token == Y_ID) {
                /* 拷贝成以 '\0' 结尾的字符串，供 AST 的 svalue 长期引用。 */
                size_t len = (size_t)(p - start);
                char *name = (char *)malloc(len + 1);
                if (name == NULL) {
                    fprintf(stderr, "lex error: out of memory\n");
                    return -1;
                }
                memcpy(name, start, len);
                name[len] = '\0';
                tokens[count].attr.svalue = name;
            }
            ++count;
            continue;
        }

        /* 数字：整数或浮点数 */
        if (isdigit((unsigned char)*p) || (*p == '.' && isdigit((unsigned char)p[1]))) {
            const char *start = p;
            int is_float = 0;

            if (p[0] == '0' && (p[1] == 'x' || p[1] == 'X')) {
                char *end = NULL;
                long value = strtol(p, &end, 16);
                set_token(&tokens[count], num_INT);
                tokens[count].attr.ivalue = (int)value;
                p = end;
                ++count;
                continue;
            }

            while (isdigit((unsigned char)*p)) {
                ++p;
            }
            if (*p == '.') {
                is_float = 1;
                ++p;
                while (isdigit((unsigned char)*p)) {
                    ++p;
                }
            }
            if (*p == 'e' || *p == 'E') {
                const char *q = p + 1;
                if (*q == '+' || *q == '-') {
                    ++q;
                }
                if (isdigit((unsigned char)*q)) {
                    is_float = 1;
                    p = q;
                    while (isdigit((unsigned char)*p)) {
                        ++p;
                    }
                }
            }

            if (is_float) {
                char *end = NULL;
                float value = strtof(start, &end);
                set_token(&tokens[count], num_FLOAT);
                tokens[count].attr.fvalue = value;
                p = end;
            } else {
                char *end = NULL;
                long value = strtol(start, &end, 10);
                set_token(&tokens[count], num_INT);
                tokens[count].attr.ivalue = (int)value;
                p = end;
            }
            ++count;
            continue;
        }

        /* 两字符运算符 */
        if (p[0] == '<' && p[1] == '=') { set_token(&tokens[count++], Y_LESSEQ); p += 2; continue; }
        if (p[0] == '>' && p[1] == '=') { set_token(&tokens[count++], Y_GREATEQ); p += 2; continue; }
        if (p[0] == '=' && p[1] == '=') { set_token(&tokens[count++], Y_EQ); p += 2; continue; }
        if (p[0] == '!' && p[1] == '=') { set_token(&tokens[count++], Y_NOTEQ); p += 2; continue; }
        if (p[0] == '&' && p[1] == '&') { set_token(&tokens[count++], Y_AND); p += 2; continue; }
        if (p[0] == '|' && p[1] == '|') { set_token(&tokens[count++], Y_OR); p += 2; continue; }

        /* 单字符运算符 / 分隔符 */
        {
            int token = -1;
            switch (*p) {
            case '+': token = Y_ADD; break;
            case '-': token = Y_SUB; break;
            case '*': token = Y_MUL; break;
            case '/': token = Y_DIV; break;
            case '%': token = Y_MODULO; break;
            case '<': token = Y_LESS; break;
            case '>': token = Y_GREAT; break;
            case '!': token = Y_NOT; break;
            case '=': token = Y_ASSIGN; break;
            case '(': token = Y_LPAR; break;
            case ')': token = Y_RPAR; break;
            case '{': token = Y_LBRACKET; break;
            case '}': token = Y_RBRACKET; break;
            case '[': token = Y_LSQUARE; break;
            case ']': token = Y_RSQUARE; break;
            case ',': token = Y_COMMA; break;
            case ';': token = Y_SEMICOLON; break;
            default: break;
            }
            if (token >= 0) {
                set_token(&tokens[count++], token);
                ++p;
                continue;
            }
        }

        fprintf(stderr, "lex error: unexpected character '%c' (0x%02x)\n", *p, (unsigned char)*p);
        return -1;
    }

    return count;
}
