#!/bin/bash
# One-command reproduction of every number, table and figure in the paper.
#   bash reproduce.sh                 full run: compile (needs the RISC-V toolchain + QEMU), analyse, validate
#   bash reproduce.sh --analysis-only reuse the saved out/ and ablation_x86_novec.csv (needs only Python)
set -e
cd "$(dirname "$0")"
MODE=${1:-full}

if [ "$MODE" != "--analysis-only" ]; then
  for t in gcc objdump size riscv64-linux-gnu-gcc riscv64-linux-gnu-objdump riscv64-linux-gnu-size qemu-riscv64; do
    command -v $t >/dev/null || { echo "Missing tool: $t (see README, Requirements). Use --analysis-only to skip compiling."; exit 1; }
  done
  echo "== 1/7 compile 3 targets x 5 levels x 12 kernels and parse (run_all.sh)"; bash run_all.sh
fi
echo "== 2/7 extra metrics (lea, slli, div, ...) -> extra_*.csv"; python3 make_extra.py
if [ "$MODE" != "--analysis-only" ]; then
  echo "== 3/7 vectorization ablation on x86-64 -> ablation_x86_novec.csv"; bash ablation_x86_novec.sh
fi
echo "== 4/7 summary workbook"; python3 summarize.py
echo "== 5/7 add the extra sheets to summary.xlsx"; python3 build_summary_extra.py
echo "== 6/7 paper figures + numbers quoted in the text -> verification.txt"; python3 make_figures.py > /dev/null
rm -f chart_count.png chart_size.png          # old-style charts written by summarize.py; not used in the paper
if [ "$MODE" != "--analysis-only" ]; then
  echo "== 7/7 functional validation (must print 1)"; bash validate.sh
fi
echo "Done. Build the paper with:  pdflatex paper.tex && pdflatex paper.tex"
