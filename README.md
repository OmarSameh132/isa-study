# A Static Comparison of GCC-Generated RV64 and x86-64 Code Across Optimization Levels

Computer Organization, Fall 2026, Nile University.
Team: Mohamed Mossad, Omar Mohamed, Adham Othman, Marwan Mostafa, Mohamed Bedir.

**Research question.** How do GCC optimization levels affect instruction count, machine-code size and
instruction mix of equivalent C programs compiled for RISC-V (RV64G, RV64GC) and x86-64, and how are the
differences explained by ISA characteristics and compiler code-generation decisions?

Twelve C kernels are compiled with GCC 13.3.0 for x86-64, RV64G and RV64GC at `-O0 -O1 -O2 -O3 -Os`
(3 targets x 5 levels x 12 kernels = 180 object files). Each object file is disassembled and parsed; the
paper reports **static** instruction count, `.text` size and instruction mix.

## Quick start

```bash
# A) Re-create all numbers, tables and figures from the saved compiler output. Needs only Python 3.
pip install pandas numpy matplotlib openpyxl          # add --break-system-packages on Ubuntu 24.04 if pip refuses
bash reproduce.sh --analysis-only

# B) Full reproduction from the C sources (compile, parse, ablation, analysis, validation). Needs the toolchain below.
bash reproduce.sh

# Build the paper (IEEE conference template)
pdflatex paper.tex && pdflatex paper.tex
```

`reproduce.sh` stops with a clear message if a tool is missing. Run it from the folder that contains it.

## Requirements (full reproduction)

| Item | Version used |
|---|---|
| OS | Ubuntu 24.04 (WSL is fine) |
| x86-64 compiler | native `gcc` 13.3.0 |
| RISC-V compiler | `riscv64-linux-gnu-gcc` 13.3.0 (`sudo apt install gcc-riscv64-linux-gnu binutils-riscv64-linux-gnu`) |
| Disassembler / size | `objdump`, `size` (binutils), plus the `riscv64-linux-gnu-` versions |
| Emulator (validation only) | `qemu-riscv64` (`sudo apt install qemu-user`) |
| Python | 3.x with pandas, numpy, matplotlib, openpyxl |
| LaTeX (paper only) | TeX Live with the IEEEtran class (`sudo apt install texlive-publishers texlive-latex-extra`) |

Check versions with `gcc --version` and `riscv64-linux-gnu-gcc --version`. Compiler flags are identical for all targets
(see `run_all.sh`): `-std=gnu11 -fno-asynchronous-unwind-tables -fno-stack-protector -fno-stack-clash-protection -fno-pic
-fno-pie -ffunction-sections -falign-*=1 -U_FORTIFY_SOURCE`, plus `-march=x86-64 -fcf-protection=none` (x86-64) or
`-march=rv64g|rv64gc -mabi=lp64d` (RISC-V).

Reproducibility check: the x86-64 part was re-run on Ubuntu 24.04 with GCC 13.3.0 and reproduces `results.csv`
exactly (24 of 24 kernel/level pairs at `-O2` and `-O3`).

## What is in this folder

| Path | Purpose |
|---|---|
| `bench/*.c` | The 12 kernels: `arith_mix array_sum bitcount bubble_sort call_chain collatz dot_product fib ifelse_chain sum2d switch_case vec_add` |
| `run_all.sh` | Compiles every kernel for the 3 targets x 5 levels into `out/`, then calls `parse.py` |
| `parse.py` | Parses the disassembly, assigns each instruction to one of 11 categories, writes `results.csv` |
| `results.csv` | Raw results: one row per target, level and kernel (180 rows) |
| `out/` | Saved compiler output (`.o`, `.dis`, `.size`) for all 180 object files |
| `make_extra.py` | Extra metrics (`lea`, `slli`, `div/rem`, compare+branch pairs, ...) into `extra_*.csv` |
| `ablation_x86_novec.sh/.py` | Ablation: x86-64 at `-O2/-O3` with `-fno-tree-vectorize` into `ablation_x86_novec.csv` |
| `summarize.py` | Builds the base sheets of `summary.xlsx` |
| `build_summary_extra.py` | Adds the remaining sheets so **all data is in one spreadsheet**: `summary.xlsx` |
| `make_figures.py` | Regenerates every paper figure (`chart_*.png`) and prints the numbers quoted in the text into `verification.txt` |
| `test_main.c`, `validate.sh` | Functional validation: all kernels run with fixed inputs at every level; all 15 outputs must be identical |
| `val/` | The 15 saved validation outputs (`<target>_<level>.txt`); the executables are not kept (`validate.sh` rebuilds them) |
| `paper.tex` | The paper (IEEEtran, double column) |
| `A_Static_Comparison_of_GCC_Generated_RV64_and_x86_64_Code_Across_Optimization_Levels.pdf` | The final paper as a PDF (IEEE format, 6 pages) |
| `A_Static_Comparison_of_GCC_Generated_RV64_and_x86_64_Code_Across_Optimization_Levels.pdf` | The final paper as a PDF (IEEE format, 6 pages) |

## Where each paper table and figure comes from

| Paper item | Source |
|---|---|
| Table I, Table II, Figs. 1, 3, 4, 5 | `results.csv` -> `summary.xlsx` (`totals`, `count_vs_O0`, `size_vs_O0`, `totals_nofib`, ratio sheets); drawn by `make_figures.py` |
| Fig. 2 (per kernel at -O2) | `instr_count_by_bench` |
| Fig. 6 (instruction mix) | `mix_percent` |
| Table III and Section IV-E/F numbers | `extra_metrics`, `length_histogram`, `nops_compressed`, `shares_nofib` sheets; `verification.txt` |
| Vectorization ablation (Section IV-F) | `ablation_x86_novec` sheet (formulas) and `ablation_x86_novec.csv` |
| Functional validation (Section III-D) | `validate.sh` (prints the number of distinct outputs; must be 1) |

`verification.txt` lists every number the text quotes, so the paper can be checked against the data in one place.

## Method notes and limitations

- Counts and sizes are **static** (instructions present in the object file), not executed instructions. No performance claim is made.
- No-ops are not counted as instructions, but their bytes remain in `.text` (16 B RV64G, 8 B RV64GC, 4 B x86-64, all at `-O0`).
- Code size is the sum of all `.text*` sections from `size -A`; read-only data (jump tables, up to 72 B) is excluded.
- Objects are not linked, so RISC-V `auipc+jalr` and `lui+addi` pairs that a linker may shorten are counted as two instructions.
- RISC-V is built without the V, Zba and Zbb extensions; x86-64 is baseline (SSE2).
- `make_extra.py` writes some older-style charts; run `make_figures.py` afterwards (as `reproduce.sh` does) for the paper figures.

## AI assistance statement

An AI assistant (Claude, by Anthropic) was used during this project for the following:

- Reviewing the draft paper against the result data and the grading rubric, and listing errors and formatting issues.
- Correcting LaTeX and wording in `paper.tex` (figures, references, Related Work section, page-length trimming).
- Writing the helper scripts `make_figures.py`, `build_summary_extra.py`, `ablation_x86_novec.sh/.py` and `reproduce.sh`.
- Drafting the first versions of this README and of the responsibilities file. The team then reviewed and edited both files and is responsible for their content.

All measurements come from the compiler output and the scripts in this folder; `verification.txt` and `summary.xlsx` are regenerated
from `results.csv` and `out/`.
