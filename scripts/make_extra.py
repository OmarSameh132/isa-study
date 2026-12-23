"""Extra analysis and figures for the paper (does not modify parse.py, summarize.py or the original charts).

Run from anywhere:  python3 scripts/make_extra.py
Reads  : results/results.csv, data/compiler_output/<config>_<opt>/<bench>.dis
Writes : results/extra_metrics.csv  (per config/opt feature counts, all benchmarks)
         results/extra_totals_nofib.csv, results/extra_ratios_geomean.csv
         figures/chart_totals_nofib.png, chart_ratio_vs_x86.png, chart_ratio_heatmap.png, chart_enc_length.png
"""
import glob, os, re
from paths import OUT, PARSE_PY, res
from paths import fig as _fig
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Re-use exactly the classification rules of parse.py (everything before read_size()).
_src = open(PARSE_PY).read().split('def read_size')[0]
exec(_src)   # defines INSN, parse_line, classify_x86, classify_rv, ...

OPTS = ['O0', 'O1', 'O2', 'O3', 'Os']
CFGS = ['x86', 'rv64g', 'rv64gc']
COL = {'x86': '#1f77b4', 'rv64g': '#ff7f0e', 'rv64gc': '#2ca02c'}
plt.rcParams.update({'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8,
                     'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.alpha': 0.3, 'savefig.dpi': 300})

df = pd.read_csv(res('results.csv'))
geo = lambda s: float(np.exp(np.log(s).mean()))

# ---------------------------------------------------------------- 1. totals without fib
nf = df[df.bench != 'fib']
tot_nf = nf.groupby(['config', 'opt'])[['instr_count', 'text_bytes']].sum().reset_index()
tot_nf.to_csv(res('extra_totals_nofib.csv'), index=False)

fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.3))
for a, m, yl in zip(ax, ['instr_count', 'text_bytes'], ['Instructions (static)', '.text size (bytes)']):
    for c, ls, mk in [('x86', '-', 'o'), ('rv64g', '-', 's'), ('rv64gc', '--', '^')]:
        y = [tot_nf[(tot_nf.config == c) & (tot_nf.opt == o)][m].iloc[0] for o in OPTS]
        a.plot(OPTS, y, ls=ls, marker=mk, ms=4, lw=1.3, color=COL[c], label=c)
    a.set_ylabel(yl); a.set_xlabel('GCC optimization level')
ax[0].legend(loc='upper right', frameon=False)
ax[0].set_title('(a) Instruction count, 11 kernels (no fib)')
ax[1].set_title('(b) Code size, 11 kernels (no fib)')
plt.tight_layout(); plt.savefig(_fig('chart_totals_nofib.png')); plt.close()

# ---------------------------------------------------------------- 2. geomean ratio vs x86
p_cnt = df.pivot_table(index=['bench', 'opt'], columns='config', values='instr_count')
p_sz = df.pivot_table(index=['bench', 'opt'], columns='config', values='text_bytes')
r_cnt = (p_cnt['rv64g'] / p_cnt['x86']).groupby(level='opt').agg(geo).reindex(OPTS)
r_sz_g = (p_sz['rv64g'] / p_sz['x86']).groupby(level='opt').agg(geo).reindex(OPTS)
r_sz_gc = (p_sz['rv64gc'] / p_sz['x86']).groupby(level='opt').agg(geo).reindex(OPTS)
fig, ax = plt.subplots(figsize=(3.4, 2.3))
w = 0.26; x = np.arange(5)
ax.bar(x - w, r_cnt.values, w, color='#7f7f7f', label='Count (rv64g = rv64gc)')
ax.bar(x, r_sz_g.values, w, color=COL['rv64g'], label='Size, rv64g')
ax.bar(x + w, r_sz_gc.values, w, color=COL['rv64gc'], label='Size, rv64gc')
ax.axhline(1.0, color='k', lw=0.8)
ax.set_xticks(x); ax.set_xticklabels(OPTS)
ax.set_ylabel('RISC-V / x86-64 (geo. mean)'); ax.set_xlabel('GCC optimization level')
ax.legend(frameon=False, loc='upper right', ncol=1)
ax.set_ylim(0, 2.1)
plt.tight_layout(); plt.savefig(_fig('chart_ratio_vs_x86.png')); plt.close()
pd.DataFrame({'count_ratio': r_cnt, 'size_ratio_rv64g': r_sz_g, 'size_ratio_rv64gc': r_sz_gc}).to_csv(res('extra_ratios_geomean.csv'))

# ---------------------------------------------------------------- 3. heat map of count ratio
benches = sorted(df.bench.unique())
H = np.array([[p_cnt.loc[(b, o), 'rv64g'] / p_cnt.loc[(b, o), 'x86'] for o in OPTS] for b in benches])
fig, ax = plt.subplots(figsize=(3.4, 3.3))
im = ax.imshow(np.log2(H), cmap='RdBu_r', vmin=-1.6, vmax=1.6, aspect='auto')
ax.set_xticks(range(5)); ax.set_xticklabels(OPTS)
ax.set_yticks(range(len(benches))); ax.set_yticklabels([b.replace('_', r'\_') if False else b for b in benches])
ax.grid(False)
for i in range(len(benches)):
    for j in range(5):
        ax.text(j, i, f'{H[i, j]:.2f}', ha='center', va='center', fontsize=6.5,
                color='white' if abs(np.log2(H[i, j])) > 0.9 else 'black')
cb = plt.colorbar(im, ax=ax, fraction=0.05, pad=0.02)
cb.set_ticks([-1, 0, 1]); cb.set_ticklabels(['0.5x', '1x', '2x']); cb.ax.tick_params(labelsize=6.5)
ax.set_xlabel('GCC optimization level')
plt.tight_layout(); plt.savefig(_fig('chart_ratio_heatmap.png')); plt.close()

# ---------------------------------------------------------------- 4. feature counts + instruction lengths
rows = []
len_hist = {c: {} for c in CFGS}
RV_STACK = re.compile(r'\((sp|s0)\)')
X86_STACK = re.compile(r'\[(rsp|rbp)')
for d in sorted(glob.glob(OUT + '/*_O*')):
    cfg, opt = os.path.basename(d).split('_')
    f = dict(config=cfg, opt=opt, stack_mem=0, other_mem=0, lea=0, scaled_idx=0, slli=0, auipc=0, lui=0,
             divrem=0, movabs=0, call=0, push_pop=0, cmp_jcc_pairs=0)
    for dis in sorted(glob.glob(d + '/*.dis')):
        bench = os.path.basename(dis)[:-4]
        recs = []   # (addr, mn, ops, cls) in file order, reset at section boundaries
        blocks = [[]]
        for line in open(dis):
            if line.startswith('Disassembly of section'):
                blocks.append([])
                continue
            r = parse_line(line)
            if not r:
                continue
            mn, ops = r
            addr = int(line.split(':')[0], 16)
            cls = classify_x86(mn, ops) if cfg == 'x86' else classify_rv(mn, ops)
            blocks[-1].append((addr, mn, ops, cls))
        for blk in blocks:
            for k, (addr, mn, ops, cls) in enumerate(blk):
                if cls is None:
                    continue
                if k + 1 < len(blk):                       # length = distance to next instruction
                    L = blk[k + 1][0] - addr
                    len_hist[cfg][L] = len_hist[cfg].get(L, 0) + 1
                base = mn[2:] if mn.startswith('c.') else mn
                if cfg == 'x86':
                    if cls in ('load', 'store', 'alu_mem'):
                        f['stack_mem' if X86_STACK.search(ops) else 'other_mem'] += 1
                    if cls == 'stack':
                        f['push_pop'] += 1
                    if mn == 'lea': f['lea'] += 1
                    elif '*' in ops and '[' in ops: f['scaled_idx'] += 1
                    if mn in ('div', 'idiv'): f['divrem'] += 1
                    if mn == 'movabs': f['movabs'] += 1
                    if mn == 'call': f['call'] += 1
                    if cls == 'compare': f['cmp_jcc_pairs'] += 1
                else:
                    if cls in ('load', 'store'):
                        f['stack_mem' if RV_STACK.search(ops) else 'other_mem'] += 1
                    if base == 'slli': f['slli'] += 1
                    if base == 'auipc': f['auipc'] += 1
                    if base == 'lui': f['lui'] += 1
                    if base in ('div', 'divu', 'rem', 'remu', 'divw', 'divuw', 'remw', 'remuw'): f['divrem'] += 1
    rows.append(f)
ex = pd.DataFrame(rows).groupby(['config', 'opt'], sort=False).sum().reset_index()
ex['stack_mem_share'] = (ex.stack_mem + (ex.push_pop if 'push_pop' in ex else 0)) / \
                        (ex.stack_mem + ex.other_mem + ex.push_pop)
ex.to_csv(res('extra_metrics.csv'), index=False)
print(ex.to_string())

# instruction-length histogram
fig, ax = plt.subplots(figsize=(3.4, 2.2))
Ls = list(range(1, 11))
def pct(cfg):
    h = len_hist[cfg]; n = sum(h.values())
    return [100 * h.get(L, 0) / n for L in Ls]
w = 0.28; x = np.arange(len(Ls))
ax.bar(x - w, pct('x86'), w, color=COL['x86'], label='x86-64')
ax.bar(x, pct('rv64g'), w, color=COL['rv64g'], label='rv64g')
ax.bar(x + w, pct('rv64gc'), w, color=COL['rv64gc'], label='rv64gc')
ax.set_xticks(x); ax.set_xticklabels(Ls)
ax.set_xlabel('Instruction length (bytes)'); ax.set_ylabel('% of static instructions')
ax.legend(frameon=False)
plt.tight_layout(); plt.savefig(_fig('chart_enc_length.png')); plt.close()
for c in CFGS:
    h = len_hist[c]; n = sum(h.values())
    print(c, '(approximate length histogram, last instruction of each function skipped; exact values: make_figures.py -> verification.txt)')
print('Wrote figures')
