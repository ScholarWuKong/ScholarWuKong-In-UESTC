# 实验五 三地址码基本块优化器
# 用法：
#   make                 # 在当前目录生成可执行文件 tac_optimizer
#   make OUT=/path/to/tac_optimizer   # 指定输出路径（验证脚本把构建产物放到课程外）
#   make clean
# 运行：
#   ./tac_optimizer < input.txt
#   ./tac_optimizer --trace < input.txt   # 逐轮统计输出到 stderr，stdout 结果不变

CC ?= gcc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Wpedantic
OUT ?= tac_optimizer

.PHONY: all clean

all: $(OUT)

$(OUT): tac_optimizer.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f $(OUT) tac_optimizer tac_optimizer.exe
