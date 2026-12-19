#include <stdio.h>

#include "ast.h"

extern int yyparse(void);
extern FILE *yyin;
extern int lexical_errors;   /* 定义在 lrlex.l：词法错误计数 */

/*
 * 用法：
 *     ./lrparser < source.sy      （题面要求：从标准输入读入源代码）
 *     ./lrparser source.sy        （可选便捷方式）
 *
 * 退出码：0 = 语法分析成功并输出 AST；1 = 词法/语法错误；2 = 用法或文件打开错误。
 * 与参考实现不同：参考实现忽略 yyparse() 的返回值、出错后仍调用 showAst 并返回 0；
 * 本实现只在成功时输出 AST，并让调用方/脚本能通过退出码区分失败。
 */
int main(int argc, char **argv)
{
    if (argc > 2) {
        fprintf(stderr, "usage: %s [source.sy]\n", argv[0]);
        return 2;
    }
    if (argc == 2) {
        yyin = fopen(argv[1], "rb");
        if (yyin == NULL) {
            perror(argv[1]);
            return 2;
        }
    }

    int rc = yyparse();

    if (argc == 2)
        fclose(yyin);

    if (rc != 0 || lexical_errors != 0)
        return 1;

    showAst(node, 0, false);
    return 0;
}
