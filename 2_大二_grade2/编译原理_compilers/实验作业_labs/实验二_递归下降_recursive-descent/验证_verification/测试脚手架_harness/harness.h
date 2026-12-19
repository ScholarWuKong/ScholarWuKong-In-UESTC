/*
 * 本地测试 harness 的私有头文件。
 * 仅用于 验证_verification/ 下的测试脚手架，不属于提交源码。
 */
#ifndef RD_HARNESS_H
#define RD_HARNESS_H

#include "rdlab2.h"

#define RD_MAX_TOKENS 8192

/* 词法分析结果（不含末尾的 EOF 记号）与解析器状态 */
extern TokenType rd_all_tokens[RD_MAX_TOKENS];
extern int rd_token_count;
extern int rd_parse_error;

/* 把 source 词法分析到 tokens，成功返回记号个数（>=0），失败返回 -1。 */
int rd_lex(const char *source, TokenType *tokens, int capacity);

/* 把词法结果装入全局记号数组，追加 EOF(token=0) 并把 cur_token 复位到 0 号。 */
void rd_install_tokens(const TokenType *tokens, int count);

#endif /* RD_HARNESS_H */
