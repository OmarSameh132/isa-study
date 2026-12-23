import pandas as pd, numpy as np
from paths import res, fig
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OPTS = ['O0', 'O1', 'O2', 'O3', 'Os']
CFGS = ['x86', 'rv64g', 'rv64gc']
CATS = ['alu','load','store','alu_mem','compare','branch','jump','move_imm','stack','vector','other']

df = pd.read_csv(res('results.csv'))
df['opt'] = pd.Categorical(df['opt'], OPTS, ordered=True)
df['config'] = pd.Categorical(df['config'], CFGS, ordered=True)

def pivot(metric):
    return df.pivot_table(index=['bench', 'config'], columns='opt', values=metric, observed=True)

def geomean(s):
    return float(np.exp(np.log(s).mean()))

# 1. Totals per configuration and level (all benchmarks added up)
totals = df.groupby(['config', 'opt'], observed=True)[['instr_count', 'text_bytes', 'rodata_bytes'] + CATS].sum()
totals['bytes_per_instr'] = totals['text_bytes'] / totals['instr_count']

# 2. Change relative to -O0 (geometric mean of the per-benchmark ratios)
def vs_O0(metric):
    p = pivot(metric)
    r = p.div(p['O0'], axis=0)
    return r.groupby(level='config', observed=True).agg(geomean)

# 3. RISC-V divided by x86, per benchmark and level
def vs_x86(metric):
    p = df.pivot_table(index=['bench', 'opt'], columns='config', values=metric, observed=True)
    return pd.DataFrame({'rv64g/x86': p['rv64g'] / p['x86'],
                         'rv64gc/x86': p['rv64gc'] / p['x86']})

cnt_ratio = vs_x86('instr_count')
size_ratio = vs_x86('text_bytes')

# 4. Instruction mix as a percentage
mix = totals[CATS].div(totals['instr_count'], axis=0) * 100

with pd.ExcelWriter(res('summary.xlsx')) as w:
    totals.to_excel(w, sheet_name='totals')
    pivot('instr_count').to_excel(w, sheet_name='instr_count_by_bench')
    pivot('text_bytes').to_excel(w, sheet_name='text_bytes_by_bench')
    vs_O0('instr_count').to_excel(w, sheet_name='count_vs_O0')
    vs_O0('text_bytes').to_excel(w, sheet_name='size_vs_O0')
    cnt_ratio.to_excel(w, sheet_name='count_ratio_vs_x86')
    size_ratio.to_excel(w, sheet_name='size_ratio_vs_x86')
    cnt_ratio.groupby(level='opt', observed=True).agg(geomean).to_excel(w, sheet_name='count_ratio_geomean')
    size_ratio.groupby(level='opt', observed=True).agg(geomean).to_excel(w, sheet_name='size_ratio_geomean')
    mix.round(2).to_excel(w, sheet_name='mix_percent')

# Charts
for metric, title, fname in [('instr_count', 'Total instruction count', 'chart_count.png'),
                             ('text_bytes', 'Total code size (bytes)', 'chart_size.png')]:
    plt.figure(figsize=(6, 4))
    for c in CFGS:
        plt.plot(OPTS, [totals.loc[(c, o), metric] for o in OPTS], marker='o', label=c)
    plt.title(title + ' by optimization level')
    plt.xlabel('GCC level'); plt.ylabel(metric); plt.legend(); plt.grid(alpha=0.3)
    plt.tight_layout(); plt.savefig(fig(fname), dpi=200); plt.close()

labels = [f'{c}\n{o}' for c in CFGS for o in OPTS]
bottom = np.zeros(len(labels))
plt.figure(figsize=(11, 5))
for cat in CATS:
    vals = np.array([mix.loc[(c, o), cat] for c in CFGS for o in OPTS])
    plt.bar(labels, vals, bottom=bottom, label=cat, color=plt.get_cmap('tab20')(CATS.index(cat)))
    bottom += vals
plt.ylabel('% of instructions'); plt.title('Instruction mix')
plt.legend(bbox_to_anchor=(1.01, 1), loc='upper left'); plt.tight_layout()
plt.savefig(fig('chart_mix.png'), dpi=200); plt.close()

p = pivot('instr_count')[['O2']].unstack('config')['O2'][CFGS]
p.plot(kind='bar', figsize=(10, 4), title='Instruction count at -O2 per benchmark')
plt.ylabel('instructions'); plt.tight_layout(); plt.savefig(fig('chart_bench_O2.png'), dpi=200); plt.close()

print('Wrote summary.xlsx and 4 PNG charts')
