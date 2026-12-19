/*
 * 本地测试 harness：按题面接口重建“平台提供”的那一部分函数（仅测试用，不属于提交源码）。
 *
 * 题面说明 Block、ArraySubscripts 以及 newAstNode/newInt/advance 等由平台提供，
 * 但官方 rdlab2.h 与库未随实验资料提供。本文件按 sysy.y 的产生式和
 * 题面/PPT 给出的接口重建一份可审计的实现，用于本地编译运行提交的 rd_parser.c：
 *
 *   - advance()/get_cur_tok_index()/set_cur_tok_index()/cur_token：记号游标；
 *   - newAstNode()/newInt()/newID()：AST 结点分配与基本构造；
 *   - rd_array_subscripts()：ArraySubscripts -> '[' Exp ']' ArraySubscripts | '[' Exp ']'
 *       进入时 cur_token 为 '['，消费完整产生式；多个下标用 next 串联，
 *       每个结点 nodeType=ARRAY_SUBSCRIPT_EXPR、left=下标表达式；
 *   - rd_block()：Block -> '{' BlockItems '}'，进入时 cur_token 为 '{'，
 *       消费到匹配的 '}' 为止；块内语句调用提交实现的 rd_stmt()，
 *       简单局部声明（int/float/const，可带数组维数与初始化）由本文件消费，
 *       不生成 AST 结点（只为本 harness 的整程序用例服务）。
 *
 * 注意：题目未给出官方 rd_block/rd_array_subscripts 的调用约定。本 harness 采用与
 * 非终结符产生式最直接的约定（进入时分别在 '{' 和 '[' 上）。提交实现按此约定调用；
 * 若官方库另有一套约定，需要按官方实现调整这两处调用（详见 README）。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "harness.h"

/* 提交实现中提供的函数（不在 rdlab2.h 中声明，由提交实现导出）。 */
past rd_add_exp(void);
past rd_stmt(void);

TokenType rd_all_tokens[RD_MAX_TOKENS];
int rd_token_count = 0;
int rd_parse_error = 0;

TokenType cur_token;
int cur_token_num = 0;

void rd_install_tokens(const TokenType *tokens, int count)
{
    int i;
    if (count < 0) {
        count = 0;
    }
    if (count > RD_MAX_TOKENS - 1) {
        count = RD_MAX_TOKENS - 1;
    }
    for (i = 0; i < count; ++i) {
        rd_all_tokens[i] = tokens[i];
    }
    memset(&rd_all_tokens[count], 0, sizeof(TokenType));
    rd_all_tokens[count].token = (enum yytokentype)0;
    rd_token_count = count + 1;
    rd_parse_error = 0;
    set_cur_tok_index(0);
}

/* -------------------------- 记号游标 -------------------------- */

void set_cur_tok_index(int ind)
{
    if (ind < 0) {
        ind = 0;
    }
    if (ind >= rd_token_count) {
        ind = rd_token_count - 1;
    }
    cur_token_num = ind;
    cur_token = rd_all_tokens[ind];
}

int get_cur_tok_index(void)
{
    return cur_token_num;
}

TokenType advance(void)
{
    if (cur_token_num < rd_token_count - 1) {
        ++cur_token_num;
    }
    cur_token = rd_all_tokens[cur_token_num];
    return cur_token;
}

/* -------------------------- AST 基本构造 -------------------------- */

past newAstNode(void)
{
    past node = (past)calloc(1, sizeof(ast));
    if (node == NULL) {
        fprintf(stderr, "run out of memory.\n");
        exit(2);
    }
    return node;
}

past newInt(int value)
{
    past node = newAstNode();
    node->nodeType = INTEGER_LITERAL;
    node->ivalue = value;
    return node;
}

past newID(char *value)
{
    past node = newAstNode();
    node->nodeType = DECL_REF_EXPR;
    node->svalue = value;
    return node;
}

/* -------------------------- ArraySubscripts -------------------------- */

past rd_array_subscripts(void)
{
    past head = NULL;
    past tail = NULL;

    while (cur_token.token == Y_LSQUARE) {
        advance();
        past index = rd_add_exp();
        if (index == NULL || cur_token.token != Y_RSQUARE) {
            rd_parse_error = 1;
            break;
        }
        advance();

        past sub = newAstNode();
        sub->nodeType = ARRAY_SUBSCRIPT_EXPR;
        sub->left = index;
        if (tail != NULL) {
            tail->next = sub;
        } else {
            head = sub;
        }
        tail = sub;
    }
    return head;
}

/* -------------------------- 局部声明（仅 harness 的 Block 用） -------------------------- */

static int skip_initializer(void);

static int skip_initializer(void)
{
    if (cur_token.token != Y_LBRACKET) {
        return 0;
    }
    advance();
    if (cur_token.token == Y_RBRACKET) {
        advance();
        return 1;
    }
    for (;;) {
        if (cur_token.token == Y_LBRACKET) {
            if (!skip_initializer()) {
                return 0;
            }
        } else {
            past expr = rd_add_exp();
            if (expr == NULL) {
                return 0;
            }
        }
        if (cur_token.token == Y_COMMA) {
            advance();
            continue;
        }
        break;
    }
    if (cur_token.token != Y_RBRACKET) {
        return 0;
    }
    advance();
    return 1;
}

/* 消费一条简单局部声明（int/float/const ... ;），不生成 AST 结点。
 * 返回 1 成功、0 失败。仅用于本 harness 的整程序 / 块用例。 */
static int rd_local_decl(void)
{
    if (cur_token.token == Y_CONST) {
        advance();
    }
    if (cur_token.token != Y_INT && cur_token.token != Y_FLOAT) {
        return 0;
    }
    advance();

    for (;;) {
        if (cur_token.token != Y_ID) {
            return 0;
        }
        advance();

        while (cur_token.token == Y_LSQUARE) {
            advance();
            past dim = rd_add_exp();
            if (dim == NULL || cur_token.token != Y_RSQUARE) {
                return 0;
            }
            advance();
        }

        if (cur_token.token == Y_ASSIGN) {
            advance();
            if (cur_token.token == Y_LBRACKET) {
                if (!skip_initializer()) {
                    return 0;
                }
            } else {
                past init = rd_add_exp();
                if (init == NULL) {
                    return 0;
                }
            }
        }

        if (cur_token.token == Y_COMMA) {
            advance();
            continue;
        }
        break;
    }

    if (cur_token.token != Y_SEMICOLON) {
        return 0;
    }
    advance();
    return 1;
}

/* -------------------------- Block -------------------------- */

past rd_block(void)
{
    past head = NULL;
    past tail = NULL;

    if (cur_token.token != Y_LBRACKET) {
        rd_parse_error = 1;
        return NULL;
    }
    advance();

    while (cur_token.token != Y_RBRACKET && cur_token.token != 0) {
        if (cur_token.token == Y_SEMICOLON) {   /* 空语句：跳过 */
            advance();
            continue;
        }
        if (cur_token.token == Y_INT || cur_token.token == Y_FLOAT || cur_token.token == Y_CONST) {
            if (!rd_local_decl()) {
                rd_parse_error = 1;
                break;
            }
            continue;
        }

        int before = get_cur_tok_index();
        past item = rd_stmt();
        if (item == NULL) {
            if (get_cur_tok_index() == before) {
                rd_parse_error = 1;             /* 没有前进：语法错误 */
                break;
            }
            continue;                           /* 空语句：已消费，无结点 */
        }
        if (head == NULL) {
            head = item;
        } else {
            tail->next = item;
        }
        tail = item;
    }

    if (cur_token.token == Y_RBRACKET) {
        advance();
    } else {
        rd_parse_error = 1;
    }

    past block = newAstNode();
    block->nodeType = COMPOUND_STMT;
    block->left = head;
    return block;
}
