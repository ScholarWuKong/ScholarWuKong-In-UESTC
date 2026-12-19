#!/usr/bin/env bash
set -e
cd /mnt/d/ScholarWuKong/.compilers-work/guystone/lab2/rdlab2_icoding_debug
echo "=== archive members ==="
ar t librdlab2.a
echo "=== defined symbols ==="
nm -A --defined-only librdlab2.a | grep -E " [TDBR] " || true
echo "=== undefined symbols ==="
nm -A -u librdlab2.a | sort -u
