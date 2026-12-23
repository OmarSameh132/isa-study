# A Static Comparison of GCC-Generated RV64 and x86-64 Code Across Optimization Levels

Computer Organization, Fall 2026, Nile University.
Team: Mohamed Mossad, Omar Mohamed, Adham Othman, Marwan Mostafa, Mohamed Bedir.

📄 **Paper:** [`paper/paper.pdf`](paper/paper.pdf) (IEEE conference format, 6 pages)

**Research question.** How do GCC optimization levels affect instruction count, machine-code size and
instruction mix of equivalent C programs compiled for RISC-V (RV64G, RV64GC) and x86-64, and how are the
differences explained by ISA characteristics and compiler code-generation decisions?

Twelve C kernels are compiled with GCC 13.3.0 for x86-64, RV64G and RV64GC at `-O0 -O1 -O2 -O3 -Os`
(3 targets x 5 levels x 12 kernels = 180 object files). Each object file is disassembled and parsed; the
paper reports **static** instruction count, `.text` size and instruction mix.

## Contents

- [Repository layout](#repository-layout)
- [Quick start](#quick-start)
- [Requirements](#requirements-full-reproduction)
- [Pipeline](#pipeline)
- [Where each paper table and figure comes from](#where-each-paper-table-and-figure-comes-from)
- [Method notes and limitations](#method-notes-and-limitations)
- [AI assistance statement](#ai-assistance-statement)

## Repository layout

```
isa-study/
├── reproduce.sh              One command that regenerates every number, table and figure
├── bench/                    The 12 C kernels
├── scripts/                  Compile, parse, analyse and plot (run through reproduce.sh)
├── data/
│   ├── compiler_output/      Saved .o / .dis / .size for all 180 object files (<target>_<level>/)
│   └── ablation_output/      x86-64 -O2/-O3 with and without -fno-tree-vectorize
├── results/                  results.csv, extra_*.csv, ablation_x86_novec.csv, summary.xlsx, verification.txt
├── figures/                  chart_*.png, the figures used in the paper
├── validation/
│   ├── test_main.c           Driver that runs every kernel on fixed inputs
│   └── outputs/              The 15 saved outputs (<target>_<level>.txt)
├── paper/                    paper.tex and paper.pdf
└── docs/                     Responsibilities_File.docx (team responsibilities)
```

## Quick start

```bash
# A) Re-create all numbers, tables and figures from the saved compiler output. Needs only Python 3.
pip install pandas numpy matplotlib openpyxl          # add --break-system-packages on Ubuntu 24.04 if pip refuses
bash reproduce.sh --analysis-only

# B) Full reproduction from the C sources (compile, parse, ablation, analysis, validation). Needs the toolchain below.
bash reproduce.sh

# Build the paper (IEEE conference template)
cd paper && pdflatex paper.tex && pdflatex paper.tex
```

Every script can be started from any folder: shell scripts move to the repository root themselves, and the
Python scripts do the same through `scripts/paths.py`, which holds the folder layout in one place.
`reproduce.sh` stops with a clear message if a tool is missing.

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
(see `scripts/run_all.sh`): `-std=gnu11 -fno-asynchronous-unwind-tables -fno-stack-protector -fno-stack-clash-protection
-fno-pic -fno-pie -ffunction-sections -falign-*=1 -U_FORTIFY_SOURCE`, plus `-march=x86-64 -fcf-protection=none` (x86-64)
or `-march=rv64g|rv64gc -mabi=lp64d` (RISC-V).

Reproducibility check: the x86-64 part was re-run on Ubuntu 24.04 with GCC 13.3.0 and reproduces `results/results.csv`
exactly (24 of 24 kernel/level pairs at `-O2` and `-O3`).

## Pipeline

`reproduce.sh` runs these steps in order. With `--analysis-only`, steps 1 and 3 re-parse the saved output in `data/`
instead of compiling, and step 7 is skipped.

| Step | Script | Reads | Writes |
|---|---|---|---|
| 1 | `scripts/run_all.sh` then `scripts/parse.py` | `bench/*.c` | `data/compiler_output/`, `results/results.csv` (180 rows, 11 instruction categories) |
| 2 | `scripts/make_extra.py` | `results/results.csv`, `data/compiler_output/` | `results/extra_*.csv` (`lea`, `slli`, `div/rem`, compare+branch pairs, ...) |
| 3 | `scripts/ablation_x86_novec.sh` then `.py` | `bench/*.c` | `data/ablation_output/`, `results/ablation_x86_novec.csv` |
| 4 | `scripts/summarize.py` | `results/results.csv` | base sheets of `results/summary.xlsx` |
| 5 | `scripts/build_summary_extra.py` | all of the above | remaining sheets, so **all data is in one spreadsheet** |
| 6 | `scripts/make_figures.py` | `results/results.csv`, `data/compiler_output/` | every paper figure in `figures/`, plus `results/verification.txt` |
| 7 | `scripts/validate.sh` | `bench/*.c`, `validation/test_main.c` | `validation/outputs/`; all 15 outputs must be identical (prints 1) |

The classification rules live only in `scripts/parse.py`; the other scripts load them from there, so every table
and figure uses the same classifier. Validation executables go to `validation/build/`, which is not committed.

## Where each paper table and figure comes from

| Paper item | Source |
|---|---|
| Table I, Table II, Figs. 1, 3, 4, 5 | `results/results.csv` -> `results/summary.xlsx` (`totals`, `count_vs_O0`, `size_vs_O0`, `totals_nofib`, ratio sheets); drawn by `scripts/make_figures.py` |
| Fig. 2 (per kernel at -O2) | `instr_count_by_bench` sheet |
| Fig. 6 (instruction mix) | `mix_percent` sheet |
| Table III and Section IV-E/F numbers | `extra_metrics`, `length_histogram`, `nops_compressed`, `shares_nofib` sheets; `results/verification.txt` |
| Vectorization ablation (Section IV-F) | `ablation_x86_novec` sheet (formulas) and `results/ablation_x86_novec.csv` |
| Functional validation (Section III-D) | `scripts/validate.sh` (prints the number of distinct outputs; must be 1) |

`results/verification.txt` lists every number the text quotes, so the paper can be checked against the data in one place.

## Method notes and limitations

- Counts and sizes are **static** (instructions present in the object file), not executed instructions. No performance claim is made.
- No-ops are not counted as instructions, but their bytes remain in `.text` (16 B RV64G, 8 B RV64GC, 4 B x86-64, all at `-O0`).
- Code size is the sum of all `.text*` sections from `size -A`; read-only data (jump tables, up to 72 B) is excluded.
- Objects are not linked, so RISC-V `auipc+jalr` and `lui+addi` pairs that a linker may shorten are counted as two instructions.
- RISC-V is built without the V, Zba and Zbb extensions; x86-64 is baseline (SSE2).
- `scripts/make_extra.py` writes some older-style charts; `scripts/make_figures.py` runs afterwards (as `reproduce.sh` does) and overwrites them with the paper figures.

## AI assistance statement

An AI assistant (Claude, by Anthropic) was used during this project for the following:

- Reviewing the draft paper against the result data and the grading rubric, and listing errors and formatting issues.
- Correcting LaTeX and wording in `paper.tex` (figures, references, Related Work section, page-length trimming).
- Writing the helper scripts `make_figures.py`, `build_summary_extra.py`, `ablation_x86_novec.sh/.py` and `reproduce.sh`.
- Drafting the first versions of this README and of the responsibilities file. The team then reviewed and edited both files and is responsible for their content.
- Reorganizing the repository into folders and updating the script paths; the regenerated results were checked to be identical to the originals.
- Adding explanatory comments to `scripts/parse.py`, `scripts/run_all.sh`, `validation/test_main.c` and the kernel headers in `bench/`. Comments do not change the compiled code: the x86-64 disassembly of all 60 kernel/level pairs and every regenerated result were checked to be identical.

All measurements come from the compiler output and the scripts in this repository; `results/verification.txt` and
`results/summary.xlsx` are regenerated from `results/results.csv` and `data/compiler_output/`.
