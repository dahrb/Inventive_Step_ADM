"""
Line graph: cfg2 input length (claims + CPA) vs the tool-guided advantage (ΔMCC),
per CPC section, ordered by decreasing text length. Visualises the claim that the
baseline's edge tracks textual richness.
Output -> Figs/Tech_Breakdown/tech_textlen_vs_advantage_cfg2.png
"""
import glob, json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path('/users/sgdbareh/scratch/ADM_JURIX')
FIGS = BASE / 'Figs' / 'Tech_Breakdown'
TESTDIR = BASE / 'Data' / 'TEST'
CPA_MAX_CHARS = 10_000 * 4

SEC_LABEL = {'G': 'G', 'H': 'H', 'A': 'A', 'B': 'B', 'C': 'C', 'F': 'F'}
SEC_FULL  = {'G': 'Physics/Comp.', 'H': 'Electricity', 'A': 'Human Nec.',
             'B': 'Operations', 'C': 'Chemistry', 'F': 'Mechanical'}
SECS = ['G', 'H', 'A', 'B', 'C', 'F']
SEC_COLORS = {'G': '#1565C0', 'H': '#00838F', 'A': '#2E7D32',
              'B': '#6A1B9A', 'C': '#E65100', 'F': '#AD1457'}

def cpc(c):
    s = str(c).strip() if not pd.isna(c) else ''
    return s[0].upper() if s else 'Other'

# ── cfg2 text length per section ──────────────────────────────────────────────
d = pd.read_pickle(BASE / 'Data' / 'test_data_Inv_Step.pkl')
d['sec'] = d['Classification'].apply(cpc); d = d[d['sec'].isin(SECS)].copy()
gt   = d.set_index('Reference')['Outcome'].map({'Reversed': 'Yes', 'Affirmed': 'No'}).to_dict()
csec = d.set_index('Reference')['sec'].to_dict()

def cfg2_wc(ref):
    cdir = TESTDIR / ref; parts = []
    if (cdir / 'claims.txt').exists(): parts.append((cdir / 'claims.txt').read_text(errors='ignore'))
    if (cdir / 'CPA.txt').exists():    parts.append((cdir / 'CPA.txt').read_text(errors='ignore')[:CPA_MAX_CHARS])
    return len(' '.join(parts).split()) if parts else np.nan
d['wc'] = d['Reference'].apply(cfg2_wc)
length = d.groupby('sec')['wc'].agg(['mean', 'median']).reindex(SECS)

# ── base-model cfg2 tool advantage (ΔMCC) per section ─────────────────────────
def mcc(s):
    tp = ((s['verdict']=='Yes') & (s['gt']=='Yes')).sum(); tn = ((s['verdict']=='No')  & (s['gt']=='No')).sum()
    fp = ((s['verdict']=='Yes') & (s['gt']=='No')).sum();  fn = ((s['verdict']=='No')  & (s['gt']=='Yes')).sum()
    den = np.sqrt(float(tp+fp)*(tp+fn)*(tn+fp)*(tn+fn))
    return (tp*tn - fp*fn) / den if den else 0.0

v = pd.read_pickle(BASE / 'Analysis' / '_cache' / 'verdicts.pkl')
v['gt'] = v['case'].map(gt); v['sec'] = v['case'].map(csec)
v = v[(v['exp_cfg']==2) & v['gt'].notna() & v['verdict'].isin(['Yes','No']) & v['sec'].isin(SECS)]
mc = v.groupby(['mode','sec']).apply(mcc, include_groups=False).unstack('mode')
dmcc = (mc['tool'] - mc['baseline']).reindex(SECS)

# ── order by decreasing median text length ────────────────────────────────────
order = length['median'].sort_values(ascending=False).index.tolist()
xi = np.arange(len(order))

fig, axL = plt.subplots(figsize=(10, 5.6))
axR = axL.twinx()

# text length lines (left axis)
axL.plot(xi, [length.loc[s, 'median'] for s in order], '-o', color='#37474F', lw=2.4,
         markersize=8, label='Median cfg$_2$ length', zorder=4)
axL.plot(xi, [length.loc[s, 'mean'] for s in order], '--o', color='#90A4AE', lw=1.8,
         markersize=6, label='Mean cfg$_2$ length', zorder=3)
axL.set_ylabel('cfg$_2$ input length — claims + CPA (words)', fontsize=12, fontweight='bold')
axL.set_ylim(0, max(length['mean']) * 1.15)

# tool advantage line (right axis)
axR.axhline(0, color='#bbb', lw=1, ls=':')
axR.plot(xi, [dmcc[s] for s in order], '-s', color='#00897B', lw=2.4, markersize=9,
         label='Tool advantage (ΔMCC)', zorder=5)
for i, s in enumerate(order):
    axR.annotate(f'{dmcc[s]:+.2f}', (i, dmcc[s]), textcoords='offset points',
                 xytext=(0, 11), ha='center', fontsize=8.5, color='#00695C', fontweight='bold')
axR.set_ylabel('Tool − Baseline MCC', fontsize=12, fontweight='bold', color='#00695C')
axR.tick_params(axis='y', labelcolor='#00695C')
axR.set_ylim(-0.22, 0.40)

axL.set_xticks(xi)
axL.set_xticklabels([f"{SEC_LABEL[s]}\n{SEC_FULL[s]}" for s in order], fontsize=9.5)
for tick, s in zip(axL.get_xticklabels(), order):
    tick.set_color(SEC_COLORS[s]); tick.set_fontweight('bold')
axL.grid(axis='y', alpha=0.25)
axL.spines['top'].set_visible(False); axR.spines['top'].set_visible(False)

# combined legend
h1, l1 = axL.get_legend_handles_labels()
h2, l2 = axR.get_legend_handles_labels()
axL.legend(h1 + h2, l1 + l2, fontsize=9.5, frameon=True, framealpha=0.9,
           edgecolor='#ccc', loc='lower left')

plt.tight_layout()
out = FIGS / 'tech_textlen_vs_advantage_cfg2.png'
plt.savefig(out, bbox_inches='tight', dpi=150)
plt.close()
print("saved", out)
print("\norder (by median length):", order)
print("median len:", [int(length.loc[s,'median']) for s in order])
print("ΔMCC:      ", [round(dmcc[s],3) for s in order])
r = np.corrcoef([length.loc[s,'median'] for s in order], [dmcc[s] for s in order])[0,1]
print(f"Pearson r (median length vs ΔMCC): {r:.3f}")
