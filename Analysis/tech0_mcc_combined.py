"""
Combined MCC-only version of the tech0 bar chart (cfg2):
  (left)  base models, zero-shot        — from verdicts.pkl
  (right) Qwen fine-tuned on baseline SFT — from QWEN_TEST_FTBASE
Tool vs baseline mode, by CPC section. Output -> Figs/Tech_Breakdown/.
"""
import glob, json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats as sp

BASE = Path('/users/sgdbareh/scratch/ADM_JURIX')
FIGS = BASE / 'Figs' / 'Tech_Breakdown'
CFG  = 2

SEC_LABEL = {'G': 'G · Physics/Computing', 'H': 'H · Electricity',
             'A': 'A · Human Necessities', 'B': 'B · Operations/Transport',
             'C': 'C · Chemistry',         'F': 'F · Mechanical Eng.'}
SEC_ORDER  = ['G', 'H', 'A', 'B', 'C', 'F']
SEC_COLORS = {'G': '#1565C0', 'H': '#00838F', 'A': '#2E7D32',
              'B': '#6A1B9A', 'C': '#E65100', 'F': '#AD1457'}
MODE_COLORS = {'baseline': '#8E24AA', 'tool': '#00897B'}

def cpc(c):
    s = str(c).strip() if not pd.isna(c) else ''
    return s[0].upper() if s else 'Other'

tm = pd.read_pickle(BASE / 'Data' / 'test_data_Inv_Step.pkl')
tm['sec'] = tm['Classification'].apply(cpc)
gt   = tm.set_index('Reference')['Outcome'].map({'Reversed': 'Yes', 'Affirmed': 'No'}).to_dict()
csec = tm.set_index('Reference')['sec'].to_dict()
sec_n = tm[tm['sec'].isin(SEC_ORDER)]['sec'].value_counts()

def mcc(s):
    tp = ((s['verdict']=='Yes') & (s['gt']=='Yes')).sum(); tn = ((s['verdict']=='No')  & (s['gt']=='No')).sum()
    fp = ((s['verdict']=='Yes') & (s['gt']=='No')).sum();  fn = ((s['verdict']=='No')  & (s['gt']=='Yes')).sum()
    den = np.sqrt(float(tp+fp)*(tp+fn)*(tn+fp)*(tn+fn))
    return (tp*tn - fp*fn) / den if den else 0.0

def annotate(v):
    v = v[(v['exp_cfg'] == CFG) & v['gt'].notna()
          & v['verdict'].isin(['Yes', 'No']) & v['sec'].isin(SEC_ORDER)].copy()
    cell = (v.groupby(['mode', 'sec', 'run']).apply(mcc, include_groups=False)
             .reset_index(name='MCC'))
    agg = cell.groupby(['mode', 'sec'])['MCC'].mean().unstack('mode')
    ci  = cell.groupby(['mode', 'sec'])['MCC'].apply(
        lambda x: sp.sem(x) * sp.t.ppf(0.975, len(x)-1) if len(x)>1 else 0.0).unstack('mode')
    return agg, ci

# ── base models ───────────────────────────────────────────────────────────────
vb = pd.read_pickle(BASE / 'Analysis' / '_cache' / 'verdicts.pkl').copy()
vb['gt'] = vb['case'].map(gt); vb['sec'] = vb['case'].map(csec)
agg_b, ci_b = annotate(vb)

# ── fine-tuned Qwen (baseline-SFT and ADM-SFT) ────────────────────────────────
def load_ft(dirn):
    rows = []
    for f in glob.glob(str(BASE / dirn / '*' / 'results_main_*_config*_both_False.json')):
        nm = Path(f).name
        mode = 'tool' if '_tool_' in nm else 'baseline'
        cfg  = int(nm.split('config')[1][0])
        for run, cases in json.load(open(f)).items():
            for case, verdict in cases.items():
                rows.append((mode, cfg, run, case, str(verdict)))
    d = pd.DataFrame(rows, columns=['mode', 'exp_cfg', 'run', 'case', 'verdict'])
    d['gt'] = d['case'].map(gt); d['sec'] = d['case'].map(csec)
    return d

agg_f, ci_f = annotate(load_ft('QWEN_TEST_FTBASE'))   # baseline-SFT
agg_a, ci_a = annotate(load_ft('QWEN_TEST_FT'))        # ADM-SFT

# ── plot: two MCC panels side by side ─────────────────────────────────────────
x = np.arange(len(SEC_ORDER)); w = 0.34
YLIM = (-0.22, 0.50)
DELTA_Y = 0.455   # fixed header row for the Δ annotations, inside the panel
fig, axes = plt.subplots(3, 1, figsize=(9, 13.5), sharex=True, sharey=True)
xlabels = [f"{SEC_LABEL[s]}\n(n={sec_n.get(s,0)})" for s in SEC_ORDER]

panels = [
    (axes[0], agg_b, ci_b, 'Base models (zero-shot)'),
    (axes[1], agg_f, ci_f, 'Qwen fine-tuned (baseline-SFT)'),
    (axes[2], agg_a, ci_a, 'Qwen fine-tuned (ADM-SFT)'),
]
bar_handles = None
for ax, agg, ci, title in panels:
    for k, mode in enumerate(['baseline', 'tool']):
        vals = [agg.loc[s, mode] for s in SEC_ORDER]
        errs = [ci.loc[s, mode]  for s in SEC_ORDER]
        ax.bar(x + (k - 0.5)*w, vals, w, color=MODE_COLORS[mode], label=mode.title(),
               edgecolor='white', linewidth=0.6, zorder=3, alpha=0.90)
        ax.errorbar(x + (k - 0.5)*w, vals, yerr=errs, fmt='none', color='#333',
                    capsize=4, lw=1.2, zorder=4)
        for xi, val in enumerate(vals):
            # label at the bar tip (not the CI whisker), clamped inside the panel
            if val >= 0:
                y = min(val + 0.012, DELTA_Y - 0.03); va = 'bottom'
            else:
                y = max(val - 0.012, YLIM[0] + 0.02); va = 'top'
            ax.text(xi + (k - 0.5)*w, y, f'{val:.2f}',
                    ha='center', va=va, fontsize=8, color='#222', zorder=5)
    for xi, s in enumerate(SEC_ORDER):
        delta = agg.loc[s, 'tool'] - agg.loc[s, 'baseline']
        color = '#1B5E20' if delta >= 0 else '#B71C1C'
        ax.text(xi, DELTA_Y, f'Δ{delta:+.2f}', ha='center', va='center',
                fontsize=9, fontweight='bold', color=color, zorder=6)
    bar_handles = ax.get_legend_handles_labels()
    ax.axhline(0, color='#888', lw=0.8, zorder=2)
    ax.axhspan(-0.05, 0.05, color='#eee', alpha=0.6, zorder=0)
    ax.set_xlim(-0.5, len(SEC_ORDER) - 0.5); ax.set_ylim(*YLIM)
    ax.set_title(title, fontsize=12, fontweight='bold', pad=16)
    ax.set_ylabel('MCC', fontsize=12, fontweight='bold')
    ax.grid(axis='y', alpha=0.3); ax.spines[['top', 'right']].set_visible(False)
    ax.set_xticks(x)

axes[-1].set_xticklabels(xlabels, fontsize=9, rotation=25, ha='right')
for tick, s in zip(axes[-1].get_xticklabels(), SEC_ORDER):
    tick.set_color(SEC_COLORS[s])

fig.legend(*bar_handles, fontsize=11, frameon=False, ncol=2,
           loc='upper center', bbox_to_anchor=(0.5, 0.995))
plt.tight_layout(rect=[0, 0, 1, 0.97])
out = FIGS / f'tech0_mcc_combined_cfg{CFG}.png'
plt.savefig(out, bbox_inches='tight', dpi=150)
plt.close()
print("saved", out)
print("\nBase ΔMCC:\n", (agg_b['tool']-agg_b['baseline']).reindex(SEC_ORDER).round(3))
print("\nFT   ΔMCC:\n", (agg_f['tool']-agg_f['baseline']).reindex(SEC_ORDER).round(3))
