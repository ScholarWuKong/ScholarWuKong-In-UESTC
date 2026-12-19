# 实验三 LR 语法分析 —— 可复现构建
#
# 依赖（WSL Ubuntu 22.04 实测）：
#   bison (GNU Bison) 3.8.2
#   flex 2.6.4
#   gcc (Ubuntu 11.4.0-1ubuntu1~22.04.5) 11.4.0
#
# 构建产物为当前目录下的 lrparser；可把源码复制到临时目录再 make，避免污染提交目录。
# 用法：
#   make            # 生成 lrparser
#   make check      # 用题面示例核对 4 行输出
#   make clean      # 删除构建产物

CC      ?= gcc
BISON   ?= bison
FLEX    ?= flex
CFLAGS  ?= -O2 -g -std=gnu11 -Wall -Wextra -I.
LDLIBS  ?= -lm
TARGET  := lrparser
GEN_H   := lrparser.tab.h

.PHONY: all check clean

all: $(TARGET)

$(TARGET): lrparser.tab.c lex.yy.c ast.c main.c ast.h node_type.h $(GEN_H)
	$(CC) $(CFLAGS) -o $@ lrparser.tab.c lex.yy.c ast.c main.c $(LDLIBS)

lrparser.tab.c lrparser.tab.h: lrparser.y
	$(BISON) -d -o lrparser.tab.c lrparser.y

lex.yy.c: lrlex.l $(GEN_H)
	$(FLEX) -o lex.yy.c lrlex.l

# 题面示例：int main(){ return 3; } 的期望输出（4 行，无多余空白）
check: $(TARGET)
	@out=$$(printf 'int main(){\n    return 3;\n}\n' | ./$(TARGET)); \
	expected=$$(printf "0FUNCTION_DECL 'main'\n1COMPOUND_STMT\n2RETURN_STMT\n3INTEGER_LITERAL 3"); \
	if [ "$$out" = "$$expected" ]; then \
		echo "check OK: example AST matches expected output"; \
	else \
		echo "check FAILED"; echo "--- got ---"; echo "$$out"; echo "--- expected ---"; echo "$$expected"; exit 1; \
	fi

clean:
	rm -f $(TARGET) $(GEN_C) $(GEN_H) *.o
