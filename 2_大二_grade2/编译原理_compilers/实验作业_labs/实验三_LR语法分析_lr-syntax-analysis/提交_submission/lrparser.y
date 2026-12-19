%{
/*
 * 实验三 LR 语法分析：SysY 语法分析器（Bison / LALR(1)）
 *
 * 说明：
 *   1. 语法以实验 PPT 给出的 SysY 文法为准，参考实现 Irparser.y 为蓝本整理：
 *      - 关系表达式改为 AddExp ('<'|'>'|'<='|'>=') RelExp，允许链式关系比较；
 *      - 数组下标改为“后缀链表 + 左结合折叠”，支持任意维且结点结构与 clang 一致；
 *      - 初始化列表的按行分组改为基于 nodeType 的确定性算法（见 ast.c: groupInitList）；
 *      - 去掉参考实现中无用的 %left Y_ID / %left Y_LPAR 优先级声明；
 *      - 用 %expect 1 明确保留并说明“悬空 else”这一处移进/归约冲突（默认移进，else 就近配对）。
 *   2. 本文件只做语法分析与 AST 构造，不做语义检查（类型、作用域、未声明标识符等）。
 */
#include <stdio.h>

#include "ast.h"

extern int yylex(void);
extern void yyerror(const char *msg);
%}

/* 悬空 else：if (c) if (c2) s; else s2; 中 else 归最近的 if。
 * Bison 默认“移进”正好是 C/SysY 语义，因此用 %expect 1 声明这一处已知冲突。 */
%expect 1
%define parse.error verbose

%union {
    int iValue;
    struct _ast *pAst;
    float fValue;
    char *name;
}

%token <name> Y_ID
%token <iValue> Y_INT Y_FLOAT Y_VOID Y_CONST
%token Y_IF Y_ELSE Y_WHILE Y_BREAK Y_CONTINUE Y_RETURN
%token <iValue> Y_ADD Y_SUB Y_MUL Y_DIV Y_MODULO Y_LESS Y_LESSEQ Y_GREAT Y_GREATEQ Y_NOTEQ Y_EQ Y_NOT Y_AND Y_OR Y_ASSIGN
%token Y_LPAR Y_RPAR Y_LBRACKET Y_RBRACKET Y_LSQUARE Y_RSQUARE Y_COMMA Y_SEMICOLON
%token <iValue> num_INT
%token <fValue> num_FLOAT
%token Y_ERROR   /* 词法分析器遇到非法字符时返回，语法分析器据此报错 */

%type <pAst> CompUnits CompUnit Decl ConstDecl ConstDefs ConstDef ConstExps
%type <pAst> ConstInitVal ConstInitVals VarDecl VarDecls VarDef InitVal InitVals
%type <pAst> FuncDef FuncParams FuncParam ParamDims Block BlockItems BlockItem Stmt
%type <pAst> Exp LVal ArraySubscripts PrimaryExp UnaryExp FuncCall CallParams
%type <pAst> MulExp AddExp RelExp EqExp LAndExp LOrExp Type

%%

/* ================= 编译单元与声明 ================= */

CompUnits: CompUnit            { $$ = newNextNode($1, NULL); node = $$; }
         | CompUnit CompUnits  { $$ = newNextNode($1, $2); node = $$; }
         ;

CompUnit: Decl    { $$ = $1; }
        | FuncDef { $$ = $1; }
        ;

Decl: ConstDecl { $$ = $1; }
    | VarDecl   { $$ = $1; }
    ;

/* ConstDecl 把头一个 VAR_DECL 的 ivalue 置 1，作为“常量声明”的标记：
 * BlockItem 据此沿用参考实现约定——局部 const 声明不再包一层 DECL_STMT。 */
ConstDecl: Y_CONST Type ConstDefs Y_SEMICOLON
         { $$ = $3; $$->ivalue = 1; }
         ;

ConstDefs: ConstDef                    { $$ = newNextNode($1, NULL); }
         | ConstDef Y_COMMA ConstDefs  { $$ = newNextNode($1, $3); }
         ;

ConstDef: Y_ID Y_ASSIGN ConstInitVal
        { $$ = newVarDef(VAR_DECL, newIDNode($1), $3, 0); }
        | Y_ID ConstExps Y_ASSIGN ConstInitVal
        { $$ = newVarDef(VAR_DECL, newNextNode(newIDNode($1), $2), $4, 0); }
        ;

/* ConstExps 的值是维度表达式的 next 链表（从左到右），供 VarDef 的初始化列表分组使用；
 * 参考实现把维度丢弃不进 AST，这里保持相同的示出结构（VAR_DECL 不输出数组维度）。 */
ConstExps: Y_LSQUARE Exp Y_RSQUARE               { $$ = newNextNode($2, NULL); }
         | Y_LSQUARE Exp Y_RSQUARE ConstExps     { $$ = newNextNode($2, $4); }
         ;

ConstInitVal: Exp                                { $$ = $1; }
            | Y_LBRACKET Y_RBRACKET              { $$ = newConstInitVal(INIT_LIST_EXPR, NULL); }
            | Y_LBRACKET ConstInitVals Y_RBRACKET { $$ = newConstInitVal(INIT_LIST_EXPR, $2); }
            ;

ConstInitVals: ConstInitVal                        { $$ = $1; }
             | ConstInitVal Y_COMMA ConstInitVals  { $$ = newNextNode($1, $3); }
             ;

VarDecl: Type VarDecls Y_SEMICOLON { $$ = $2; }
       ;

VarDecls: VarDef                    { $$ = newNextNode($1, NULL); }
        | VarDef Y_COMMA VarDecls   { $$ = newNextNode($1, $3); }
        ;

VarDef: Y_ID
      { $$ = newVarDef(VAR_DECL, newIDNode($1), NULL, 0); }
      | Y_ID Y_ASSIGN InitVal
      { $$ = newVarDef(VAR_DECL, newIDNode($1), $3, 0); }
      | Y_ID ConstExps
      { $$ = newVarDef(VAR_DECL, newNextNode(newIDNode($1), $2), NULL, 0); }
      | Y_ID ConstExps Y_ASSIGN InitVal
      { /* 数组声明带初值：按最内维把扁平初始化列表整理成行（显式花括号保持原样）。 */
        past init = groupInitList($4, $2);
        $$ = newVarDef(VAR_DECL, newNextNode(newIDNode($1), $2), init, 0);
      }
      ;

InitVal: Exp                              { $$ = $1; }
       | Y_LBRACKET Y_RBRACKET            { $$ = newInitVal(INIT_LIST_EXPR, NULL, 1); }
       | Y_LBRACKET InitVals Y_RBRACKET   { $$ = newInitVal(INIT_LIST_EXPR, $2, 1); }
       ;

InitVals: InitVal                      { $$ = $1; }
        | InitVal Y_COMMA InitVals     { $$ = newNextNode($1, $3); }
        ;

/* ================= 函数定义 ================= */

FuncDef: Type Y_ID Y_LPAR Y_RPAR Block
       { $$ = newFuncDef(FUNCTION_DECL, newIDNode($2), NULL, $5); }
       | Type Y_ID Y_LPAR FuncParams Y_RPAR Block
       { $$ = newFuncDef(FUNCTION_DECL, newIDNode($2), $4, $6); }
       ;

FuncParams: FuncParam                       { $$ = newNextNode($1, NULL); }
          | FuncParam Y_COMMA FuncParams    { $$ = newNextNode($1, $3); }
          ;

/* 形参：标量、一维/多维数组（[] 为空维度，[N] 记录维度表达式）。
 * 数组维度用 ARRAY_SUBSCRIPT_EXPR 结点作为 PARM_DECL 的 left 链表表示，right 为 NULL 表示空维度。
 * 参考实现的 newFuncParam 只取 id->svalue，维度信息基本被丢掉（int a[] 完全没有维度，
 * int a[][3] 只剩 [3] 的结点）；本实现完整保留每个维度，便于检查形参的数组类型。 */
FuncParam: Type Y_ID              { $$ = newFuncParam(PARM_DECL, newIDNode($2), NULL); }
         | Type Y_ID ParamDims    { $$ = newFuncParam(PARM_DECL, newIDNode($2), $3); }
         ;

ParamDims: Y_LSQUARE Y_RSQUARE
         { $$ = newSubscriptNode(NULL); }
         | Y_LSQUARE Exp Y_RSQUARE
         { $$ = newSubscriptNode($2); }
         | Y_LSQUARE Y_RSQUARE ParamDims
         { $$ = newNextNode(newSubscriptNode(NULL), $3); }
         | Y_LSQUARE Exp Y_RSQUARE ParamDims
         { $$ = newNextNode(newSubscriptNode($2), $4); }
         ;

/* ================= 语句与块 ================= */

Block: Y_LBRACKET BlockItems Y_RBRACKET  { $$ = newCompoundStmt(COMPOUND_STMT, $2); }
     | Y_LBRACKET Y_RBRACKET             { $$ = newCompoundStmt(COMPOUND_STMT, NULL); }
     ;

BlockItems: BlockItem                { $$ = newNextNode($1, NULL); }
          | BlockItem BlockItems     { $$ = newNextNode($1, $2); }
          ;

/* 局部变量声明包 DECL_STMT；局部 const 声明按参考实现约定直接输出 VAR_DECL（ivalue==1 标记）。 */
BlockItem: Decl
         { $$ = ($1 != NULL && $1->ivalue == 1) ? $1 : newDeclStmt(DECL_STMT, $1); }
         | Stmt
         { $$ = $1; }
         ;

Stmt: LVal Y_ASSIGN Exp Y_SEMICOLON   { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
    | Y_SEMICOLON                     { $$ = NULL; }
    | Exp Y_SEMICOLON                 { $$ = $1; }
    | Block                           { $$ = $1; }
    | Y_WHILE Y_LPAR LOrExp Y_RPAR Stmt
      { $$ = newWhileStmt(WHILE_STMT, $3, $5); }
    | Y_IF Y_LPAR LOrExp Y_RPAR Stmt
      { $$ = newIfStmt(IF_STMT, $3, $5, NULL); }
    | Y_IF Y_LPAR LOrExp Y_RPAR Stmt Y_ELSE Stmt
      { $$ = newIfStmt(IF_STMT, $3, $5, $7); }
    | Y_BREAK Y_SEMICOLON             { $$ = newBreakStmt(BREAK_STMT); }
    | Y_CONTINUE Y_SEMICOLON          { $$ = newContinueStmt(CONTINUE_STMT); }
    | Y_RETURN Exp Y_SEMICOLON        { $$ = newReturnStmt(RETURN_STMT, $2); }
    | Y_RETURN Y_SEMICOLON            { $$ = newReturnStmt(RETURN_STMT, NULL); }
    ;

/* ================= 表达式 ================= */

Exp: AddExp
   ;

/* 左值：标识符后跟零个或多个 [Exp]。后缀结点先以 right=index 的临时形态挂在链表上，
 * 由 bindArraySubscripts 折成左结合下标树。 */
LVal: Y_ID
    { $$ = newDeclRefExp(DECL_REF_EXPR, newIDNode($1)); }
    | Y_ID ArraySubscripts
    { $$ = bindArraySubscripts(newDeclRefExp(DECL_REF_EXPR, newIDNode($1)), $2); }
    ;

ArraySubscripts: Y_LSQUARE Exp Y_RSQUARE
               { $$ = newSubscriptNode($2); }
               | Y_LSQUARE Exp Y_RSQUARE ArraySubscripts
               { $$ = newNextNode(newSubscriptNode($2), $4); }
               ;

PrimaryExp: Y_LPAR Exp Y_RPAR   { $$ = newParenExp(PAREN_EXPR, $2); }
          | LVal                { $$ = $1; }
          | num_INT             { $$ = newInt($1); }
          | num_FLOAT           { $$ = newFloat($1); }
          ;

UnaryExp: PrimaryExp            { $$ = $1; }
        | FuncCall              { $$ = $1; }
        | Y_ADD UnaryExp        { $$ = newUnaryExp(UNARY_OPERATOR, $1, $2); }
        | Y_SUB UnaryExp        { $$ = newUnaryExp(UNARY_OPERATOR, $1, $2); }
        | Y_NOT UnaryExp        { $$ = newUnaryExp(UNARY_OPERATOR, $1, $2); }
        ;

FuncCall: Y_ID Y_LPAR Y_RPAR
        { $$ = newCallExp(CALL_EXPR, newDeclRefExp(DECL_REF_EXPR, newIDNode($1)), NULL); }
        | Y_ID Y_LPAR CallParams Y_RPAR
        { $$ = newCallExp(CALL_EXPR, newDeclRefExp(DECL_REF_EXPR, newIDNode($1)), $3); }
        ;

CallParams: Exp                     { $$ = newNextNode($1, NULL); }
          | Exp Y_COMMA CallParams  { $$ = newNextNode($1, $3); }
          ;

MulExp: UnaryExp                    { $$ = $1; }
      | MulExp Y_MUL UnaryExp       { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      | MulExp Y_DIV UnaryExp       { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      | MulExp Y_MODULO UnaryExp    { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      ;

AddExp: MulExp                      { $$ = $1; }
      | AddExp Y_ADD MulExp         { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      | AddExp Y_SUB MulExp         { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      ;

/* 与实验 PPT 的文法一致：关系、相等、逻辑与、逻辑或均为右递归，
 * 这样 a < b < c 解析为 a < (b < c)，a == b == c 解析为 a == (b == c)；
 * 与参考实现相比，关系表达式补齐了链式比较（参考实现 a<b<c 会报语法错）。 */
RelExp: AddExp                      { $$ = $1; }
      | AddExp Y_LESS RelExp        { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      | AddExp Y_GREAT RelExp       { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      | AddExp Y_LESSEQ RelExp      { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      | AddExp Y_GREATEQ RelExp     { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      ;

EqExp: RelExp                       { $$ = $1; }
     | RelExp Y_EQ EqExp            { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
     | RelExp Y_NOTEQ EqExp         { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
     ;

LAndExp: EqExp                      { $$ = $1; }
       | EqExp Y_AND LAndExp        { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
       ;

LOrExp: LAndExp                     { $$ = $1; }
      | LAndExp Y_OR LOrExp         { $$ = newBinaryOpre(BINARY_OPERATOR, $2, $1, $3); }
      ;

Type: Y_INT   { $$ = NULL; }
    | Y_FLOAT { $$ = NULL; }
    | Y_VOID  { $$ = NULL; }
    ;

%%
