#include "rdlab2.h"

past rd_relexp();
past rd_call_paras();
past rd_stmt();

past ParaDecl(past left, past right, past next);
past BinaryOper(int oper, past left, past right);
past CompoundStmt(past left, past right);
past WhileStmt(past left, past right);
past IfStmt(past if_cond, past left, past right);
past ReturnStmt(past left, past right);
past DeclRefExp(char * name, past left, past right);
past BreakStmt();
past ContinueStmt();
past AddExp();
past MulExp();
past NewUnaryExp();
past NewNewPrimaryExp();
past LOrExp();
past LAndExp();
past EqExp();


past NewUnaryExp() {
	past l = NewPrimaryExp();
	if (l != NULL) return l;
	else if (cur_token.token == Y_ID) { 
		char* s = cur_token.attr.svalue;
		advance();
		if (cur_token.token != Y_LPAR) return NULL;
		
		advance();
		if (cur_token.token == Y_RPAR) {
			advance();
			return DeclRefExp(s, NULL, NULL);
		} 
		else {
			rd_call_paras();
			if (cur_token.token != Y_RPAR) return NULL;
			
			advance();
			return DeclRefExp(s, NULL, NULL);
		}
	} 
	else if (cur_token.token == Y_ADD) {
		advance();
		past l = NewUnaryExp();
		return BinaryOper(Y_ADD, NULL, l);
	} 
	else if (cur_token.token == Y_SUB) {
		advance();
		past l = NewUnaryExp();
		return BinaryOper(Y_SUB, NULL, l);
	} 
	else if (cur_token.token == Y_NOT) {
		advance();
		past l = NewUnaryExp();
		return BinaryOper(Y_NOT, NULL, l);
	} 
	else return NULL;
	
}

past MulExp() {
	past l = NewUnaryExp();
	while (cur_token.token == Y_MUL || cur_token.token == Y_DIV ||cur_token.token == Y_MODULO) {
		int oper = cur_token.token;
		advance();
		past r = NewUnaryExp();
		l = BinaryOper(oper, l, r);
	}
	return l;
}

past AddExp() {
    past l = MulExp();
	while (cur_token.token == Y_ADD || cur_token.token == Y_SUB) {
		int oper = cur_token.token;
		advance();
		past r = MulExp();
		l = BinaryOper(oper, l, r);
	}
	return l;
}

past WhileStmt(past left, past right) {  
	past node = newAstNode();
	node->nodeType = WHILE_STMT;
	node->left = left;
	node->right = right;
	return node;
}

past ParaDecl(past left, past right, past next) {  
	past node = newAstNode();
	node->nodeType = PARM_DECL;
	node->left = left;
	node->right = right;
	return node;
}

past ReturnStmt(past left, past right) {   
	past node = newAstNode();
	node->nodeType = RETURN_STMT;
	node->left = left;
	node->right = right;
	return node;
}

past DeclRefExp(char * name, past left, past right) { 
	past node = newAstNode();
	node->nodeType = DECL_REF_EXPR;
	node->svalue = name;
	node->left = left;
	node->right = right;
	return node;
}
