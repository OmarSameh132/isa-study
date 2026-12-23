"""Folder layout of the repository, shared by every Python script.

Importing this module moves the working directory to the repository root, so all paths below are
relative to the root no matter where a script is started from.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

BENCH = "bench"                          # the 12 C kernels
OUT = "data/compiler_output"             # .o / .dis / .size for 3 targets x 5 levels
OUT_ABLATION = "data/ablation_output"    # x86-64 -O2/-O3 with and without -fno-tree-vectorize
RESULTS = "results"                      # CSV tables, summary.xlsx, verification.txt
FIGURES = "figures"                      # chart_*.png used by the paper
PARSE_PY = "scripts/parse.py"            # the instruction classifier, re-used by other scripts


def res(name):
    """Path of a file in results/."""
    return os.path.join(RESULTS, name)


def fig(name):
    """Path of a file in figures/."""
    return os.path.join(FIGURES, name)
