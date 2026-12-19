#include "genllvm.h"
#include <stdio.h>
#include <string.h>
#include "ast.h"

ast *ast_root;
int parse_error = 0;
extern int lex_error_count;
extern FILE *yyin;
extern int yyparse(void);

static void print_usage(const char *prog)
{
    fprintf(stderr, "Usage: %s [source.c]\n", prog);
    fprintf(stderr, "  Read C source from source.c, or from standard input when no file is given.\n");
    fprintf(stderr, "  LLVM IR is written to standard output.\n");
}

int main(int argc, char **argv)
{
    const char *path = NULL;

    if (argc > 2) {
        print_usage(argv[0]);
        return 2;
    }
    if (argc == 2) {
        if (strcmp(argv[1], "-h") == 0 || strcmp(argv[1], "--help") == 0) {
            print_usage(argv[0]);
            return 0;
        }
        path = argv[1];
        yyin = fopen(path, "r");
        if (yyin == NULL) {
            fprintf(stderr, "Error: cannot open input file '%s'\n", path);
            return 2;
        }
    }

    int status = yyparse();

    if (yyin != NULL && path != NULL) {
        fclose(yyin);
        yyin = NULL;
    }

    if (status != 0 || parse_error != 0 || lex_error_count != 0) {
        fprintf(stderr, "Compilation failed: %d syntax error(s), %d lexical error(s).\n",
                parse_error, lex_error_count);
        return 1;
    }
    if (ast_root == NULL) {
        fprintf(stderr, "Compilation failed: empty input.\n");
        return 1;
    }

    genllvm(ast_root);
    return 0;
}
