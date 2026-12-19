/*
 * 本地测试 harness 的驱动程序（仅测试用，不属于提交源码）。
 *
 * 用法：rd_driver --mode MODE [源文件]
 *   MODE = stmt      ：从第一个记号起调用 rd_stmt()，要求恰好消费完全部记号；
 *          relexp    ：从第一个记号起调用 rd_relexp()，要求恰好消费完全部记号；
 *          callparas ：从第一个记号起调用 rd_call_paras()，要求恰好消费完全部记号；
 *          program   ：跳过函数头（直到第一个 '{'），从 '{' 起调用 rd_stmt()
 *                      解析函数体（Block），要求恰好消费完全部记号。
 *   省略源文件时从标准输入读取。
 *
 * 输出：成功时向 stdout 打印规范化的语法树 S 表达式并返回 0；
 *       失败时向 stderr 打印错误位置并返回 1。
 *
 * 规范 S 表达式记号：
 *   (INT n) (FLOAT x) (REF id) (REF id (SUBS ...))
 *   (BIN op left right) (UNARY op operand) (CALL f arg ...)
 *   (IF cond then [else]) (WHILE cond body) (RETURN [expr])
 *   (BREAK) (CONTINUE) (BLOCK item ...) (ARGS arg ...) (NIL)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "harness.h"

past rd_relexp(void);
past rd_call_paras(void);
past rd_stmt(void);

static const char *op_text(int op)
{
    switch (op) {
    case Y_ADD: return "+";
    case Y_SUB: return "-";
    case Y_MUL: return "*";
    case Y_DIV: return "/";
    case Y_MODULO: return "%";
    case Y_LESS: return "<";
    case Y_LESSEQ: return "<=";
    case Y_GREAT: return ">";
    case Y_GREATEQ: return ">=";
    case Y_EQ: return "==";
    case Y_NOTEQ: return "!=";
    case Y_AND: return "&&";
    case Y_OR: return "||";
    case Y_NOT: return "!";
    case Y_ASSIGN: return "=";
    case '=': return "=";
    default: return "?";
    }
}

static void dump_chain(past node);

static void dump_node(past node)
{
    past child;

    if (node == NULL) {
        fputs("(NIL)", stdout);
        return;
    }

    switch (node->nodeType) {
    case INTEGER_LITERAL:
        printf("(INT %d)", node->ivalue);
        break;
    case FLOATING_LITERAL:
        printf("(FLOAT %g)", (double)node->fvalue);
        break;
    case DECL_REF_EXPR:
        printf("(REF %s", node->svalue != NULL ? node->svalue : "?");
        if (node->left != NULL) {
            fputs(" (SUBS", stdout);
            for (child = node->left; child != NULL; child = child->next) {
                fputc(' ', stdout);
                if (child->nodeType == ARRAY_SUBSCRIPT_EXPR) {
                    dump_node(child->left);
                } else {
                    dump_node(child);
                }
            }
            fputc(')', stdout);
        }
        fputc(')', stdout);
        break;
    case BINARY_OPERATOR:
        printf("(BIN %s ", op_text(node->ivalue));
        dump_node(node->left);
        fputc(' ', stdout);
        dump_node(node->right);
        fputc(')', stdout);
        break;
    case UNARY_OPERATOR:
        printf("(UNARY %s ", op_text(node->ivalue));
        dump_node(node->right);
        fputc(')', stdout);
        break;
    case CALL_EXPR:
        printf("(CALL %s", node->svalue != NULL ? node->svalue : "?");
        for (child = node->left; child != NULL; child = child->next) {
            fputc(' ', stdout);
            dump_node(child);
        }
        fputc(')', stdout);
        break;
    case IF_STMT:
        fputs("(IF ", stdout);
        dump_node(node->if_cond);
        fputc(' ', stdout);
        dump_node(node->left);
        if (node->right != NULL) {
            fputc(' ', stdout);
            dump_node(node->right);
        }
        fputc(')', stdout);
        break;
    case WHILE_STMT:
        fputs("(WHILE ", stdout);
        dump_node(node->left);
        fputc(' ', stdout);
        dump_node(node->right);
        fputc(')', stdout);
        break;
    case RETURN_STMT:
        fputs("(RETURN", stdout);
        if (node->left != NULL) {
            fputc(' ', stdout);
            dump_node(node->left);
        }
        fputc(')', stdout);
        break;
    case BREAK_STMT:
        fputs("(BREAK)", stdout);
        break;
    case CONTINUE_STMT:
        fputs("(CONTINUE)", stdout);
        break;
    case COMPOUND_STMT:
        fputs("(BLOCK", stdout);
        for (child = node->left; child != NULL; child = child->next) {
            fputc(' ', stdout);
            dump_node(child);
        }
        fputc(')', stdout);
        break;
    case ARRAY_SUBSCRIPT_EXPR:
        fputs("(SUB ", stdout);
        dump_node(node->left);
        fputc(')', stdout);
        break;
    default:
        printf("(NODE type=%d ivalue=%d)", (int)node->nodeType, node->ivalue);
        break;
    }
}

static void dump_chain(past node)
{
    for (; node != NULL; node = node->next) {
        dump_node(node);
        if (node->next != NULL) {
            fputc(' ', stdout);
        }
    }
}

static char *read_all(FILE *fp)
{
    size_t cap = 4096;
    size_t len = 0;
    char *buf = (char *)malloc(cap);
    if (buf == NULL) {
        return NULL;
    }
    for (;;) {
        size_t n;
        if (len + 2048 >= cap) {
            cap *= 2;
            char *nb = (char *)realloc(buf, cap);
            if (nb == NULL) {
                free(buf);
                return NULL;
            }
            buf = nb;
        }
        n = fread(buf + len, 1, 2048, fp);
        len += n;
        if (n < 2048) {
            break;
        }
    }
    buf[len] = '\0';
    return buf;
}

static void usage(const char *prog)
{
    fprintf(stderr, "usage: %s --mode stmt|relexp|callparas|program [file]\n", prog);
}

int main(int argc, char **argv)
{
    const char *mode = NULL;
    const char *path = NULL;
    int i;
    FILE *fp = stdin;
    char *source;
    TokenType *tokens;
    int count;
    past root = NULL;
    const char *parse_error_msg = NULL;
    int first_token = 0;

    for (i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--mode") == 0 && i + 1 < argc) {
            mode = argv[++i];
        } else if (strncmp(argv[i], "--mode=", 7) == 0) {
            mode = argv[i] + 7;
        } else if (path == NULL) {
            path = argv[i];
        } else {
            usage(argv[0]);
            return 2;
        }
    }
    if (mode == NULL) {
        usage(argv[0]);
        return 2;
    }
    if (path != NULL) {
        fp = fopen(path, "rb");
        if (fp == NULL) {
            fprintf(stderr, "cannot open %s\n", path);
            return 2;
        }
    }
    source = read_all(fp);
    if (path != NULL) {
        fclose(fp);
    }
    if (source == NULL) {
        fprintf(stderr, "out of memory\n");
        return 2;
    }

    tokens = (TokenType *)calloc(RD_MAX_TOKENS, sizeof(TokenType));
    if (tokens == NULL) {
        fprintf(stderr, "out of memory\n");
        free(source);
        return 2;
    }
    count = rd_lex(source, tokens, RD_MAX_TOKENS);
    if (count < 0) {
        free(source);
        free(tokens);
        return 1;
    }
    /* 注意：Y_ID 记号的 svalue 直接指向 source，source 必须活到解析/输出结束。 */
    rd_install_tokens(tokens, count);
    free(tokens);
    first_token = (int)cur_token.token;

    if (strcmp(mode, "stmt") == 0) {
        root = rd_stmt();
    } else if (strcmp(mode, "relexp") == 0) {
        root = rd_relexp();
    } else if (strcmp(mode, "callparas") == 0) {
        root = rd_call_paras();
    } else if (strcmp(mode, "program") == 0) {
        int start = -1;
        for (i = 0; i < rd_token_count; ++i) {
            if (rd_all_tokens[i].token == Y_LBRACKET) {
                start = i;
                break;
            }
        }
        if (start < 0) {
            fprintf(stderr, "parse error: no function body '{' found\n");
            return 1;
        }
        set_cur_tok_index(start);
        root = rd_stmt();
    } else {
        usage(argv[0]);
        return 2;
    }

    if (rd_parse_error != 0) {
        parse_error_msg = "parse error: syntax error recorded by harness";
    } else if (cur_token.token != 0) {
        parse_error_msg = "parse error: trailing tokens were not consumed";
    } else if (root == NULL && !(strcmp(mode, "stmt") == 0 && first_token == Y_SEMICOLON)) {
        /* 空语句 ';' 按参考实现约定返回 NULL；其余模式返回 NULL 一律按解析失败处理。 */
        parse_error_msg = "parse error: no syntax tree was produced";
    }

    if (parse_error_msg != NULL) {
        if (cur_token.token != 0) {
            fprintf(stderr, "%s (token index %d, token %d", parse_error_msg,
                    get_cur_tok_index(), (int)cur_token.token);
            if (cur_token.token == Y_ID && cur_token.attr.svalue != NULL) {
                fprintf(stderr, ", near '%s'", cur_token.attr.svalue);
            }
            fprintf(stderr, ")\n");
        } else {
            fprintf(stderr, "%s (at end of input)\n", parse_error_msg);
        }
        return 1;
    }

    if (strcmp(mode, "callparas") == 0) {
        fputs("(ARGS", stdout);
        if (root != NULL) {
            fputc(' ', stdout);
            dump_chain(root);
        }
        fputs(")\n", stdout);
    } else {
        dump_node(root);
        fputc('\n', stdout);
    }
    return 0;
}
