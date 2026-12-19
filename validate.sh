#!/bin/bash
cd "$(dirname "$0")"
rm -rf val; mkdir val
for O in O0 O1 O2 O3 Os; do
  gcc -$O -fsanitize=undefined test_main.c bench/*.c -o val/x86_$O
  ./val/x86_$O > val/x86_$O.txt 2>&1
  for cfg in rv64g rv64gc; do
    riscv64-linux-gnu-gcc -static -march=$cfg -mabi=lp64d -$O test_main.c bench/*.c -o val/${cfg}_$O
    qemu-riscv64 ./val/${cfg}_$O > val/${cfg}_$O.txt 2>&1
  done
done
echo "Distinct outputs (must be 1):"
md5sum val/*.txt | awk '{print $1}' | sort -u | wc -l
