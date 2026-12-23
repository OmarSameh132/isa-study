#!/bin/bash
# Functional validation: build every kernel with validation/test_main.c at each level for all
# three targets, run them (RISC-V under qemu-riscv64), and check that all 15 outputs are identical.
cd "$(dirname "$0")/.."              # run from the repository root
BUILD=validation/build               # executables (not committed)
OUTS=validation/outputs              # saved program output, <target>_<level>.txt
rm -rf $BUILD $OUTS; mkdir -p $BUILD $OUTS
for O in O0 O1 O2 O3 Os; do
  gcc -$O -fsanitize=undefined validation/test_main.c bench/*.c -o $BUILD/x86_$O
  ./$BUILD/x86_$O > $OUTS/x86_$O.txt 2>&1
  for cfg in rv64g rv64gc; do
    riscv64-linux-gnu-gcc -static -march=$cfg -mabi=lp64d -$O validation/test_main.c bench/*.c -o $BUILD/${cfg}_$O
    qemu-riscv64 ./$BUILD/${cfg}_$O > $OUTS/${cfg}_$O.txt 2>&1
  done
done
echo "Distinct outputs (must be 1):"
md5sum $OUTS/*.txt | awk '{print $1}' | sort -u | wc -l
