/*
 * 实验二：递归下降语法分析 —— 学习注释版（rd_parser_annotated.c）
 *
 * 说明：本文件与同目录的 `rd_parser.c` 代码相同，只是保留了详细注释，
 *       方便对照理解；真正上传到 iCoding 的是无注释的 `rd_parser.c`。
 *
 * 本文件实现 SysY 子集（见实验目录中的 sysy.y）中与表达式、语句有关的递归下降
 * 分析函数。题面要求实现的三个对外接口为：
 *
 *     past rd_call_paras(void);   // CallParams
 *     past rd_relexp(void);       // RelExp
 *     past rd_stmt(void);         // Stmt
 *
 * 其余与表达式/语句相关的辅助函数（rd_add_exp、rd_mul_exp、rd_unary_exp 等）
 * 也一并给出。rd_block()、rd_array_subscripts()、newAstNode()、newInt()、
 * advance()、get_cur_tok_index()、set_cur_tok_index() 等由平台的 rdlab2 库提供
 * （声明见 rdlab2.h），本文件只调用、不重复定义。
 *
 * 语法树约定（与实验 PPT / 题面结构体一致）：
 *   - 并列关系用 next 串成单链表（函数实参、块内语句、数组下标等）；
 *   - if_cond 只用于 if 语句的条件；while 的条件放在 left，循环体放在 right；
 *   - if 语句：if_cond = 条件，left = then 分支，right = else 分支（无 else 为 NULL）；
 *   - 二元运算：nodeType = BINARY_OPERATOR，ivalue 保存运算符记号；
 *     赋值语句也用 BINARY_OPERATOR 表示，ivalue 取 Y_ASSIGN，left 为左值、right 为右值；
 *   - 一元运算：nodeType = UNARY_OPERATOR，ivalue 保存运算符记号，right 为操作数；
 *   - 变量引用：nodeType = DECL_REF_EXPR，svalue 保存标识符名，left 指向下标链表；
 *   - 函数调用：nodeType = CALL_EXPR，svalue 保存函数名，left 指向实参链表；
 *   - 整数字面量：INTEGER_LITERAL/ivalue；浮点字面量：FLOATING_LITERAL/fvalue。
 *
 * 关于结合方向（以 sysy.y 原文与参考实现为准）：
 *   - sysy.y 中 AddExp / MulExp 是左递归的（AddExp -> AddExp ('+'|'-') MulExp，
 *     MulExp -> MulExp ('*'|'/'|'%') UnaryExp），因此这里用 while 循环构造
 *     左结合树：a+b*c-d => -(+ (a, *(b,c)), d)，a-b-c => -( -(a,b), c )；
 *   - sysy.y 中 RelExp / EqExp / LAndExp / LOrExp 是右递归的
 *     （如 RelExp -> AddExp op RelExp），因此按右递归构造：a<b<c => <(a, <(b,c))；
 *   - 赋值结点的 ivalue 取 Y_ASSIGN（与参考实现、PLUS-WAVE 通过版一致）。
 *   附带的公开调试库 librdlab2.a 对 a+b*c-d 期望右结合树（根为 '+'）、对 while
 *   断言存在只接受 '=' 的判断笔误；本实现不迁就这两条旧断言，而按 sysy.y 与
 *   100 分参考实现的口径实现，详见 README 与实验报告的“已知口径差异”。
 */

#include "rdlab2.h"

/* ---- 供平台已实现函数（rd_block / rd_array_subscripts）回调的函数原型 ---- */
past newBinaryOper(int oper, past left, past right);
past newDeclRefExp(char *name, past left, past right);
past newWhileStmt(past condition, past body);
past newIfStmt(past condition, past ifBody, past elseBody);
past newBreakStmt(void);
past newContinueStmt(void);
past newReturnStmt(past left, past right);

past rd_add_exp(void);
past rd_mul_exp(void);
past rd_unary_exp(void);
past rd_primary_exp(void);
past rd_l_or_exp(void);
past rd_l_and_exp(void);
past rd_eq_exp(void);
past rd_call_paras(void);
past rd_relexp(void);
past rd_stmt(void);

/* ======================================================================== */
/* 一、语法树结点构造辅助                                                   */
/* ======================================================================== */

/* 创建一个二元运算结点：nodeType=BINARY_OPERATOR，ivalue=运算符记号。 */
past newBinaryOper(int oper, past left, past right)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = BINARY_OPERATOR;
        node->ivalue = oper;
        node->left = left;
        node->right = right;
    }
    return node;
}

/* 创建一个变量/标识符引用结点：nodeType=DECL_REF_EXPR，svalue=名字。
 * left 指向数组下标链表（无下标时为 NULL）。 */
past newDeclRefExp(char *name, past left, past right)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = DECL_REF_EXPR;
        node->svalue = name;
        node->left = left;
        node->right = right;
    }
    return node;
}

/* 创建一个 while 语句结点：left=条件，right=循环体。if_cond 保持 NULL。 */
past newWhileStmt(past condition, past body)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = WHILE_STMT;
        node->left = condition;
        node->right = body;
    }
    return node;
}

/* 创建一个 if 语句结点：if_cond=条件，left=then 分支，right=else 分支。 */
past newIfStmt(past condition, past ifBody, past elseBody)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = IF_STMT;
        node->if_cond = condition;
        node->left = ifBody;
        node->right = elseBody;
    }
    return node;
}

/* 创建一个 break 语句结点。 */
past newBreakStmt(void)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = BREAK_STMT;
    }
    return node;
}

/* 创建一个 continue 语句结点。 */
past newContinueStmt(void)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = CONTINUE_STMT;
    }
    return node;
}

/* 创建一个 return 语句结点：left=返回值表达式（return; 时为 NULL）。 */
past newReturnStmt(past left, past right)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = RETURN_STMT;
        node->left = left;
        node->right = right;
    }
    return node;
}

/* 一元运算结点（内部辅助）：UNARY_OPERATOR，right=操作数。 */
static past newUnaryOper(int oper, past operand)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = UNARY_OPERATOR;
        node->ivalue = oper;
        node->right = operand;
    }
    return node;
}

/* 函数调用结点（内部辅助）：CALL_EXPR，svalue=函数名，left=实参链表。 */
static past newCallExpr(char *name, past args)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = CALL_EXPR;
        node->svalue = name;
        node->left = args;
    }
    return node;
}

/* ======================================================================== */
/* 二、表达式（按优先级从低到高）                                           */
/* ======================================================================== */

/* RelExp: AddExp
 *       | AddExp ('<' | '>' | '<=' | '>=') RelExp
 * 按改写后的右递归文法实现：a < b < c => <(a, <(b, c))。 */
past rd_relexp(void)
{
    past left = rd_add_exp();
    if (left == NULL) {
        return NULL;
    }

    int oper = cur_token.token;
    if (oper == Y_LESS || oper == Y_LESSEQ || oper == Y_GREAT || oper == Y_GREATEQ) {
        advance();
        past right = rd_relexp();
        if (right == NULL) {
            return NULL;
        }
        return newBinaryOper(oper, left, right);
    }
    return left;
}

/* AddExp: MulExp
 *       | AddExp ('+' | '-') MulExp
 * sysy.y 中为左递归，这里用 while 循环实现左结合：
 *   a+b*c-d => -(+(a, *(b,c)), d)；a-b-c => -(-(a,b), c)。 */
past rd_add_exp(void)
{
    past left = rd_mul_exp();
    if (left == NULL) {
        return NULL;
    }

    while (cur_token.token == Y_ADD || cur_token.token == Y_SUB) {
        int oper = cur_token.token;
        advance();
        past right = rd_mul_exp();
        if (right == NULL) {
            return NULL;
        }
        left = newBinaryOper(oper, left, right);
    }
    return left;
}

/* MulExp: UnaryExp
 *       | MulExp ('*' | '/' | '%') UnaryExp
 * sysy.y 中为左递归，这里用 while 循环实现左结合：
 *   a*b/c => /(*(a,b), c)。 */
past rd_mul_exp(void)
{
    past left = rd_unary_exp();
    if (left == NULL) {
        return NULL;
    }

    while (cur_token.token == Y_MUL || cur_token.token == Y_DIV ||
           cur_token.token == Y_MODULO) {
        int oper = cur_token.token;
        advance();
        past right = rd_unary_exp();
        if (right == NULL) {
            return NULL;
        }
        left = newBinaryOper(oper, left, right);
    }
    return left;
}

/* UnaryExp: PrimaryExp
 *         | Y_ID '(' ')'
 *         | Y_ID '(' CallParams ')'
 *         | ('+' | '-' | '!') UnaryExp
 *
 * 注意：当 cur_token 是 Y_ID、而下一个记号是 '(' 时，它是函数调用，不是 LVal。
 * 这里用平台提供的 get_cur_tok_index()/set_cur_tok_index() 做一次回溯：
 * 先前进一个记号看是否为 '('；不是则恢复现场，交给 PrimaryExp 按 LVal 处理。 */
past rd_unary_exp(void)
{
    int oper = cur_token.token;
    if (oper == Y_ADD || oper == Y_SUB || oper == Y_NOT) {
        advance();
        past operand = rd_unary_exp();
        if (operand == NULL) {
            return NULL;
        }
        return newUnaryOper(oper, operand);
    }

    if (cur_token.token == Y_ID) {
        int save = get_cur_tok_index();
        char *name = cur_token.attr.svalue;
        advance();
        if (cur_token.token == Y_LPAR) {        /* 函数调用 */
            advance();
            past args = NULL;
            if (cur_token.token != Y_RPAR) {
                args = rd_call_paras();
                if (args == NULL) {
                    return NULL;
                }
            }
            if (cur_token.token != Y_RPAR) {    /* 缺少右括号 */
                return NULL;
            }
            advance();
            return newCallExpr(name, args);
        }
        set_cur_tok_index(save);                /* 不是调用：回退，按 LVal 处理 */
    }

    return rd_primary_exp();
}

/* PrimaryExp: '(' Exp ')'
 *           | LVal
 *           | num_INT
 *           | num_FLOAT
 *
 * 说明：括号表达式直接返回内部表达式结点（不另建 PAREN_EXPR 包装结点），
 * 与参考实现及评测期望一致。LVal 的数组下标由平台提供的
 * rd_array_subscripts() 解析；按该非终结符的产生式，进入时 cur_token 为 '['。 */
past rd_primary_exp(void)
{
    if (cur_token.token == Y_LPAR) {
        advance();
        past node = rd_add_exp();
        if (node == NULL || cur_token.token != Y_RPAR) {
            return NULL;
        }
        advance();
        return node;
    }

    if (cur_token.token == Y_ID) {
        char *name = cur_token.attr.svalue;
        advance();
        past subscripts = NULL;
        if (cur_token.token == Y_LSQUARE) {
            subscripts = rd_array_subscripts();
            if (subscripts == NULL) {
                return NULL;
            }
        }
        return newDeclRefExp(name, subscripts, NULL);
    }

    if (cur_token.token == num_INT) {
        /* 不直接调用 newInt：部分平台/调试库里的 newInt 是空实现，会返回 NULL；
         * 改用 newAstNode 手工填 INTEGER_LITERAL，效果相同且更稳妥。 */
        past node = newAstNode();
        if (node == NULL) {
            return NULL;
        }
        node->nodeType = INTEGER_LITERAL;
        node->ivalue = cur_token.attr.ivalue;
        advance();
        return node;
    }

    if (cur_token.token == num_FLOAT) {
        /* 修复参考实现：先保存当前记号的 fvalue 再 advance，并补上 nodeType。 */
        float value = cur_token.attr.fvalue;
        past node = newAstNode();
        if (node == NULL) {
            return NULL;
        }
        node->nodeType = FLOATING_LITERAL;
        node->fvalue = value;
        advance();
        return node;
    }

    return NULL;
}

/* EqExp: RelExp
 *      | RelExp ('==' | '!=') EqExp */
past rd_eq_exp(void)
{
    past left = rd_relexp();
    if (left == NULL) {
        return NULL;
    }

    int oper = cur_token.token;
    if (oper == Y_EQ || oper == Y_NOTEQ) {
        advance();
        past right = rd_eq_exp();
        if (right == NULL) {
            return NULL;
        }
        return newBinaryOper(oper, left, right);
    }
    return left;
}

/* LAndExp: EqExp | EqExp '&&' LAndExp */
past rd_l_and_exp(void)
{
    past left = rd_eq_exp();
    if (left == NULL) {
        return NULL;
    }

    if (cur_token.token == Y_AND) {
        advance();
        past right = rd_l_and_exp();
        if (right == NULL) {
            return NULL;
        }
        return newBinaryOper(Y_AND, left, right);
    }
    return left;
}

/* LOrExp: LAndExp | LAndExp '||' LOrExp */
past rd_l_or_exp(void)
{
    past left = rd_l_and_exp();
    if (left == NULL) {
        return NULL;
    }

    if (cur_token.token == Y_OR) {
        advance();
        past right = rd_l_or_exp();
        if (right == NULL) {
            return NULL;
        }
        return newBinaryOper(Y_OR, left, right);
    }
    return left;
}

/* ======================================================================== */
/* 三、题面要求实现的三个函数                                               */
/* ======================================================================== */

/* CallParams: Exp | Exp ',' CallParams
 *
 * 解析函数调用的实参列表，返回第一个实参；其余实参依次挂在前一个实参结点的
 * next 上（并列关系用 next 串联）。进入时 cur_token 是第一个实参的首记号；
 * 遇到 ')' 停止且不消费 ')'，由调用者（rd_unary_exp）检查并消费右括号。 */
past rd_call_paras(void)
{
    past head = rd_add_exp();
    if (head == NULL) {
        return NULL;
    }

    past tail = head;
    while (cur_token.token == Y_COMMA) {
        advance();
        past next_arg = rd_add_exp();
        if (next_arg == NULL) {
            return NULL;
        }
        tail->next = next_arg;
        tail = next_arg;
    }
    return head;
}

/* Stmt:
 *   LVal '=' Exp ';'
 * | ';'
 * | Exp ';'
 * | Block
 * | 'while' '(' LOrExp ')' Stmt
 * | 'if' '(' LOrExp ')' Stmt [ 'else' Stmt ]
 * | 'break' ';'
 * | 'continue' ';'
 * | 'return' [Exp] ';'
 *
 * 几个实现要点：
 *   1) Y_ID 开头有两种可能：赋值语句（LVal '=' ...）或表达式语句（调用、普通表达式）。
 *      先按赋值路径试探（允许带数组下标），看到 '=' 才确认为赋值；否则用
 *      set_cur_tok_index() 回溯到 Y_ID，按 Exp ';' 解析。这就是题面所说的“回溯”。
 *   2) if 的 else 采用“就近匹配”：then 分支由 rd_stmt() 递归解析，若其中有
 *      未匹配的 if，它会在自己的 rd_stmt() 中吃掉后面的 else；返回后若仍有
 *      'else'，才属于当前 if。
 *   3) 空语句 ';' 与参考实现保持一致：消费 ';' 后返回 NULL（不构造结点）。
 *   4) 条件里调用 rd_l_or_exp()（即 LOrExp），符合 sysy.y 的 if/while 产生式。
 *   5) 判断“语句体是否成功解析”时，用 cur_token 下标是否前进区分“空语句返回
 *      NULL”与“语法错误返回 NULL”，避免把缺失语句体的非法输入当成空语句。 */
past rd_stmt(void)
{
    switch (cur_token.token) {
    case Y_LBRACKET:                        /* Block（交给平台提供的 rd_block） */
        return rd_block();

    case Y_SEMICOLON:                       /* 空语句 */
        advance();
        return NULL;

    case Y_IF: {                            /* if (LOrExp) Stmt [else Stmt] */
        advance();
        if (cur_token.token != Y_LPAR) {
            return NULL;
        }
        advance();
        past condition = rd_l_or_exp();
        if (condition == NULL || cur_token.token != Y_RPAR) {
            return NULL;
        }
        advance();

        int save = get_cur_tok_index();
        past if_body = rd_stmt();
        if (if_body == NULL && get_cur_tok_index() == save) {
            return NULL;                    /* 缺少 then 分支 */
        }

        past else_body = NULL;
        if (cur_token.token == Y_ELSE) {
            advance();
            save = get_cur_tok_index();
            else_body = rd_stmt();
            if (else_body == NULL && get_cur_tok_index() == save) {
                return NULL;                /* 缺少 else 分支 */
            }
        }
        return newIfStmt(condition, if_body, else_body);
    }

    case Y_WHILE: {                         /* while (LOrExp) Stmt */
        advance();
        if (cur_token.token != Y_LPAR) {
            return NULL;
        }
        advance();
        past condition = rd_l_or_exp();
        if (condition == NULL || cur_token.token != Y_RPAR) {
            return NULL;
        }
        advance();

        int save = get_cur_tok_index();
        past body = rd_stmt();
        if (body == NULL && get_cur_tok_index() == save) {
            return NULL;                    /* 缺少循环体 */
        }
        return newWhileStmt(condition, body);
    }

    case Y_BREAK:                           /* break ; */
        advance();
        if (cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return newBreakStmt();

    case Y_CONTINUE:                        /* continue ; */
        advance();
        if (cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return newContinueStmt();

    case Y_RETURN: {                        /* return [Exp] ; */
        advance();
        if (cur_token.token == Y_SEMICOLON) {
            advance();
            return newReturnStmt(NULL, NULL);
        }
        past value = rd_add_exp();
        if (value == NULL || cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return newReturnStmt(value, NULL);
    }

    case Y_ID: {                            /* 赋值语句 或 表达式语句 */
        int save = get_cur_tok_index();
        char *name = cur_token.attr.svalue;
        advance();

        past subscripts = NULL;
        if (cur_token.token == Y_LSQUARE) {
            subscripts = rd_array_subscripts();
            if (subscripts == NULL) {
                return NULL;
            }
        }

        if (cur_token.token == Y_ASSIGN) {  /* LVal '=' Exp ';' */
            advance();
            past value = rd_add_exp();
            if (value == NULL || cur_token.token != Y_SEMICOLON) {
                return NULL;
            }
            advance();
            past lval = newDeclRefExp(name, subscripts, NULL);
            if (lval == NULL) {
                return NULL;
            }
            /* 赋值结点 ivalue 取 Y_ASSIGN（与参考实现、PLUS-WAVE 通过版一致；
             * 调试库 #28 的消息也写 "'=' 或 Y_ASSIGN"，其判断笔误见报告）。 */
            return newBinaryOper(Y_ASSIGN, lval, value);
        }

        set_cur_tok_index(save);            /* 不是赋值：回溯，按 Exp ';' 解析 */
        past expr = rd_add_exp();
        if (expr == NULL || cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return expr;
    }

    default: {                              /* Exp ';'，例如 (a+b);、-a;、1+2; */
        past expr = rd_add_exp();
        if (expr == NULL || cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return expr;
    }
    }
}
