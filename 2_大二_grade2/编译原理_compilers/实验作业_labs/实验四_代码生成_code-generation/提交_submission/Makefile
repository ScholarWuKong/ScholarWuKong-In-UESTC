# Build rules for the lab 4 code generator.
# The original 2026 Makefile pointed at /evecode/include and /evecode/libs,
# which do not exist on a normal Ubuntu/WSL installation.  Everything here
# only needs gcc, flex, bison and libm, all available from the standard
# Ubuntu packages used by the lab.

CC        ?= gcc
CFLAGS    ?= -O0 -g -Wall -Wextra
LDLIBS    ?= -lm
TARGET    := calc
OBJS      := ast.o genllvm.o lex.yy.o lrparser.tab.o main.o

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $(OBJS) $(LDLIBS)

main.o: main.c ast.h genllvm.h
	$(CC) $(CFLAGS) -c -o $@ main.c

ast.o: ast.c ast.h
	$(CC) $(CFLAGS) -c -o $@ ast.c

genllvm.o: genllvm.c genllvm.h ast.h
	$(CC) $(CFLAGS) -c -o $@ genllvm.c

lex.yy.o: lex.yy.c ast.h lrparser.tab.h
	$(CC) $(CFLAGS) -c -o $@ lex.yy.c

lrparser.tab.o: lrparser.tab.c ast.h
	$(CC) $(CFLAGS) -c -o $@ lrparser.tab.c

lex.yy.c: lrlex.l
	flex -o $@ $<

lrparser.tab.c lrparser.tab.h: lrparser.y
	bison -d lrparser.y

.PHONY: all clean
clean:
	rm -f $(TARGET) $(OBJS) lex.yy.c lrparser.tab.c lrparser.tab.h
