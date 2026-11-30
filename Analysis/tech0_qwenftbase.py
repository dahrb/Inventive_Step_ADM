"""
tech0 bar chart (accuracy & MCC, tool vs baseline by CPC section) for the
Qwen model fine-tuned on the BASELINE SFT data (QWEN_TEST_FTBASE).
Mirrors Fig 0 of tech_breakdown.py. Output -> Figs/Tech_Breakdown/.
"""
import glob, json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats as sp

BASE = Path('/users/sgdbareh/scratch/ADM_JURIX')
FIGS = BASE / 'Figs' / 'Tech_Breakdown'
FTDIR = 'QWEN_TEST_FTBASE'
CFG   = 2   # match the RQ4 base-model chart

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

# ── ground truth + section map ────────────────────────────────────────────────
tm = pd.read_pickle(BASE / 'Data' / 'test_data_Inv_Step.pkl')
tm['sec'] = tm['Classification'].apply(cpc)
gt  = tm.set_index('Reference')['Outcome'].map({'Reversed': 'Yes', 'Affirmed': 'No'}).to_dict()
csec = tm.set_index('Reference')['sec'].to_dict()
sec_n = tm[tm['sec'].isin(SEC_ORDER)]['sec'].value_counts()

# ── load fine-tuned verdicts ──────────────────────────────────────────────────
rows = []
for f in glob.glob(str(BASE / FTDIR / '*' / 'results_main_*_config*_both_False.json')):
    nm = Path(f).name
    mode = 'tool' if '_tool_' in nm else 'baseline'
    cfg  = int(nm.split('config')[1][0])
    for run, cases in json.load(open(f)).items():
        for case, verdict in cases.items():
            rows.append((mode, cfg, run, case, str(verdict)))
v = pd.DataFrame(rows, columns=['mode', 'exp_cfg', 'run', 'case', 'verdict'])
v['gt']  = v['case'].map(gt)
v['sec'] = v['case'].map(csec)
v = v[(v['exp_cfg'] == CFG) & v['gt'].notna()
      & v['verdict'].isin(['Yes', 'No']) & v['sec'].isin(SEC_ORDER)].copy()
v['correct'] = v['verdict'] == v['gt']

def mcc(s):
    tp = ((s['verdict']=='Yes') & (s['gt']=='Yes')).sum(); tn = ((s['verdict']=='No')  & (s['gt']=='No')).sum()
    fp = ((s['verdict']=='Yes') & (s['gt']=='No')).sum();  fn = ((s['verdict']=='No')  & (s['gt']=='Yes')).sum()
    den = np.sqrt(float(tp+fp)*(tp+fn)*(tn+fp)*(tn+fn))
    return (tp*tn - fp*fn) / den if den else 0.0

acc_cell = (v.groupby(['mode', 'sec', 'run'])['correct'].mean()
             .reset_index(name='acc'))
mcc_cell = (v.groupby(['mode', 'sec', 'run']).apply(mcc, include_groups=False)
             .reset_index(name='MCC'))
cell = acc_cell.merge(mcc_cell, on=['mode', 'sec', 'run'])

agg_acc = cell.groupby(['mode', 'sec'])['acc'].mean().unstack('mode')
agg_mcc = cell.groupby(['mode', 'sec'])['MCC'].mean().unstack('mode')
ci_acc = cell.groupby(['mode', 'sec'])['acc'].apply(
    lambda x: sp.sem(x) * sp.t.ppf(0.975, len(x)-1) if len(x)>1 else 0.0).unstack('mode')
ci_mcc = cell.groupby(['mode', 'sec'])['MCC'].apply(
    lambda x: sp.sem(x) * sp.t.ppf(0.975, len(x)-1) if len(x)>1 else 0.0).unstack('mode')

# ── plot (identical treatment to tech_breakdown Fig 0) ────────────────────────
x = np.arange(len(SEC_ORDER)); w = 0.34
ACC_YLIM = (0.30, 0.97); MCC_YLIM = (-0.15, 0.55)
fig, (axA, axM) = plt.subplots(2, 1, figsize=(14, 10))
xlabels = [f"{SEC_LABEL[s]}\n(n={sec_n.get(s,0)})" for s in SEC_ORDER]

for ax, agg, ci, ylabel, ylim, title, show_xlabels in [
    (axA, agg_acc, ci_acc, 'Accuracy', ACC_YLIM,
     'Accuracy — Tool vs Baseline by CPC Section (Qwen-FT · baseline-SFT)', False),
    (axM, agg_mcc, ci_mcc, 'MCC', MCC_YLIM,
     'MCC — Tool vs Baseline by CPC Section (Qwen-FT · baseline-SFT)', True),
]:
    yrange = ylim[1] - ylim[0]
    for k, mode in enumerate(['baseline', 'tool']):
        vals = [agg.loc[s, mode] for s in SEC_ORDER]
        errs = [ci.loc[s, mode]  for s in SEC_ORDER]
        ax.bar(x + (k - 0.5)*w, vals, w, color=MODE_COLORS[mode], label=mode.title(),
               edgecolor='white', linewidth=0.6, zorder=3, alpha=0.90)
        ax.errorbar(x + (k - 0.5)*w, vals, yerr=errs, fmt='none', color='#333',
                    capsize=4, lw=1.2, zorder=4)
        for xi, (val, e) in enumerate(zip(vals, errs)):
            ax.text(xi + (k - 0.5)*w, max(val, 0) + e + yrange * 0.012,
                    f'{val:.2f}', ha='center', va='bottom', fontsize=8.5, color='#222')
    for xi, s in enumerate(SEC_ORDER):
        delta = agg.loc[s, 'tool'] - agg.loc[s, 'baseline']
        top   = max(agg.loc[s, 'tool'], agg.loc[s, 'baseline'])
        top  += max(ci.loc[s, 'tool'], ci.loc[s, 'baseline'])
        color = '#1B5E20' if delta >= 0 else '#B71C1C'
        ax.text(xi, top + yrange * 0.065, f'Δ{delta:+.2f}', ha='center', va='bottom',
                fontsize=9.5, fontweight='bold', color=color)
    ax.set_xlim(-0.5, len(SEC_ORDER) - 0.5); ax.set_ylim(*ylim)
    ax.set_ylabel(ylabel, fontsize=13, fontweight='bold')
    ax.set_title(title, fontsize=13, fontweight='bold')
    ax.legend(fontsize=11, frameon=False)
    ax.grid(axis='y', alpha=0.3); ax.spines[['top', 'right']].set_visible(False)
    ax.set_xticks(x)
    if show_xlabels:
        ax.set_xticklabels(xlabels, fontsize=10, rotation=25, ha='right')
        for tick, s in zip(ax.get_xticklabels(), SEC_ORDER):
            tick.set_color(SEC_COLORS[s])
    else:
        ax.set_xticklabels([])

plt.tight_layout()
out = FIGS / f'tech0_bar_qwenftbase_cfg{CFG}.png'
plt.savefig(out, bbox_inches='tight', dpi=150)
plt.close()
print("saved", out)

print("\nAccuracy (rows=mode, cols=section):\n", agg_acc.T.reindex(columns=SEC_ORDER).round(3))
print("\nMCC:\n", agg_mcc.T.reindex(columns=SEC_ORDER).round(3))
print("\nΔAcc (tool−baseline):\n", (agg_acc['tool'] - agg_acc['baseline']).reindex(SEC_ORDER).round(3))
print("\nΔMCC (tool−baseline):\n", (agg_mcc['tool'] - agg_mcc['baseline']).reindex(SEC_ORDER).round(3))
