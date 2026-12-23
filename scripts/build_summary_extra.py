#!/usr/bin/env python3
"""Add the numbers that the paper quotes but summary.xlsx did not contain.

Run after run_all.sh (results.csv, out/) and ablation_x86_novec.sh (ablation_x86_novec.csv):

    python3 build_summary_extra.py

It opens summary.xlsx, fills down blank label cells in the existing sheets, and (re)creates these sheets:
  extra_metrics, totals_nofib, length_histogram, nops_compressed, shares_nofib, ablation_x86_novec
Running it twice gives the same workbook.  After running, recalculate formulas (LibreOffice) if you
need cached values for the ablation sheet; Excel does this automatically when the file is opened.
"""
import csv
import glob
import os
import re

import numpy as np
import openpyxl
import pandas as pd

from paths import OUT, PARSE_PY, res
exec(open(PARSE_PY).read().split("rows = []")[0])      # parse_line, classify_x86/rv, CATS, read_size

OPTS = ["O0", "O1", "O2", "O3", "Os"]
CFGS = ["x86", "rv64g", "rv64gc"]
df = pd.read_csv(res("results.csv"))
wb = openpyxl.load_workbook(res("summary.xlsx"))


def new_sheet(name, header, rows):
    if name in wb.sheetnames:
        del wb[name]
    ws = wb.create_sheet(name)
    ws.append(header)
    for r in rows:
        ws.append(list(r))
    return ws


# ---------------------------------------------------------------- 1. un-merge label cells (pandas exported merged cells)
for ws in wb:
    for rng in list(ws.merged_cells.ranges):
        top = ws.cell(rng.min_row, rng.min_col).value
        ws.unmerge_cells(str(rng))
        for row in ws.iter_rows(min_row=rng.min_row, max_row=rng.max_row, min_col=rng.min_col, max_col=rng.max_col):
            for c in row:
                c.value = top
# ---------------------------------------------------------------- 2. CSVs that already exist
for name, path in (("extra_metrics", res("extra_metrics.csv")), ("totals_nofib", res("extra_totals_nofib.csv"))):
    with open(path) as f:
        rd = list(csv.reader(f))
    rows = [[float(x) if re.fullmatch(r"-?\d+\.\d+", x) else int(x) if re.fullmatch(r"-?\d+", x) else x
             for x in r] for r in rd[1:]]
    new_sheet(name, rd[0], rows)

# ---------------------------------------------------------------- 3. exact instruction lengths
def section_sizes(path):
    sz = {}
    for line in open(path):
        p = line.split()
        if len(p) >= 2 and p[0].startswith(".text") and p[1].isdigit():
            sz[p[0]] = int(p[1])
    return sz


hist = {c: {} for c in CFGS}
stat = {(c, o): dict(counted=0, nop=0, n=0, comp=0) for c in CFGS for o in OPTS}
for d in sorted(glob.glob(OUT + "/*_O*")):
    cfg, opt = os.path.basename(d).split("_")
    for dis in sorted(glob.glob(d + "/*.dis")):
        sz = section_sizes(dis[:-4] + ".size")
        blocks, names = [], []
        for line in open(dis):
            m = re.match(r"Disassembly of section (\S+):", line)
            if m:
                blocks.append([]); names.append(m.group(1)); continue
            r = parse_line(line)
            if r and blocks:
                cls = classify_x86(*r) if cfg == "x86" else classify_rv(*r)
                blocks[-1].append((int(line.split(":")[0], 16), r[0], cls))
        for name, blk in zip(names, blocks):
            for k, (addr, mn, cls) in enumerate(blk):
                L = (blk[k + 1][0] if k + 1 < len(blk) else sz[name]) - addr
                s = stat[(cfg, opt)]
                if cls is None:
                    s["nop"] += L
                    continue
                s["counted"] += L; s["n"] += 1
                hist[cfg][L] = hist[cfg].get(L, 0) + 1
                if cfg != "x86" and mn.startswith("c."):
                    s["comp"] += 1

rows = []
for c in CFGS:
    n = sum(hist[c].values())
    mean = sum(L * v for L, v in hist[c].items()) / n
    rows.append([c, n, round(mean, 3)] + [hist[c].get(L, 0) for L in range(1, 11)])
new_sheet("length_histogram", ["config", "instructions", "mean_length_bytes"] +
          [f"len_{L}B" for L in range(1, 11)], rows)

tt = df.groupby(["config", "opt"])["text_bytes"].sum()
rows = []
for c in CFGS:
    for o in OPTS:
        s = stat[(c, o)]
        assert s["counted"] + s["nop"] == tt[(c, o)]          # sanity: bytes add up to size -A
        rows.append([c, o, s["n"], s["counted"], s["nop"], int(tt[(c, o)]), s["comp"],
                     round(s["comp"] / s["n"], 4) if c == "rv64gc" else None,
                     round(s["counted"] / s["n"], 3)])
new_sheet("nops_compressed", ["config", "opt", "instructions", "bytes_of_counted_instr", "nop_bytes",
                              "text_bytes", "compressed_instr", "compressed_share", "mean_length_B"], rows)

# ---------------------------------------------------------------- 4. shares without fib
nf = df[df.bench != "fib"].groupby(["config", "opt"])[CATS + ["instr_count"]].sum()
rows = []
for c in ("x86", "rv64g"):
    for o in OPTS:
        r = nf.loc[(c, o)]
        mem = r["load"] + r["store"] + r["alu_mem"]
        rows.append([c, o, int(r["instr_count"]), int(mem), round(mem / r["instr_count"], 4),
                     round((mem + r["stack"]) / r["instr_count"], 4), int(r["compare"]), int(r["branch"]),
                     round((r["compare"] + r["branch"]) / r["instr_count"], 4),
                     round(r["branch"] / r["instr_count"], 4)])
new_sheet("shares_nofib", ["config", "opt", "instr_count_no_fib", "load+store+alu_mem", "mem_share",
                           "mem_share_incl_push_pop", "compare", "cond_branch",
                           "cmp+jcc_share (compare+branch)/N", "branch_share"], rows)

# ---------------------------------------------------------------- 5. ablation sheet (with formulas)
ab = pd.read_csv(res("ablation_x86_novec.csv"))
rv = df[df.config.isin(["rv64g", "rv64gc"])]
ws_rows = []
for o in ("O2", "O3"):
    for b in sorted(df.bench.unique()):
        g = lambda v, col: int(ab[(ab.opt == o) & (ab.variant == v) & (ab.bench == b)][col].iloc[0])
        r = lambda c, col: int(rv[(rv.config == c) & (rv.opt == o) & (rv.bench == b)][col].iloc[0])
        ws_rows.append([o, b, g("base", "instr_count"), g("novec", "instr_count"), r("rv64g", "instr_count"),
                        g("base", "text_bytes"), g("novec", "text_bytes"), r("rv64g", "text_bytes"),
                        r("rv64gc", "text_bytes"), g("base", "vector"), g("novec", "vector")])
ws = new_sheet("ablation_x86_novec",
               ["opt", "bench", "x86_count", "x86_novec_count", "rv64_count", "x86_bytes", "x86_novec_bytes",
                "rv64g_bytes", "rv64gc_bytes", "x86_vector_instr", "x86_novec_vector_instr"], ws_rows)
# summary block: formulas over the fixed row ranges (O2 = rows 2-13, O3 = rows 14-25)
hdr = ["opt", "x86_total", "x86_novec_total", "x86_total_no_fib", "x86_novec_total_no_fib", "rv64_total_no_fib",
       "count_ratio_geomean (x86)", "count_ratio_geomean (x86 novec)", "size_ratio_RV64G (x86)",
       "size_ratio_RV64G (x86 novec)", "size_ratio_RV64GC (x86)", "size_ratio_RV64GC (x86 novec)"]
for j, h in enumerate(hdr):
    ws.cell(1, 13 + j, h)
for k, (o, a, z) in enumerate((("O2", 2, 13), ("O3", 14, 25))):
    r = 2 + k
    col = lambda c: f"{c}{a}:{c}{z}"
    geo = lambda num, den: f"=EXP(SUMPRODUCT(LN({col(num)}/{col(den)}))/12)"
    vals = [o, f"=SUM({col('C')})", f"=SUM({col('D')})",
            f'=SUMIFS({col("C")},{col("B")},"<>fib")', f'=SUMIFS({col("D")},{col("B")},"<>fib")',
            f'=SUMIFS({col("E")},{col("B")},"<>fib")',
            geo("E", "C"), geo("E", "D"), geo("H", "F"), geo("H", "G"), geo("I", "F"), geo("I", "G")]
    for j, v in enumerate(vals):
        ws.cell(r, 13 + j, v)
ws.cell(5, 13, "Source: ablation_x86_novec.csv (gcc 13.3.0, flags of run_all.sh plus -fno-tree-vectorize) and results.csv "
               "(RISC-V). 'novec' = vectorization disabled; ratios are RISC-V / x86-64, geometric mean over 12 kernels.")

wb.save(res("summary.xlsx"))
print(res("summary.xlsx"), "updated:", wb.sheetnames)
