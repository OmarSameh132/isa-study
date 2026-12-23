#!/bin/bash
# Ablation: does auto-vectorization explain the x86-64 -O2/-O3 differences?
# Same flags as run_all.sh, plus -fno-tree-vectorize (disables loop AND SLP vectorization).
# Needs only the native gcc/objdump/size; no RISC-V tools.  Output: results/ablation_x86_novec.csv
set -e
cd "$(dirname "$0")/.."              # run from the repository root
OUT=data/ablation_output
COMMON="-std=gnu11 -fno-asynchronous-unwind-tables -fno-stack-protector -fno-stack-clash-protection -fno-pic -fno-pie -ffunction-sections -falign-functions=1 -falign-loops=1 -falign-jumps=1 -falign-labels=1 -U_FORTIFY_SOURCE -march=x86-64 -fcf-protection=none"
rm -rf $OUT; mkdir -p $OUT
for O in O2 O3; do
  for variant in base novec; do
    EXTRA=""; [ $variant = novec ] && EXTRA="-fno-tree-vectorize"
    d=$OUT/x86_${O}_${variant}
    mkdir -p $d
    for f in bench/*.c; do
      b=$(basename $f .c)
      gcc $COMMON $EXTRA -$O -c $f -o $d/$b.o
      objdump -d --no-show-raw-insn -M intel $d/$b.o > $d/$b.dis
      size -A $d/$b.o > $d/$b.size
    done
  done
done
python3 scripts/ablation_x86_novec.py
