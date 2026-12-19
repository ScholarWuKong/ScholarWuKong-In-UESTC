#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p /tmp/lab2lib
cd /tmp/lab2lib
ar x "$OLDPWD/official_lib/librdlab2.a"
objdump -d -M intel librdlab2.c.o > "$OLDPWD/lib_disasm_full.txt"
objdump -d -M intel common.c.o > "$OLDPWD/lib_common_disasm.txt"
objdump -t librdlab2.c.o | sort > "$OLDPWD/lib_symbols.txt"
echo done
