#!/bin/bash
set -e
cd "$(dirname "$0")/.."              # run from the repository root
OUT=data/compiler_output
COMMON="-std=gnu11 -fno-asynchronous-unwind-tables -fno-stack-protector -fno-stack-clash-protection -fno-pic -fno-pie -ffunction-sections -falign-functions=1 -falign-loops=1 -falign-jumps=1 -falign-labels=1 -U_FORTIFY_SOURCE"
rm -rf $OUT; mkdir -p $OUT
for cfg in x86 rv64g rv64gc; do
  for O in O0 O1 O2 O3 Os; do
    d=$OUT/${cfg}_${O}
    mkdir -p $d
    for f in bench/*.c; do
      b=$(basename $f .c)
      if [ $cfg = x86 ]; then
        gcc $COMMON -march=x86-64 -fcf-protection=none -$O -c $f -o $d/$b.o
        objdump -d --no-show-raw-insn -M intel $d/$b.o > $d/$b.dis
        size -A $d/$b.o > $d/$b.size
      else
        riscv64-linux-gnu-gcc $COMMON -march=$cfg -mabi=lp64d -$O -c $f -o $d/$b.o
        riscv64-linux-gnu-objdump -d --no-show-raw-insn -M no-aliases $d/$b.o > $d/$b.dis
        riscv64-linux-gnu-size -A $d/$b.o > $d/$b.size
      fi
    done
  done
done
python3 scripts/parse.py
echo "Done. Open results/results.csv"
