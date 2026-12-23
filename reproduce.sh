#!/bin/bash
# One-command reproduction of every number, table and figure in the paper.
#   bash reproduce.sh                 full run: compile (needs the RISC-V toolchain + QEMU), analyse, validate
#   bash reproduce.sh --analysis-only reuse the saved data/ folder (needs only Python)
set -e
cd "$(dirname "$0")"
MODE=${1:-full}

if [ "$MODE" != "--analysis-only" ]; then
  for t in gcc objdump size riscv64-linux-gnu-gcc riscv64-linux-gnu-objdump riscv64-linux-gnu-size qemu-riscv64; do
    command -v $t >/dev/null || { echo "Missing tool: $t (see README, Requirements). Use --analysis-only to skip compiling."; exit 1; }
  done
  echo "== 1/7 compile 3 targets x 5 levels x 12 kernels and parse -> results/results.csv"; bash scripts/run_all.sh
else
  echo "== 1/7 parse the saved compiler output -> results/results.csv"; python3 scripts/parse.py
fi
echo "== 2/7 extra metrics (lea, slli, div, ...) -> results/extra_*.csv"; python3 scripts/make_extra.py
if [ "$MODE" != "--analysis-only" ]; then
  echo "== 3/7 vectorization ablation on x86-64 -> results/ablation_x86_novec.csv"; bash scripts/ablation_x86_novec.sh
else
  echo "== 3/7 parse the saved ablation output -> results/ablation_x86_novec.csv"; python3 scripts/ablation_x86_novec.py
fi
echo "== 4/7 summary workbook -> results/summary.xlsx"; python3 scripts/summarize.py
echo "== 5/7 add the extra sheets to results/summary.xlsx"; python3 scripts/build_summary_extra.py
echo "== 6/7 paper figures -> figures/, numbers quoted in the text -> results/verification.txt"; python3 scripts/make_figures.py > /dev/null
rm -f figures/chart_count.png figures/chart_size.png   # old-style charts written by summarize.py; not used in the paper
if [ "$MODE" != "--analysis-only" ]; then
  echo "== 7/7 functional validation (must print 1)"; bash scripts/validate.sh
fi
echo "Done. Build the paper with:  cd paper && pdflatex paper.tex && pdflatex paper.tex"
