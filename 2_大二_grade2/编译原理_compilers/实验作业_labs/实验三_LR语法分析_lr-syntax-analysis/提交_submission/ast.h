#ifndef __AST_H
#define __AST_H

#include <stdbool.h>

#include "node_type.h"

typedef struct _ast ast;
typedef struct _ast *past;

/* 抽象语法树结点：字段与题面给出的参考设计一致 */
struct _ast {
    int ivalue;          /* INTEGER_LITERAL 的整数值 / 运算符 token / 标志位 */
    float fvalue;        /* FLOATING_LITERAL 的浮点值（参考实现还曾用作初始化列表标记） */
    char *svalue;        /* FUNCTION_DECL / VAR_DECL / PARM_DECL / DECL_REF_EXPR 的名字 */
    node_type nodeType;  /* node_type.h 中定义的结点类型 */
    past left;           /* 左孩子（一元/二元运算左操作数、声明体、then 分支等） */
    past right;          /* 右孩子（二元运算右操作数、初值、else 分支等） */
    past if_cond;        /* IF_STMT 的条件表达式 */
    past next;           /* 同一层的下一个兄弟结点（链表） */
};

/* 语法树根结点：在 lrparser.y 的 CompUnits 归约动作中被赋值 */
extern past node;

/* 题面给出的输出函数：use_blank 为 false 时输出“层号+结点类型”的核对格式 */
void showAst(past node, int nest, bool use_blank);
void showToken(int token);

/* 基础结点构造 */
past newAstNode(void);
past newIDNode(char *value);   /* 仅作临时载体：把词法分析器给出的标识符名字传给构造函数 */
past newInt(int value);
past newFloat(float value);

/* 链表工具：把 older 接到 younger 所在链表的末尾，返回链表头；自动处理 NULL */
past newNextNode(past younger, past older);

/* 各类结点构造；nodetype 由调用方显式传入对应的 node_type 枚举值 */
past newDeclStmt(int nodetype, past specified);
past newConstInitVal(int nodetype, past specified);
past newVarDef(int nodetype, past id, past val, int flag);
past newInitVal(int nodetype, past specified, float flag);
past newFuncDef(int nodetype, past id, past params, past body);
past newFuncParam(int nodetype, past id, past behind);
past newCompoundStmt(int nodetype, past body);
past newWhileStmt(int nodetype, past cond, past body);
past newIfStmt(int nodetype, past if_cond, past left, past right);
past newBreakStmt(int nodetype);
past newContinueStmt(int nodetype);
past newReturnStmt(int nodetype, past body);
past newDeclRefExp(int nodetype, past id);
past newParenExp(int nodetype, past body);
past newCallExp(int nodetype, past id, past body);
past newUnaryExp(int nodetype, int opre, past body);
past newBinaryOpre(int nodetype, int opre, past left, past right);

/* 数组下标：newSubscriptNode 先建立 left=NULL、right=index 的后缀结点；
 * bindArraySubscripts 按从左到右的顺序把后缀折成左结合的 ARRAY_SUBSCRIPT_EXPR 链
 * （a[i][j] => ARRAY_SUBSCRIPT_EXPR(left=ARRAY_SUBSCRIPT_EXPR(left=a, right=i), right=j)）。
 * 形参维度列表（int a[] / int a[][3]）也复用 newSubscriptNode，right 为 NULL 表示空维度。 */
past newSubscriptNode(past index);
past bindArraySubscripts(past base, past subscripts);

/* 常量整表达式求值：仅支持整数字面量、括号、一元 + - ! 与二元 + - * / %；
 * 无法静态求值（如含变量、除零）时返回 -1。用于 VarDef 初始化列表的按行分组。 */
int evalConstInt(past expr);

/* 多维数组扁平初始化列表的按最内维分组（保持显式花括号子列表不变）；
 * dims 是 ConstExps 形成的维度表达式链表（从左到右）。
 * 最内维无法静态求值（evalConstInt < 0）时不分组，原样返回。 */
past groupInitList(past init, past dims);

#endif
