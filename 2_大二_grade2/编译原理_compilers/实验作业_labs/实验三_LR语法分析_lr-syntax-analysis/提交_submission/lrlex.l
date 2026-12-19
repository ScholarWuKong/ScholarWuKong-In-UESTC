%{
/*
 * 实验三 LR 语法分析：SysY 词法分析器（Flex）
 *
 * 相对参考实现 lrlex.l 的修复：
 *   1. 标识符名字原先 malloc(sizeof(yytext))，只分配了指针大小 8 字节，
 *      长标识符会堆溢出（参考实现在实验一数据上 29 个用例 SIGABRT）。改为 strlen+1。
 *   2. 浮点字面量原先 return num_FLOAT 时未给 yylval.fValue 赋值；现用 strtod 赋值。
 *      并补充十进制指数、十六进制浮点、前导/尾随小数点等 SysY/C99 写法。
 *   3. 整数支持十进制、八进制（0[0-7]+）、十六进制（0x...）；数字不再吞掉正负号
 *      （参考实现的 [+-]?0 会把 a-0 中的 -0 当成一个整数，导致 a-0 语法错误）。
 *   4. 增加 C 风格块注释（斜杠星号开头、星号斜杠结尾）支持，
 *      实验一 45/68/75/80/81 等样例使用了块注释。
 *   5. 增加 \r 空白、非法字符报错（返回 Y_ERROR 并写 stderr，不再静默 ECHO 到 stdout）。
 *   6. 使用 %option noyywrap noinput nounput yylineno，消除 yywrap 及未用函数告警，
 *      并为语法/词法错误提供行号。
 *
 * 注意：本文件顶部注释里不能出现连续的 “* /” 结束符，故块注释说明中写作 * /。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "lrparser.tab.h"

extern int yylineno;

/* 词法错误计数：供 main.c 在 yyparse() 结束后判断是否需要以非 0 退出码失败。
 * 例如文件末尾出现未闭合的块注释时，语法分析器可能已接受前面的完整程序并返回 0。 */
int lexical_errors = 0;
%}

%option noyywrap noinput nounput yylineno

white       [ \t\r\n]+
id          [A-Za-z_][A-Za-z0-9_]*
int_dec     [1-9][0-9]*
int_oct     0[0-7]+
int_hex     0[xX][0-9A-Fa-f]+
float_dec   ([0-9]+\.[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?
float_exp   [0-9]+[eE][+-]?[0-9]+
float_hex   0[xX]([0-9A-Fa-f]+\.[0-9A-Fa-f]*|\.[0-9A-Fa-f]+|[0-9A-Fa-f]+)[pP][+-]?[0-9]+

%x COMMENT

%%
{white}                 { /* 空白、换行、制表符、回车 */ }
"//".*                  { /* 单行注释（含行尾注释，到行尾或文件尾） */ }
"/*"                    { BEGIN(COMMENT); }
<COMMENT>"*/"           { BEGIN(INITIAL); }
<COMMENT>.              { /* 块注释内容 */ }
<COMMENT>\n             { /* 块注释内换行，yylineno 自动计数 */ }
<COMMENT><<EOF>>        { fprintf(stderr, "error: unterminated block comment at line %d\n", yylineno);
                          lexical_errors++; yyterminate(); }

{float_hex}             { yylval.fValue = (float)strtod(yytext, NULL); return num_FLOAT; }
{float_dec}             { yylval.fValue = (float)strtod(yytext, NULL); return num_FLOAT; }
{float_exp}             { yylval.fValue = (float)strtod(yytext, NULL); return num_FLOAT; }
{int_hex}               { yylval.iValue = (int)strtol(yytext, NULL, 16); return num_INT; }
{int_oct}               { yylval.iValue = (int)strtol(yytext, NULL, 8); return num_INT; }
0                       { yylval.iValue = 0; return num_INT; }
{int_dec}               { yylval.iValue = (int)strtol(yytext, NULL, 10); return num_INT; }

{id} {
    if (strcmp(yytext, "int") == 0)          { yylval.iValue = Y_INT;   return Y_INT; }
    else if (strcmp(yytext, "float") == 0)   { yylval.iValue = Y_FLOAT; return Y_FLOAT; }
    else if (strcmp(yytext, "void") == 0)    { yylval.iValue = Y_VOID;  return Y_VOID; }
    else if (strcmp(yytext, "const") == 0)   { yylval.iValue = Y_CONST; return Y_CONST; }
    else if (strcmp(yytext, "if") == 0)      { return Y_IF; }
    else if (strcmp(yytext, "else") == 0)    { return Y_ELSE; }
    else if (strcmp(yytext, "while") == 0)   { return Y_WHILE; }
    else if (strcmp(yytext, "break") == 0)   { return Y_BREAK; }
    else if (strcmp(yytext, "continue") == 0){ return Y_CONTINUE; }
    else if (strcmp(yytext, "return") == 0)  { return Y_RETURN; }
    else {
        /* 修复参考实现的堆溢出：按实际长度 + 1 分配，并复制结尾 '\0'。 */
        char *name = (char *)malloc(strlen(yytext) + 1);
        if (name == NULL) {
            fprintf(stderr, "error: out of memory while copying identifier\n");
            exit(EXIT_FAILURE);
        }
        strcpy(name, yytext);
        yylval.name = name;
        return Y_ID;
    }
}

"+"  { yylval.iValue = Y_ADD;    return Y_ADD; }
"-"  { yylval.iValue = Y_SUB;    return Y_SUB; }
"*"  { yylval.iValue = Y_MUL;    return Y_MUL; }
"/"  { yylval.iValue = Y_DIV;    return Y_DIV; }
"%"  { yylval.iValue = Y_MODULO; return Y_MODULO; }
"<"  { yylval.iValue = Y_LESS;   return Y_LESS; }
"<=" { yylval.iValue = Y_LESSEQ; return Y_LESSEQ; }
">"  { yylval.iValue = Y_GREAT;  return Y_GREAT; }
">=" { yylval.iValue = Y_GREATEQ;return Y_GREATEQ; }
"!=" { yylval.iValue = Y_NOTEQ;  return Y_NOTEQ; }
"==" { yylval.iValue = Y_EQ;     return Y_EQ; }
"!"  { yylval.iValue = Y_NOT;    return Y_NOT; }
"&&" { yylval.iValue = Y_AND;    return Y_AND; }
"||" { yylval.iValue = Y_OR;     return Y_OR; }
"="  { yylval.iValue = Y_ASSIGN; return Y_ASSIGN; }

"("  { return Y_LPAR; }
")"  { return Y_RPAR; }
"{"  { return Y_LBRACKET; }
"}"  { return Y_RBRACKET; }
"["  { return Y_LSQUARE; }
"]"  { return Y_RSQUARE; }
";"  { return Y_SEMICOLON; }
","  { return Y_COMMA; }

. {
    fprintf(stderr, "error: lexical error: unexpected character '%c' (0x%02X) at line %d\n",
            (unsigned char)yytext[0], (unsigned char)yytext[0], yylineno);
    lexical_errors++;
    return Y_ERROR;
}

%%

void yyerror(const char *msg)
{
    fprintf(stderr, "error: %s at line %d\n", msg, yylineno);
}
