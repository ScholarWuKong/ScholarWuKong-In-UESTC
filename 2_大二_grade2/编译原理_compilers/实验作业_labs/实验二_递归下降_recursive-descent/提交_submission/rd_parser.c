#include "rdlab2.h"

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

past newBreakStmt(void)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = BREAK_STMT;
    }
    return node;
}

past newContinueStmt(void)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = CONTINUE_STMT;
    }
    return node;
}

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
        if (cur_token.token == Y_LPAR) {
            advance();
            past args = NULL;
            if (cur_token.token != Y_RPAR) {
                args = rd_call_paras();
                if (args == NULL) {
                    return NULL;
                }
            }
            if (cur_token.token != Y_RPAR) {
                return NULL;
            }
            advance();
            return newCallExpr(name, args);
        }
        set_cur_tok_index(save);
    }

    return rd_primary_exp();
}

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

past rd_stmt(void)
{
    switch (cur_token.token) {
    case Y_LBRACKET:
        return rd_block();

    case Y_SEMICOLON:
        advance();
        return NULL;

    case Y_IF: {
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
            return NULL;
        }

        past else_body = NULL;
        if (cur_token.token == Y_ELSE) {
            advance();
            save = get_cur_tok_index();
            else_body = rd_stmt();
            if (else_body == NULL && get_cur_tok_index() == save) {
                return NULL;
            }
        }
        return newIfStmt(condition, if_body, else_body);
    }

    case Y_WHILE: {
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
            return NULL;
        }
        return newWhileStmt(condition, body);
    }

    case Y_BREAK:
        advance();
        if (cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return newBreakStmt();

    case Y_CONTINUE:
        advance();
        if (cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return newContinueStmt();

    case Y_RETURN: {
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

    case Y_ID: {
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

        if (cur_token.token == Y_ASSIGN) {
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

            return newBinaryOper(Y_ASSIGN, lval, value);
        }

        set_cur_tok_index(save);
        past expr = rd_add_exp();
        if (expr == NULL || cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return expr;
    }

    default: {
        past expr = rd_add_exp();
        if (expr == NULL || cur_token.token != Y_SEMICOLON) {
            return NULL;
        }
        advance();
        return expr;
    }
    }
}
