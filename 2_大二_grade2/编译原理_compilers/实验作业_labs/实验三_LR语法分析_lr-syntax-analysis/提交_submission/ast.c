#include "ast.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "lrparser.tab.h"

/* 语法树根结点：lrparser.y 在归约 CompUnits 时赋值，main.c 调用 showAst(node, 0, false)。 */
past node = NULL;

/* ------------------------------------------------------------------ */
/* 输出：题面给出的 showAst / showToken 参考实现                       */
/* ------------------------------------------------------------------ */

void showAst(past node, int nest, bool use_blank)
{
    if (node == NULL)
        return;
    if (use_blank) {
        for (int i = 0; i < nest; i++)
            printf("    ");
    } else {
        printf("%d", nest);
    }
    switch (node->nodeType) {
    case INTEGER_LITERAL:
        printf("%s %d\n", "INTEGER_LITERAL", node->ivalue);
        break;
    case FLOATING_LITERAL:
        /* 题面给出的 showAst 参考实现没有列出 FLOATING_LITERAL（会落到 NOT Implemented）；
         * 本实现按旧模板 ast.c 的 %f 风格补充该分支，其余所有分支保持题面原样。 */
        printf("%s %f\n", "FLOATING_LITERAL", node->fvalue);
        break;
    case BINARY_OPERATOR:
        printf("%s ", "BINARY_OPERATOR");
        showToken(node->ivalue);
        printf("\n");
        break;
    case UNARY_OPERATOR:
        printf("%s ", "UNARY_OPERATOR");
        showToken(node->ivalue);
        printf("\n");
        break;
    case FUNCTION_DECL:
        printf("%s '%s'\n", "FUNCTION_DECL", node->svalue);
        break;
    case CALL_EXPR:
        printf("%s\n", "CALL_EXPR");
        break;
    case COMPOUND_STMT:
        printf("%s\n", "COMPOUND_STMT");
        break;
    case DECL_STMT:
        printf("%s\n", "DECL_STMT");
        break;
    case VARIABLE_REF:
        printf("%s\n", "VARIABLE_REF");
        break;
    case PARM_DECL:
        printf("%s '%s'\n", "PARM_DECL", node->svalue);
        break;
    case VAR_DECL:
        printf("%s: '%s'\n", "VAR_DECL", node->svalue);
        break;
    case DECL_REF_EXPR:
        printf("%s: '%s'\n", "DECL_REF_EXPR", node->svalue);
        break;
    case RETURN_STMT:
        printf("%s\n", "RETURN_STMT");
        break;
    case WHILE_STMT:
        printf("%s\n", "WHILE_STMT");
        break;
    case BREAK_STMT:
        printf("%s\n", "BREAK_STMT");
        break;
    case CONTINUE_STMT:
        printf("%s\n", "CONTINUE_STMT");
        break;
    case IF_STMT:
        printf("%s\n", "IF_STMT");
        showAst(node->if_cond, nest + 1, use_blank);
        break;
    case INIT_LIST_EXPR:
        printf("%s\n", "INIT_LIST_EXPR");
        break;
    case ARRAY_SUBSCRIPT_EXPR:
        printf("%s\n", "ARRAY_SUBSCRIPT_EXPR");
        break;
    case PAREN_EXPR:
        printf("%s\n", "PAREN_EXPR");
        break;
    default:
        printf("%s\n", "NOT Implemented");
        break;
    }
    showAst(node->left, nest + 1, use_blank);
    showAst(node->right, nest + 1, use_blank);
    showAst(node->next, nest, use_blank);
}

void showToken(int Token)
{
    switch (Token) {
    case Y_INT:
        printf("%s", "INTEGER");
        break;
    case Y_FLOAT:
        printf("%s", "FLOAT");
        break;
    case Y_CONST:
        printf("%s", "CONST");
        break;
    case Y_ADD:
    case '+':
        printf("'%c'", '+');
        break;
    case Y_SUB:
    case '-':
        printf("'%c'", '-');
        break;
    case Y_MUL:
    case '*':
        printf("'%c'", '*');
        break;
    case Y_DIV:
        printf("'%c'", '/');
        break;
    case Y_MODULO:
    case '%':
        printf("'%c'", '%');
        break;
    case Y_LESS:
    case '<':
        printf("'%c'", '<');
        break;
    case Y_LESSEQ:
        printf("'%s'", "<=");
        break;
    case Y_GREAT:
    case '>':
        printf("'%c'", '>');
        break;
    case Y_GREATEQ:
        printf("'%s'", ">=");
        break;
    case Y_NOTEQ:
        printf("'%s'", "!=");
        break;
    case Y_EQ:
        printf("'%s'", "==");
        break;
    case Y_NOT:
    case '!':
        printf("'%c'", '!');
        break;
    case Y_AND:
        printf("'%s'", "&&");
        break;
    case Y_OR:
        printf("'%s'", "||");
        break;
    case Y_ASSIGN:
    case '=':
        printf("'%c'", '=');
        break;
    default:
        break;
    }
}

/* ------------------------------------------------------------------ */
/* 基础结点构造                                                       */
/* ------------------------------------------------------------------ */

past newAstNode(void)
{
    past p = (past)calloc(1, sizeof(ast));
    if (p == NULL) {
        fprintf(stderr, "error: out of memory\n");
        exit(EXIT_FAILURE);
    }
    return p;
}

/* 仅作为“名字 -> svalue”的临时载体；真正的 AST 结点由 newVarDef/newFuncDef 等建立。 */
past newIDNode(char *value)
{
    past p = newAstNode();
    p->nodeType = NOT_IMPLEMENTED;
    p->svalue = value;
    return p;
}

past newInt(int value)
{
    past p = newAstNode();
    p->nodeType = INTEGER_LITERAL;
    p->ivalue = value;
    return p;
}

past newFloat(float value)
{
    past p = newAstNode();
    p->nodeType = FLOATING_LITERAL;
    p->fvalue = value;
    return p;
}

/* 把 older 接到 younger 链表末尾并返回 younger。
 * 参考实现没有处理 NULL，空语句 `;` 产生的 NULL 会在这里解引用，导致 SIGSEGV；
 * 本实现把 NULL 当作空链表处理。 */
past newNextNode(past younger, past older)
{
    if (younger == NULL)
        return older;
    if (older == NULL)
        return younger;
    past last = younger;
    while (last->next != NULL)
        last = last->next;
    last->next = older;
    return younger;
}

/* ------------------------------------------------------------------ */
/* 各类结点构造                                                       */
/* ------------------------------------------------------------------ */

past newDeclStmt(int nodetype, past specified)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = specified;
    return p;
}

past newConstInitVal(int nodetype, past specified)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = specified;
    return p;
}

past newVarDef(int nodetype, past id, past val, int flag)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->right = val;
    p->ivalue = flag;
    p->svalue = id->svalue;
    return p;
}

past newInitVal(int nodetype, past specified, float flag)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = specified;
    p->fvalue = flag;
    return p;
}

past newFuncDef(int nodetype, past id, past params, past body)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = params;
    p->right = body;
    p->svalue = id->svalue;
    return p;
}

past newFuncParam(int nodetype, past id, past behind)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->svalue = id->svalue;
    p->left = behind;
    return p;
}

past newCompoundStmt(int nodetype, past body)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = body;
    return p;
}

past newWhileStmt(int nodetype, past cond, past body)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = cond;
    p->right = body;
    return p;
}

past newIfStmt(int nodetype, past if_cond, past left, past right)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->if_cond = if_cond;
    p->left = left;
    p->right = right;
    return p;
}

past newBreakStmt(int nodetype)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    return p;
}

past newContinueStmt(int nodetype)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    return p;
}

past newReturnStmt(int nodetype, past body)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = body;
    return p;
}

past newDeclRefExp(int nodetype, past id)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->svalue = id->svalue;
    return p;
}

past newParenExp(int nodetype, past body)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = body;
    return p;
}

past newCallExp(int nodetype, past id, past body)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = id;
    p->right = body;
    return p;
}

past newUnaryExp(int nodetype, int opre, past body)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->ivalue = opre;
    p->left = body;
    return p;
}

past newBinaryOpre(int nodetype, int opre, past left, past right)
{
    past p = newAstNode();
    p->nodeType = nodetype;
    p->left = left;
    p->right = right;
    p->ivalue = opre;
    return p;
}

/* ------------------------------------------------------------------ */
/* 数组下标                                                           */
/* ------------------------------------------------------------------ */

/* 后缀结点：left 暂为 NULL，right 为下标表达式；形参维度中 right 可为 NULL。 */
past newSubscriptNode(past index)
{
    past p = newAstNode();
    p->nodeType = ARRAY_SUBSCRIPT_EXPR;
    p->left = NULL;
    p->right = index;
    return p;
}

/* 把后缀链表 [i][j][k] 折成左结合的下标树：
 *   s3(left=s2(left=s1(left=base, right=i), right=j), right=k)
 * 同时清掉后缀之间的 next 指针，避免 showAst 把左孩子当作兄弟重复输出。
 * 参考实现对 2 维结果正确、对 3 维及以上会把下标顺序弄乱。 */
past bindArraySubscripts(past base, past subscripts)
{
    past root = base;
    past s = subscripts;
    while (s != NULL) {
        past next = s->next;
        s->next = NULL;
        s->left = root;
        root = s;
        s = next;
    }
    return root;
}

/* ------------------------------------------------------------------ */
/* 常量求值与初始化列表分组                                           */
/* ------------------------------------------------------------------ */

/* 返回 -1 表示无法在编译期确定（含变量、除零、不支持的结构）。 */
int evalConstInt(past expr)
{
    if (expr == NULL)
        return -1;
    switch (expr->nodeType) {
    case INTEGER_LITERAL:
        return expr->ivalue;
    case PAREN_EXPR:
        return evalConstInt(expr->left);
    case UNARY_OPERATOR: {
        int v = evalConstInt(expr->left);
        if (v < 0)
            return -1;
        switch (expr->ivalue) {
        case Y_ADD:
            return v;
        case Y_SUB:
            return -v;
        case Y_NOT:
            return !v;
        default:
            return -1;
        }
    }
    case BINARY_OPERATOR: {
        int a = evalConstInt(expr->left);
        int b = evalConstInt(expr->right);
        if (a < 0 || b < 0)
            return -1;
        switch (expr->ivalue) {
        case Y_ADD:
            return a + b;
        case Y_SUB:
            return a - b;
        case Y_MUL:
            return a * b;
        case Y_DIV:
            return b == 0 ? -1 : a / b;
        case Y_MODULO:
            return b == 0 ? -1 : a % b;
        default:
            return -1;
        }
    }
    default:
        return -1;
    }
}

static void appendRow(past *head, past *tail, past row)
{
    row->next = NULL;
    if (*head == NULL) {
        *head = *tail = row;
    } else {
        (*tail)->next = row;
        *tail = row;
    }
}

/* 参考实现的 VarDef 初始化列表分组依赖全局 single_num / count / fvalue 标记，
 * 在“显式花括号子列表之后还有扁平元素”时会丢失元素（如 int c[2][8] = {{0,9}, 8, 3}），
 * 并且会把 fvalue==1 的浮点字面量误认成子列表。这里改为：
 *   - 用 nodeType == INIT_LIST_EXPR 识别显式花括号子列表；
 *   - 顺序扫描顶层元素，连续的普通元素每累计到“最内维长度”就包成一个 INIT_LIST_EXPR 行；
 *   - 显式子列表原样作为一行保留；若末尾不足一行也包成一行（不再丢元素）。
 * 只做最内层一维分组，与参考实现对外层显式花括号的保留方式一致。 */
past groupInitList(past init, past dims)
{
    if (init == NULL || init->nodeType != INIT_LIST_EXPR || init->left == NULL || dims == NULL)
        return init;

    past last = dims;
    while (last->next != NULL)
        last = last->next;
    int row = evalConstInt(last);
    if (row <= 0)
        return init;

    past head = NULL, tail = NULL;
    past runHead = NULL, runTail = NULL;
    int runCount = 0;

    past e = init->left;
    while (e != NULL) {
        past next = e->next;
        e->next = NULL;
        if (e->nodeType == INIT_LIST_EXPR) {
            if (runHead != NULL) {
                appendRow(&head, &tail, newInitVal(INIT_LIST_EXPR, runHead, 1));
                runHead = runTail = NULL;
                runCount = 0;
            }
            appendRow(&head, &tail, e);
        } else {
            if (runHead == NULL) {
                runHead = runTail = e;
            } else {
                runTail->next = e;
                runTail = e;
            }
            runCount++;
            if (runCount == row) {
                appendRow(&head, &tail, newInitVal(INIT_LIST_EXPR, runHead, 1));
                runHead = runTail = NULL;
                runCount = 0;
            }
        }
        e = next;
    }
    if (runHead != NULL)
        appendRow(&head, &tail, newInitVal(INIT_LIST_EXPR, runHead, 1));

    init->left = head;
    return init;
}
