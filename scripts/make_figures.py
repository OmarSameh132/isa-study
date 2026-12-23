#!/usr/bin/env python3
"""Regenerate every figure of the paper and print the numbers quoted in the text.

Run from anywhere (paths are resolved from the repository root):

    python3 scripts/make_figures.py

Needs : results/results.csv, data/compiler_output/<config>_<opt>/<bench>.dis and .size (from run_all.sh)
Writes: figures/chart_totals.png, chart_totals_nofib.png, chart_bench_O2.png,
        chart_ratio_vs_x86.png, chart_ratio_heatmap.png, chart_mix.png,
        chart_enc_length.png, and results/verification.txt
Pip   : pip install pandas numpy matplotlib

The classification rules are NOT duplicated here: they are taken from parse.py, so the figures
always agree with results.csv.
"""
import glob
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from paths import OUT, PARSE_PY, res
from paths import fig as _fig

# ----------------------------------------------------------------------------- shared setup
# Re-use the exact classifier of parse.py (everything before read_size()).
exec(open(PARSE_PY).read().split("def read_size")[0])  # INSN, parse_line, classify_x86/rv, CATS

OPTS = ["O0", "O1", "O2", "O3", "Os"]
OPT_LBL = ["-O0", "-O1", "-O2", "-O3", "-Os"]
CFGS = ["x86", "rv64g", "rv64gc"]
NAME = {"x86": "x86-64", "rv64g": "RV64G", "rv64gc": "RV64GC"}   # same spelling as the paper
COL = {"x86": "#0072B2", "rv64g": "#E69F00", "rv64gc": "#009E73"}
STYLE = {"x86": ("-", "o"), "rv64g": ("-", "s"), "rv64gc": ("--", "^")}

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.3, "savefig.dpi": 300, "savefig.bbox": "tight",
})

df = pd.read_csv(res("results.csv"))
geo = lambda s: float(np.exp(np.log(s).mean()))
report = []                                   # lines for verification.txt


def say(s=""):
    print(s)
    report.append(s)


def total(frame, col):
    g = frame.groupby(["config", "opt"])[col].sum()
    return lambda c: [g[(c, o)] for o in OPTS]


# ----------------------------------------------------------------------------- Fig. 1 / Fig. 3
def totals_figure(frame, fname, tag):
    cnt, txt = total(frame, "instr_count"), total(frame, "text_bytes")
    fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.05))
    for a, f, yl, ttl in [(ax[0], cnt, "Instructions (static)", f"(a) Instruction count, {tag}"),
                          (ax[1], txt, ".text size (bytes)", f"(b) Code size, {tag}")]:
        for c in CFGS:
            ls, mk = STYLE[c]
            a.plot(OPT_LBL, f(c), ls=ls, marker=mk, ms=4, lw=1.3, color=COL[c], label=NAME[c])
        a.set_ylabel(yl)
        a.set_xlabel("GCC optimization level")
        a.set_title(ttl)
    h, l = ax[0].get_legend_handles_labels()          # one shared legend above both panels
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(_fig(fname))
    plt.close(fig)


totals_figure(df, "chart_totals.png", "12 kernels")
totals_figure(df[df.bench != "fib"], "chart_totals_nofib.png", "11 kernels (no fib)")

# ----------------------------------------------------------------------------- Fig. 2 (per kernel, -O2)
p2 = df[df.opt == "O2"].pivot_table(index="bench", columns="config", values="instr_count")[CFGS]
YMAX = 40
fig, ax = plt.subplots(figsize=(7.0, 2.15))
x = np.arange(len(p2))
w = 0.27
for k, c in enumerate(CFGS):
    ax.bar(x + (k - 1) * w, p2[c].clip(upper=YMAX), w, color=COL[c], label=NAME[c])
for i, b in enumerate(p2.index):                      # annotate bars that are clipped
    if p2.loc[b].max() > YMAX:
        ax.text(i, YMAX + 0.6, " / ".join(str(int(v)) for v in p2.loc[b]), ha="center",
                va="bottom", fontsize=6.5)
ax.set_ylim(0, YMAX + 5)
ax.set_xticks(x)
ax.set_xticklabels(p2.index, rotation=35, ha="right")
ax.set_ylabel("Instructions (static) at -O2")
ax.set_xlabel("Kernel")
ax.legend(frameon=False, ncol=3, loc="upper left")
fig.tight_layout()
fig.savefig(_fig("chart_bench_O2.png"))
plt.close(fig)

# ----------------------------------------------------------------------------- Fig. 4 / 5 (ratios)
pc = df.pivot_table(index=["bench", "opt"], columns="config", values="instr_count")
ps = df.pivot_table(index=["bench", "opt"], columns="config", values="text_bytes")
r_cnt = (pc["rv64g"] / pc["x86"]).groupby(level="opt").agg(geo).reindex(OPTS)
r_sz_g = (ps["rv64g"] / ps["x86"]).groupby(level="opt").agg(geo).reindex(OPTS)
r_sz_gc = (ps["rv64gc"] / ps["x86"]).groupby(level="opt").agg(geo).reindex(OPTS)

fig, ax = plt.subplots(figsize=(3.4, 2.4))
x = np.arange(5)
w = 0.26
ax.bar(x - w, r_cnt.values, w, color="#7f7f7f", label="Count (RV64G = RV64GC)")
ax.bar(x, r_sz_g.values, w, color=COL["rv64g"], label="Size, RV64G")
ax.bar(x + w, r_sz_gc.values, w, color=COL["rv64gc"], label="Size, RV64GC")
ax.axhline(1.0, color="k", lw=0.8)
ax.set_xticks(x)
ax.set_xticklabels(OPT_LBL)
ax.set_ylim(0, 2.5)                                   # head-room so the legend never covers bars
ax.set_ylabel("RISC-V / x86-64 (geo. mean)")
ax.set_xlabel("GCC optimization level")
ax.legend(frameon=False, loc="upper center", ncol=1)
fig.tight_layout()
fig.savefig(_fig("chart_ratio_vs_x86.png"))
plt.close(fig)

benches = sorted(df.bench.unique())
H = np.array([[pc.loc[(b, o), "rv64g"] / pc.loc[(b, o), "x86"] for o in OPTS] for b in benches])
fig, ax = plt.subplots(figsize=(3.4, 2.9))
im = ax.imshow(np.log2(H), cmap="RdBu_r", vmin=-1.6, vmax=1.6, aspect="auto")
ax.set_xticks(range(5))
ax.set_xticklabels(OPT_LBL)
ax.set_yticks(range(len(benches)))
ax.set_yticklabels(benches)
ax.grid(False)
for i in range(len(benches)):
    for j in range(5):
        ax.text(j, i, f"{H[i, j]:.2f}", ha="center", va="center", fontsize=6.5,
                color="white" if abs(np.log2(H[i, j])) > 0.9 else "black")
from mpl_toolkits.axes_grid1 import make_axes_locatable
cax = make_axes_locatable(ax).append_axes("right", size="5%", pad=0.08)   # same height as the heat map
cb = plt.colorbar(im, cax=cax)
cb.set_ticks([-1, 0, 1])
cb.set_ticklabels(["0.5x", "1x", "2x"])
cb.ax.tick_params(labelsize=6.5)
ax.set_xlabel("GCC optimization level")
fig.tight_layout()
fig.savefig(_fig("chart_ratio_heatmap.png"))
plt.close(fig)

# ----------------------------------------------------------------------------- Fig. 6 (instruction mix)
MIXCOL = {"alu": "#0072B2", "load": "#56B4E9", "store": "#E69F00", "alu_mem": "#F0E442",
          "compare": "#009E73", "branch": "#CC79A7", "jump": "#D55E00", "move_imm": "#999999",
          "stack": "#8C564B", "vector": "#000000", "other": "#E5E5E5"}
tot = df.groupby(["config", "opt"])[CATS].sum()
mix = tot.div(tot.sum(axis=1), axis=0) * 100
fig, ax = plt.subplots(figsize=(7.0, 2.45))
xs, labels = [], []
pos = 0
centres = []
for c in CFGS:
    start = pos
    bottom = np.zeros(5)
    for cat in CATS:
        vals = np.array([mix.loc[(c, o), cat] for o in OPTS])
        ax.bar(np.arange(5) + start, vals, 0.8, bottom=bottom, color=MIXCOL[cat],
               edgecolor="white", linewidth=0.3, label=cat if c == "x86" else None)
        bottom += vals
    labels += OPT_LBL
    centres.append(start + 2)
    pos += 6
ax.set_xticks([i + 6 * g for g in range(3) for i in range(5)])
ax.set_xticklabels(labels, rotation=45, ha="right")
for cx, c in zip(centres, CFGS):
    ax.text(cx, -0.24, NAME[c], ha="center", va="top", fontsize=8, fontweight="bold",
            transform=ax.get_xaxis_transform())
ax.set_ylabel("% of static instructions")
ax.set_ylim(0, 100)
ax.set_xlim(-0.7, 16.7)
ax.grid(axis="x", visible=False)
ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", frameon=False, title="Category")
fig.tight_layout()
fig.savefig(_fig("chart_mix.png"))
plt.close(fig)

# ----------------------------------------------------------------------------- exact instruction lengths
# Length of an instruction = distance to the next instruction.  The LAST instruction of a function
# section has no successor, so its length is section size - its address.  (make_extra.py skipped
# those, which biased the x86-64 mean upwards: 3.57 instead of 3.48.)
def section_sizes(path):
    sizes = {}
    for line in open(path):
        p = line.split()
        if len(p) >= 2 and p[0].startswith(".text") and p[1].isdigit():
            sizes[p[0]] = int(p[1])
    return sizes


len_hist = {c: {} for c in CFGS}
nop_bytes = {c: {o: 0 for o in OPTS} for c in CFGS}
counted_bytes = {c: {o: 0 for o in OPTS} for c in CFGS}
compressed = {c: {o: 0 for o in OPTS} for c in CFGS}
n_instr = {c: {o: 0 for o in OPTS} for c in CFGS}
for d in sorted(glob.glob(OUT + "/*_O*")):
    cfg, opt = os.path.basename(d).split("_")
    for dis in sorted(glob.glob(d + "/*.dis")):
        sz = section_sizes(dis[:-4] + ".size")
        blocks, names = [], []
        for line in open(dis):
            m = re.match(r"Disassembly of section (\S+):", line)
            if m:
                blocks.append([])
                names.append(m.group(1))
                continue
            r = parse_line(line)
            if r and blocks:
                mn, ops = r
                addr = int(line.split(":")[0], 16)
                cls = classify_x86(mn, ops) if cfg == "x86" else classify_rv(mn, ops)
                blocks[-1].append((addr, mn, cls))
        for name, blk in zip(names, blocks):
            for k, (addr, mn, cls) in enumerate(blk):
                end = blk[k + 1][0] if k + 1 < len(blk) else sz[name]
                L = end - addr
                if cls is None:
                    nop_bytes[cfg][opt] += L
                    continue
                counted_bytes[cfg][opt] += L
                n_instr[cfg][opt] += 1
                len_hist[cfg][L] = len_hist[cfg].get(L, 0) + 1
                if cfg != "x86" and mn.startswith("c."):
                    compressed[cfg][opt] += 1

fig, ax = plt.subplots(figsize=(3.4, 2.3))
Ls = list(range(1, 11))
x = np.arange(len(Ls))
w = 0.28
for k, c in enumerate(CFGS):
    h = len_hist[c]
    n = sum(h.values())
    ax.bar(x + (k - 1) * w, [100 * h.get(L, 0) / n for L in Ls], w, color=COL[c], label=NAME[c])
ax.set_xticks(x)
ax.set_xticklabels(Ls)
ax.set_xlabel("Instruction length (bytes)")
ax.set_ylabel("% of static instructions")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(_fig("chart_enc_length.png"))
plt.close(fig)

# ----------------------------------------------------------------------------- numbers quoted in the paper
say("=== Numbers quoted in the paper (compare with the text) ===")
tt = df.groupby(["config", "opt"])[["instr_count", "text_bytes"]].sum()
say("\n-- Table I (N, bytes, B/I)")
for o in OPTS:
    say(f"{o}: N x86={tt.loc[('x86', o), 'instr_count']} RV={tt.loc[('rv64g', o), 'instr_count']} | "
        f"B x86={tt.loc[('x86', o), 'text_bytes']} RV64G={tt.loc[('rv64g', o), 'text_bytes']} "
        f"RV64GC={tt.loc[('rv64gc', o), 'text_bytes']} | "
        f"B/I x86={tt.loc[('x86', o), 'text_bytes'] / tt.loc[('x86', o), 'instr_count']:.2f} "
        f"RV64GC={tt.loc[('rv64gc', o), 'text_bytes'] / tt.loc[('rv64gc', o), 'instr_count']:.2f}")

say("\n-- No-ops: not counted as instructions, but their bytes are inside .text")
for c in CFGS:
    say(f"{NAME[c]:7s} nop bytes per level: " + ", ".join(f"{o}={nop_bytes[c][o]}" for o in OPTS))
for c in CFGS:
    for o in OPTS:       # sanity check: counted bytes + nop bytes must equal size -A
        assert counted_bytes[c][o] + nop_bytes[c][o] == tt.loc[(c, o), "text_bytes"], (c, o)
say("(sanity check passed: counted bytes + nop bytes == .text size for all 15 configurations)")

say("\n-- Mean instruction length, ALL instructions (last instruction of each function included)")
for c in CFGS:
    n = sum(sum(h for h in [len_hist[c][L]]) for L in len_hist[c])
    mean = sum(L * v for L, v in len_hist[c].items()) / n
    say(f"{NAME[c]:7s} n={n}  mean={mean:.2f}  " +
        "  ".join(f"{L}B:{100 * len_hist[c][L] / n:.0f}%" for L in sorted(len_hist[c])))
nc = sum(len_hist["rv64gc"].values())
say(f"RV64GC 2-byte share overall: {100 * len_hist['rv64gc'].get(2, 0) / nc:.1f}%")
say("RV64GC compressed share per level: " +
    ", ".join(f"{o}={100 * compressed['rv64gc'][o] / n_instr['rv64gc'][o]:.0f}%" for o in OPTS))
say("RV64GC bytes per instruction, counted instructions only: " +
    ", ".join(f"{o}={counted_bytes['rv64gc'][o] / n_instr['rv64gc'][o]:.2f}" for o in OPTS))

say("\n-- Memory-touching share (load+store+alu_mem), fib excluded")
nf = df[df.bench != "fib"].groupby(["config", "opt"])[CATS + ["instr_count"]].sum()
for c in ("x86", "rv64g"):
    say(f"{NAME[c]:6s} " + ", ".join(
        f"{o}={100 * (nf.loc[(c, o), 'load'] + nf.loc[(c, o), 'store'] + nf.loc[(c, o), 'alu_mem']) / nf.loc[(c, o), 'instr_count']:.1f}%"
        for o in OPTS))
say("x86-64 incl. push/pop: " + ", ".join(
    f"{o}={100 * (nf.loc[('x86', o), 'load'] + nf.loc[('x86', o), 'store'] + nf.loc[('x86', o), 'alu_mem'] + nf.loc[('x86', o), 'stack']) / nf.loc[('x86', o), 'instr_count']:.1f}%"
    for o in OPTS))

say("\n-- -O2, fib excluded: cmp/test+jcc vs fused branches")
x2, r2 = nf.loc[("x86", "O2")], nf.loc[("rv64g", "O2")]
say(f"x86-64: compare={x2['compare']} branch={x2['branch']} of {x2['instr_count']} -> "
    f"(cmp+jcc instructions)/N = {100 * (x2['compare'] + x2['branch']) / x2['instr_count']:.1f}%  "
    f"cmp-only/N = {100 * x2['compare'] / x2['instr_count']:.1f}%")
say(f"RISC-V: branch={r2['branch']} of {r2['instr_count']} -> {100 * r2['branch'] / r2['instr_count']:.1f}%")

say("\n-- Mix, all kernels (%)")
for c in ("x86", "rv64g"):
    say(f"{NAME[c]} move_imm: " + ", ".join(f"{o}={mix.loc[(c, o), 'move_imm']:.1f}" for o in OPTS))

say("\nFigures written: chart_totals, chart_totals_nofib, chart_bench_O2, chart_ratio_vs_x86, "
    "chart_ratio_heatmap, chart_mix, chart_enc_length (.png)")
open(res("verification.txt"), "w").write("\n".join(report) + "\n")
