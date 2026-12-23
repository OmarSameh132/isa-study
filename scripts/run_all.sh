#!/bin/bash
# Compile all 12 kernels for 3 targets x 5 optimization levels (180 object files), save the
# disassembly and section sizes of each, then run parse.py to build results/results.csv.
#
# Output: data/compiler_output/<target>_<level>/<kernel>.{o,dis,size}
# Needs : gcc, objdump, size, and the riscv64-linux-gnu- versions of all three (GCC 13.3.0 in the paper).
set -e
cd "$(dirname "$0")/.."              # run from the repository root
OUT=data/compiler_output

# Flags shared by every target. The goal is that the object files contain only the code GCC
# generates for the kernel, so the targets can be compared fairly:
#   -std=gnu11                          same language dialect everywhere
#   -fno-asynchronous-unwind-tables     no .eh_frame unwind tables
#   -fno-stack-protector                no stack canary checks (Ubuntu enables them by default)
#   -fno-stack-clash-protection         no stack probing code (also on by default on Ubuntu)
#   -fno-pic -fno-pie                   plain absolute code, no GOT/PLT indirection
#   -ffunction-sections                 each function in its own .text.<name> section, so sizes
#                                       per function can be read from `size -A`
#   -falign-functions/loops/jumps/labels=1
#                                       no alignment padding, so code size reflects the
#                                       instructions themselves (x86-64 would otherwise pad heavily)
#   -U_FORTIFY_SOURCE                   no _FORTIFY_SOURCE checks (enabled by default on Ubuntu)
COMMON="-std=gnu11 -fno-asynchronous-unwind-tables -fno-stack-protector -fno-stack-clash-protection -fno-pic -fno-pie -ffunction-sections -falign-functions=1 -falign-loops=1 -falign-jumps=1 -falign-labels=1 -U_FORTIFY_SOURCE"

rm -rf $OUT; mkdir -p $OUT
for cfg in x86 rv64g rv64gc; do
  for O in O0 O1 O2 O3 Os; do
    d=$OUT/${cfg}_${O}
    mkdir -p $d
    for f in bench/*.c; do
      b=$(basename $f .c)
      if [ $cfg = x86 ]; then
        # Baseline x86-64 (SSE2 only). -fcf-protection=none removes the endbr64 instructions
        # that Ubuntu's GCC inserts at every function entry by default.
        gcc $COMMON -march=x86-64 -fcf-protection=none -$O -c $f -o $d/$b.o
        # Intel syntax: destination first, memory operands in brackets (parse.py relies on this).
        objdump -d --no-show-raw-insn -M intel $d/$b.o > $d/$b.dis
        size -A $d/$b.o > $d/$b.size
      else
        # rv64g = base ISA with M, A, F, D (32-bit instructions only); rv64gc adds C (16-bit
        # compressed instructions). Both use the standard LP64D ABI. No V, Zba or Zbb.
        riscv64-linux-gnu-gcc $COMMON -march=$cfg -mabi=lp64d -$O -c $f -o $d/$b.o
        # -M no-aliases prints the real instructions instead of pseudo-instructions
        # (addi instead of li/mv, jalr instead of ret), so they are counted for what they are.
        riscv64-linux-gnu-objdump -d --no-show-raw-insn -M no-aliases $d/$b.o > $d/$b.dis
        riscv64-linux-gnu-size -A $d/$b.o > $d/$b.size
      fi
    done
  done
done
python3 scripts/parse.py
echo "Done. Open results/results.csv"
