"""
Technology-domain breakdown: baseline vs tool mode performance.
Groups by CPC section (first letter of Classification field).
Outputs go to Figs/Tech_Breakdown/.
"""

from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import matplotlib.patches as mpatches
from matplotlib.colors import Normalize
from scipy import stats as sp

BASE = Path('/users/sgdbareh/scratch/ADM_JURIX')
FIGS = BASE / 'Figs' / 'Tech_Breakdown'
FIGS.mkdir(parents=True, exist_ok=True)

plt.rcParams['figure.dpi'] = 120

# ── CPC section labels / ordering ────────────────────────────────────────────
SEC_LABEL = {
    'G': 'G · Physics/Computing',
    'H': 'H · Electricity',
    'A': 'A · Human Necessities',
    'B': 'B · Operations/Transport',
    'C': 'C · Chemistry',
    'F': 'F · Mechanical Eng.',
}
SEC_ORDER  = ['G', 'H', 'A', 'B', 'C', 'F']   # D(1) and E(8) excluded
SEC_COLORS = {
    'G': '#1565C0',
    'H': '#00838F',
    'A': '#2E7D32',
    'B': '#6A1B9A',
    'C': '#E65100',
    'F': '#AD1457',
}

def cpc_section(cls):
    s = str(cls).strip() if not pd.isna(cls) else ''
    return s[0].upper() if s else 'Other'

# ── model / mode styling ──────────────────────────────────────────────────────
MODELS       = ['GPT', 'Llama', 'Qwen']
MODEL_COLORS = {'GPT': '#1565C0', 'Llama': '#1B5E20', 'Qwen': '#B71C1C'}
MODEL_MARKER = {'GPT': 'o', 'Llama': 's', 'Qwen': '^'}
MODE_STYLE   = {
    'baseline': dict(ls='--', marker='s', lw=2.2, color='#8E24AA'),
    'tool':     dict(ls='-',  marker='o', lw=2.2, color='#00897B'),
}
MODE_COLORS  = {'baseline': '#8E24AA', 'tool': '#00897B'}
MODE_HATCH   = {'baseline': '', 'tool': ''}

# ── ground truth + metadata ───────────────────────────────────────────────────
test_meta = pd.read_pickle(BASE / 'Data' / 'test_data_Inv_Step.pkl')
test_meta['sec']    = test_meta['Classification'].apply(cpc_section)
test_meta['domain'] = test_meta['sec'].apply(lambda s: SEC_LABEL.get(s, 'Other'))
gt_test      = test_meta.set_index('Reference')['Outcome'].map(
                   {'Reversed': 'Yes', 'Affirmed': 'No'}).to_dict()
case_sec     = test_meta.set_index('Reference')['sec'].to_dict()
sec_n        = test_meta[test_meta['sec'].isin(SEC_ORDER)]['sec'].value_counts()

print("CPC section sizes (test set):")
for s in SEC_ORDER:
    print(f"  {SEC_LABEL[s]:<35} n={sec_n.get(s, 0)}")

# ── load & annotate verdicts ──────────────────────────────────────────────────
vdf = pd.read_pickle(BASE / 'Analysis' / '_cache' / 'verdicts.pkl')
vdf['gt']  = vdf['case'].map(gt_test)
vdf['sec'] = vdf['case'].map(case_sec)
vdf = vdf[vdf['gt'].notna() & vdf['verdict'].isin(['Yes', 'No'])
          & vdf['sec'].isin(SEC_ORDER)].copy()
vdf['correct'] = vdf['verdict'] == vdf['gt']

# ── load & annotate ADM traces (tool only) ───────────────────────────────────
tdf = pd.read_pickle(BASE / 'Analysis' / '_cache' / 'adm_traces.pkl')
tdf['gt']  = tdf['case'].map(gt_test)
tdf['sec'] = tdf['case'].map(case_sec)
tdf = tdf[tdf['gt'].notna() & tdf['sec'].isin(SEC_ORDER)
          & (tdf['mode'] == 'tool')].copy()
tdf['correct']  = tdf['verdict'] == tdf['gt']
tdf['err_type'] = np.where(tdf['correct'], '',
                  np.where(tdf['verdict'] == 'No', 'FN', 'FP'))

# ── helpers ───────────────────────────────────────────────────────────────────
def mci(vals):
    vals = np.asarray(vals, float)
    n = len(vals)
    m = vals.mean() if n else np.nan
    e = sp.sem(vals) * sp.t.ppf(0.975, n - 1) if n > 1 else 0.0
    return m, e

def mcc(sub):
    tp = ((sub['verdict']=='Yes') & (sub['gt']=='Yes')).sum()
    tn = ((sub['verdict']=='No')  & (sub['gt']=='No')).sum()
    fp = ((sub['verdict']=='Yes') & (sub['gt']=='No')).sum()
    fn = ((sub['verdict']=='No')  & (sub['gt']=='Yes')).sum()
    den = np.sqrt(float(tp+fp)*(tp+fn)*(tn+fp)*(tn+fn))
    return (tp*tn - fp*fn) / den if den else 0.0

def rates(sub):
    yes = sub['gt'] == 'Yes'; no = ~yes
    tp  = ((sub['verdict']=='Yes') & yes).sum()
    fp  = ((sub['verdict']=='Yes') & no).sum()
    fn  = ((sub['verdict']=='No')  & yes).sum()
    return pd.Series({
        'FNR':  fn  / max(yes.sum(), 1),
        'FPR':  fp  / max(no.sum(),  1),
        'P':    tp  / max(tp + fp, 1),
        'R':    tp  / max(tp + fn, 1),
        'acc':  sub['correct'].mean(),
    })

# ── per-run metric tables ─────────────────────────────────────────────────────
cell = (vdf.groupby(['model', 'mode', 'sec', 'run'], group_keys=True)
           .apply(rates, include_groups=False).reset_index())
mcell = (vdf.groupby(['model', 'mode', 'sec', 'run'], group_keys=True)
            .apply(mcc, include_groups=False).reset_index(name='MCC'))
cell = cell.merge(mcell, on=['model', 'mode', 'sec', 'run'])

# =============================================================================
# Fig 0 — Bar chart: Accuracy & MCC side-by-side, tool vs baseline, per section
# =============================================================================
TECH0_CFG = 2   # bar chart restricted to a single exp-config
print(f"\n[Fig 0] Bar chart: tool vs baseline by CPC section (cfg{TECH0_CFG})...")

# cfg-specific per-run metric table (other figures stay pooled)
v0 = vdf[vdf['exp_cfg'] == TECH0_CFG]
cell0 = (v0.groupby(['model', 'mode', 'sec', 'run'], group_keys=True)
            .apply(rates, include_groups=False).reset_index())
mcell0 = (v0.groupby(['model', 'mode', 'sec', 'run'], group_keys=True)
             .apply(mcc, include_groups=False).reset_index(name='MCC'))
cell0 = cell0.merge(mcell0, on=['model', 'mode', 'sec', 'run'])

agg_acc = cell0.groupby(['mode', 'sec'])['acc'].mean().unstack('mode')
agg_mcc = cell0.groupby(['mode', 'sec'])['MCC'].mean().unstack('mode')
# per-run CI
ci_acc = cell0.groupby(['mode', 'sec'])['acc'].apply(
    lambda x: sp.sem(x) * sp.t.ppf(0.975, len(x)-1) if len(x)>1 else 0.0
).unstack('mode')
ci_mcc = cell0.groupby(['mode', 'sec'])['MCC'].apply(
    lambda x: sp.sem(x) * sp.t.ppf(0.975, len(x)-1) if len(x)>1 else 0.0
).unstack('mode')

x = np.arange(len(SEC_ORDER))
w = 0.34

# headroom above bars: reserve space for value labels + delta line
ACC_YLIM = (0.30, 0.97)
MCC_YLIM = (-0.05, 0.55)

fig, (axA, axM) = plt.subplots(2, 1, figsize=(14, 10))

xlabels = [f"{SEC_LABEL[s]}\n(n={sec_n.get(s,0)})" for s in SEC_ORDER]

for ax, agg, ci, ylabel, ylim, title, show_xlabels in [
    (axA, agg_acc, ci_acc, 'Accuracy', ACC_YLIM,
     'Accuracy — Tool vs Baseline by CPC Section', False),
    (axM, agg_mcc, ci_mcc, 'MCC', MCC_YLIM,
     'MCC — Tool vs Baseline by CPC Section', True),
]:
    yrange = ylim[1] - ylim[0]
    for k, mode in enumerate(['baseline', 'tool']):
        vals = [agg.loc[s, mode] for s in SEC_ORDER]
        errs = [ci.loc[s, mode]  for s in SEC_ORDER]
        ax.bar(x + (k - 0.5)*w, vals, w,
               color=MODE_COLORS[mode], label=mode.title(),
               edgecolor='white', linewidth=0.6, zorder=3, alpha=0.90)
        ax.errorbar(x + (k - 0.5)*w, vals, yerr=errs,
                    fmt='none', color='#333', capsize=4, lw=1.2, zorder=4)
        for xi, (v, e) in enumerate(zip(vals, errs)):
            ax.text(xi + (k - 0.5)*w, max(v, 0) + e + yrange * 0.012,
                    f'{v:.2f}', ha='center', va='bottom', fontsize=8.5, color='#222')

    # delta annotations above the taller bar
    for xi, s in enumerate(SEC_ORDER):
        delta = agg.loc[s, 'tool'] - agg.loc[s, 'baseline']
        top   = max(agg.loc[s, 'tool'], agg.loc[s, 'baseline'])
        top  += max(ci.loc[s, 'tool'], ci.loc[s, 'baseline'])
        color = '#1B5E20' if delta >= 0 else '#B71C1C'
        ax.text(xi, top + yrange * 0.065, f'Δ{delta:+.2f}',
                ha='center', va='bottom', fontsize=9.5,
                fontweight='bold', color=color)

    ax.set_xlim(-0.5, len(SEC_ORDER) - 0.5)
    ax.set_ylim(*ylim)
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
plt.savefig(FIGS / 'tech0_bar_tool_vs_baseline.png', bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech0_bar_tool_vs_baseline.png")

# =============================================================================
# Fig 1 — Accuracy by section: per model + aggregate (dot + CI)
# =============================================================================
print("[Fig 1] Accuracy by section (per model)...")

fig, axes = plt.subplots(1, len(SEC_ORDER), figsize=(17, 5.5), sharey=True)
for ax, sec in zip(axes, SEC_ORDER):
    for xi, model in enumerate(MODELS):
        for mode in ['baseline', 'tool']:
            sub = cell[(cell['model']==model) & (cell['mode']==mode) & (cell['sec']==sec)]
            m, e = mci(sub['acc'].values)
            ax.errorbar(xi + (0.18 if mode=='tool' else -0.18), m, yerr=e,
                        capsize=4, **MODE_STYLE[mode], zorder=3)
    # aggregate
    for mode in ['baseline', 'tool']:
        sub = cell[(cell['mode']==mode) & (cell['sec']==sec)]
        m, e = mci(sub['acc'].values)
        ax.errorbar(len(MODELS) + (0.18 if mode=='tool' else -0.18), m, yerr=e,
                    capsize=5, **MODE_STYLE[mode], zorder=3, markersize=9)
    ax.axhline(0.5, color='#ccc', ls=':', lw=0.8)
    ax.set_xticks(range(len(MODELS)+1))
    ax.set_xticklabels(MODELS + ['Agg'], fontsize=9)
    ax.set_title(f'{SEC_LABEL[sec]}\n(n={sec_n.get(sec,0)})',
                 fontsize=9, fontweight='bold', color=SEC_COLORS[sec])
    ax.set_ylim(0.3, 0.85)
    ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)

axes[0].set_ylabel('Accuracy', fontsize=12, fontweight='bold')
handles = [mpatches.Patch(color=MODE_COLORS[m], label=m.title()) for m in ['baseline','tool']]
axes[-1].legend(handles=handles, fontsize=10, frameon=False, loc='lower right')
plt.tight_layout()
plt.savefig(FIGS / 'tech1_accuracy_by_section.png', bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech1_accuracy_by_section.png")

# =============================================================================
# Fig 2 — MCC by section: per model panels + aggregate (line chart)
# =============================================================================
print("[Fig 2] MCC by section (line chart per model)...")

fig, axes = plt.subplots(1, len(MODELS)+1, figsize=(18, 5.5), sharey=True)
for ax, model in list(zip(axes[:-1], MODELS)) + [(axes[-1], None)]:
    label = model if model else 'Aggregate'
    color = MODEL_COLORS.get(model, '#37474F')
    for mode in ['baseline', 'tool']:
        ms, es = [], []
        for sec in SEC_ORDER:
            sub = cell[(cell['mode']==mode) & (cell['sec']==sec)]
            if model:
                sub = sub[sub['model']==model]
            m, e = mci(sub['MCC'].values)
            ms.append(m); es.append(e)
        ax.errorbar(range(len(SEC_ORDER)), ms, yerr=es, capsize=4,
                    label=mode.title(), **MODE_STYLE[mode])
    ax.axhline(0, color='#aaa', ls=':', lw=0.8)
    ax.axhspan(-0.05, 0.05, color='#e8e8e8', alpha=0.5, zorder=0)
    ax.set_xticks(range(len(SEC_ORDER)))
    ax.set_xticklabels([s for s in SEC_ORDER], fontsize=10)
    # color x tick labels
    for tick, sec in zip(ax.get_xticklabels(), SEC_ORDER):
        tick.set_color(SEC_COLORS[sec])
    ax.set_title(label, fontsize=12, fontweight='bold', color=color)
    ax.set_ylim(-0.15, 0.55)
    ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)
    if ax == axes[0]:
        ax.set_ylabel('MCC', fontsize=12, fontweight='bold')
        ax.legend(fontsize=10, frameon=False)

plt.tight_layout()
plt.savefig(FIGS / 'tech2_mcc_by_section.png', bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech2_mcc_by_section.png")

# =============================================================================
# Fig 3 — FNR / FPR bars: per section × model, baseline vs tool
# =============================================================================
print("[Fig 3] FNR/FPR by section...")

fig, axes = plt.subplots(2, len(SEC_ORDER), figsize=(18, 8),
                         sharey='row', sharex=False)
for ci, sec in enumerate(SEC_ORDER):
    for ri, metric in enumerate(['FNR', 'FPR']):
        ax = axes[ri][ci]
        for k, mode in enumerate(['baseline', 'tool']):
            ms = [cell[(cell['model']==m) & (cell['mode']==mode) &
                       (cell['sec']==sec)][metric].mean()
                  for m in MODELS]
            es = [mci(cell[(cell['model']==m) & (cell['mode']==mode) &
                           (cell['sec']==sec)][metric].values)[1]
                  for m in MODELS]
            xi = np.arange(len(MODELS)) + (0.19 if mode=='tool' else -0.19)
            ax.bar(xi, ms, 0.38, color=MODE_COLORS[mode], alpha=0.88,
                   label=mode.title(), edgecolor='white', zorder=3)
            ax.errorbar(xi, ms, yerr=es, fmt='none', color='#333',
                        capsize=3, zorder=4)
        ax.set_xticks(range(len(MODELS)))
        ax.set_xticklabels(MODELS, fontsize=9)
        ax.set_ylim(0, 1.05)
        ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)
        if ri == 0:
            ax.set_title(f'{SEC_LABEL[sec]}\n(n={sec_n.get(sec,0)})',
                         fontsize=9, fontweight='bold', color=SEC_COLORS[sec])
        if ci == 0:
            ax.set_ylabel(['False-neg. rate (FNR)', 'False-pos. rate (FPR)'][ri],
                          fontsize=11, fontweight='bold')

handles = [mpatches.Patch(color=MODE_COLORS[m], label=m.title()) for m in ['baseline','tool']]
axes[0][-1].legend(handles=handles, fontsize=10, frameon=False)
plt.tight_layout()
plt.savefig(FIGS / 'tech3_fnr_fpr_by_section.png', bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech3_fnr_fpr_by_section.png")

# =============================================================================
# Fig 4 — Heatmap: ΔMCC and ΔAcc (tool − baseline), model × section
# =============================================================================
print("[Fig 4] Tool gain heatmap...")

fig, axes = plt.subplots(1, 2, figsize=(15, 5))
row_labels = MODELS + ['Aggregate']

for ax, metric, title in [(axes[0], 'MCC', 'ΔMCC  (tool − baseline)'),
                          (axes[1], 'acc', 'ΔAcc  (tool − baseline)')]:
    mat = np.zeros((len(row_labels), len(SEC_ORDER)))
    for ri, model in enumerate(MODELS):
        for ci, sec in enumerate(SEC_ORDER):
            t = cell[(cell['model']==model)&(cell['mode']=='tool')    &(cell['sec']==sec)][metric].mean()
            b = cell[(cell['model']==model)&(cell['mode']=='baseline')&(cell['sec']==sec)][metric].mean()
            mat[ri, ci] = t - b
    for ci, sec in enumerate(SEC_ORDER):
        t = cell[(cell['mode']=='tool')    &(cell['sec']==sec)][metric].mean()
        b = cell[(cell['mode']=='baseline')&(cell['sec']==sec)][metric].mean()
        mat[len(MODELS), ci] = t - b

    vmax = max(abs(mat).max(), 0.01)
    im = ax.imshow(mat, cmap='RdYlGn', vmin=-vmax, vmax=vmax, aspect='auto')
    for ri in range(mat.shape[0]):
        for ci in range(mat.shape[1]):
            v = mat[ri, ci]
            ax.text(ci, ri, f'{v:+.3f}', ha='center', va='center',
                    fontsize=11, fontweight='bold',
                    color='white' if abs(v) > 0.6*vmax else '#222')
    ax.set_xticks(range(len(SEC_ORDER)))
    ax.set_xticklabels(SEC_ORDER, fontsize=11)
    for tick, sec in zip(ax.get_xticklabels(), SEC_ORDER):
        tick.set_color(SEC_COLORS[sec])
    ax.set_yticks(range(len(row_labels)))
    ax.set_yticklabels(row_labels, fontsize=11)
    ax.set_title(title, fontsize=13, fontweight='bold')
    plt.colorbar(im, ax=ax, shrink=0.85, label='delta')

plt.tight_layout()
plt.savefig(FIGS / 'tech4_tool_gain_heatmap.png', bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech4_tool_gain_heatmap.png")

# =============================================================================
# Fig 5 — Config sensitivity (MCC across cfg1-3) per section
# =============================================================================
print("[Fig 5] Config sensitivity by section...")

cfg_cell = (vdf.groupby(['model', 'mode', 'sec', 'exp_cfg', 'run'], group_keys=True)
               .apply(mcc, include_groups=False).reset_index(name='MCC'))
cfg_mean = cfg_cell.groupby(['model', 'mode', 'sec', 'exp_cfg'])['MCC'].mean().reset_index()
cfg_lbl  = {1: 'cfg1\nAppeal', 2: 'cfg2\nTech', 3: 'cfg3\nFull'}

fig, axes = plt.subplots(1, len(SEC_ORDER), figsize=(18, 5.5), sharey=True)
for ax, sec in zip(axes, SEC_ORDER):
    for mode in ['baseline', 'tool']:
        sub = cfg_mean[(cfg_mean['mode']==mode) & (cfg_mean['sec']==sec)]
        agg = sub.groupby('exp_cfg')['MCC'].mean()
        ax.plot([1,2,3], [agg.get(c, np.nan) for c in [1,2,3]],
                label=mode.title(), **MODE_STYLE[mode])
        for model in MODELS:
            ms = sub[sub['model']==model].groupby('exp_cfg')['MCC'].mean()
            ax.plot([1,2,3], [ms.get(c, np.nan) for c in [1,2,3]],
                    color=MODE_COLORS[mode], alpha=0.2, lw=1,
                    ls=MODE_STYLE[mode]['ls'])
    ax.axhline(0, color='#aaa', ls=':', lw=0.8)
    ax.axhspan(-0.05, 0.05, color='#e8e8e8', alpha=0.5, zorder=0)
    ax.set_xticks([1,2,3])
    ax.set_xticklabels([cfg_lbl[c] for c in [1,2,3]], fontsize=8)
    ax.set_title(f'{SEC_LABEL[sec]}\n(n={sec_n.get(sec,0)})',
                 fontsize=9, fontweight='bold', color=SEC_COLORS[sec])
    ax.set_ylim(-0.2, 0.65)
    ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)

axes[0].set_ylabel('MCC', fontsize=12, fontweight='bold')
axes[0].legend(fontsize=9, frameon=False)
plt.tight_layout()
plt.savefig(FIGS / 'tech5_config_sensitivity_by_section.png', bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech5_config_sensitivity_by_section.png")

# =============================================================================
# Fig 6 — ADM node error share by section (tool, cfg3)
# =============================================================================
print("[Fig 6] Node error share by section...")

tool3 = tdf[tdf['exp_cfg'] == 3].copy()

def share_by_node(sub):
    e = sub[~sub['correct']]
    return e['term_node'].value_counts() / len(e) if len(e) else pd.Series(dtype=float)

all_share = share_by_node(tool3)
order = [n for n in all_share.sort_values(ascending=False).index
         if all_share.get(n, 0) >= 0.02][:8]

x = np.arange(len(order))
fig, axes = plt.subplots(1, len(SEC_ORDER), figsize=(18, 5.5), sharey=True)
for ax, sec in zip(axes, SEC_ORDER):
    sub = tool3[tool3['sec'] == sec]
    sec_share = share_by_node(sub)
    vals = [sec_share.get(n, 0) for n in order]
    ax.bar(x, vals, color=SEC_COLORS[sec], edgecolor='white',
           linewidth=0.5, zorder=3, alpha=0.88)
    glob_vals = [all_share.get(n, 0) for n in order]
    ax.step(np.append(x - 0.5, x[-1]+0.5),
            np.append(glob_vals, glob_vals[-1]),
            where='post', color='#333', lw=1.5, ls='--',
            label='All-section avg', zorder=4)
    n_err = len(sub[~sub['correct']])
    ax.set_xticks(x)
    ax.set_xticklabels(order, rotation=40, ha='right', fontsize=7.5)
    ax.set_title(f'{SEC_LABEL[sec]}\n({n_err} errors)',
                 fontsize=9, fontweight='bold', color=SEC_COLORS[sec])
    ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)

axes[0].set_ylabel('Share of run-level errors', fontsize=11, fontweight='bold')
axes[0].legend(fontsize=9, frameon=False)
plt.tight_layout()
plt.savefig(FIGS / 'tech6_node_error_share_by_section.png', bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech6_node_error_share_by_section.png")

# =============================================================================
# Fig 7 — FN vs FP direction stacked bar: baseline vs tool, per section
# =============================================================================
print("[Fig 7] FN/FP direction stacked bar...")

fn_c, fp_c = '#c44536', '#e0a458'
fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), sharey=True)

for ax, mode in zip(axes, ['baseline', 'tool']):
    sub_v = vdf[vdf['mode'] == mode].copy()
    sub_v['err_type'] = np.where(sub_v['correct'], 'correct',
                        np.where(sub_v['verdict'] == 'No', 'FN', 'FP'))
    rows = []
    for sec in SEC_ORDER:
        s = sub_v[sub_v['sec'] == sec]
        ne = (s['err_type'] != 'correct').sum()
        if ne == 0: continue
        rows.append({'sec': sec,
                     'FN': (s['err_type']=='FN').sum() / ne,
                     'FP': (s['err_type']=='FP').sum() / ne,
                     'n_err': ne})
    dd = pd.DataFrame(rows).set_index('sec').reindex(SEC_ORDER)
    xi = np.arange(len(SEC_ORDER))
    ax.bar(xi, dd['FN'], color=fn_c, label='FN  (missed Yes)', edgecolor='white')
    ax.bar(xi, dd['FP'], bottom=dd['FN'], color=fp_c,
           label='FP  (false Yes)', edgecolor='white')
    for i, sec in enumerate(SEC_ORDER):
        ax.text(i, 1.01, f"n={int(dd.loc[sec,'n_err'])}",
                ha='center', va='bottom', fontsize=9, color='#333')
    ax.set_xticks(xi)
    ax.set_xticklabels([SEC_LABEL[s] for s in SEC_ORDER],
                       rotation=30, ha='right', fontsize=9)
    for tick, sec in zip(ax.get_xticklabels(), SEC_ORDER):
        tick.set_color(SEC_COLORS[sec])
    ax.set_ylim(0, 1.12)
    ax.set_ylabel('Share of errors', fontsize=11, fontweight='bold')
    ax.set_title(f'{mode.title()} — error direction by CPC section',
                 fontsize=11, fontweight='bold')
    ax.legend(fontsize=10, frameon=False)
    ax.grid(axis='y', alpha=0.3); ax.spines[['top','right']].set_visible(False)

plt.tight_layout()
plt.savefig(FIGS / 'tech7_fn_fp_direction_by_section.png', bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech7_fn_fp_direction_by_section.png")

# =============================================================================
# Fig 8 — MCC scatter: baseline (x) vs tool (y), per section + model
#         Publication-ready version
# =============================================================================
print("[Fig 8] MCC scatter: baseline vs tool (publication)...")

# per-run CI for aggregate dots
def agg_mci(mode, sec, metric='MCC'):
    vals = cell[(cell['mode']==mode) & (cell['sec']==sec)][metric].values
    return mci(vals)

lim = (-0.15, 0.55)

# nudge directions for section labels to avoid overlap
LABEL_OFFSET = {
    'G': ( 0.014,  0.014),
    'H': ( 0.014,  0.014),
    'A': ( 0.014, -0.022),
    'B': (-0.010,  0.018),
    'C': ( 0.014,  0.014),
    'F': (-0.010,  0.018),
}

fig, ax = plt.subplots(figsize=(6, 6))

# ── shaded regions ────────────────────────────────────────────────────────────
ax.fill_between(lim, lim, [lim[1]]*2, color='#E8F5E9', zorder=0)
ax.fill_between(lim, [lim[0]]*2, lim,  color='#FFEBEE', zorder=0)

# ── reference diagonal ────────────────────────────────────────────────────────
ax.plot(lim, lim, color='#9E9E9E', ls='--', lw=1.2, zorder=1)
ax.text(0.38, 0.33, 'no change', rotation=45, color='#9E9E9E',
        fontsize=8, ha='center', va='bottom', transform=ax.transData)

# ── zero axes ─────────────────────────────────────────────────────────────────
ax.axhline(0, color='#BDBDBD', lw=0.8, zorder=1)
ax.axvline(0, color='#BDBDBD', lw=0.8, zorder=1)

# ── per-model small dots, connected to their section aggregate ────────────────
for sec in SEC_ORDER:
    b_agg, _ = agg_mci('baseline', sec)
    t_agg, _ = agg_mci('tool',     sec)
    for model in MODELS:
        b = cell[(cell['model']==model)&(cell['mode']=='baseline')&(cell['sec']==sec)]['MCC'].mean()
        t = cell[(cell['model']==model)&(cell['mode']=='tool')    &(cell['sec']==sec)]['MCC'].mean()
        ax.plot([b, b_agg], [t, t_agg], color=SEC_COLORS[sec],
                lw=0.6, alpha=0.35, zorder=2)
        ax.scatter(b, t, color=SEC_COLORS[sec], s=55, zorder=4,
                   marker=MODEL_MARKER[model], alpha=0.75,
                   edgecolors='white', linewidths=0.5)

# ── aggregate dots with CI ────────────────────────────────────────────────────
for sec in SEC_ORDER:
    b_m, b_e = agg_mci('baseline', sec)
    t_m, t_e = agg_mci('tool',     sec)
    ax.errorbar(b_m, t_m, xerr=b_e, yerr=t_e,
                fmt='none', color=SEC_COLORS[sec], capsize=3,
                lw=1.2, zorder=5)
    ax.scatter(b_m, t_m, color=SEC_COLORS[sec], s=220, zorder=6,
               edgecolors='white', linewidths=1.5)
    dx, dy = LABEL_OFFSET[sec]
    ax.text(b_m + dx, t_m + dy, sec,
            color=SEC_COLORS[sec], fontsize=9.5, fontweight='bold',
            ha='left', va='bottom', zorder=7)

# ── region labels ─────────────────────────────────────────────────────────────
ax.text(0.78, 0.06, 'Baseline\nbetter', transform=ax.transAxes,
        color='#C62828', fontsize=8.5, ha='center', va='bottom',
        alpha=0.7)
ax.text(0.12, 0.88, 'Tool\nbetter', transform=ax.transAxes,
        color='#2E7D32', fontsize=8.5, ha='center', va='top',
        alpha=0.7)

# ── legends ───────────────────────────────────────────────────────────────────
sec_handles = [mpatches.Patch(color=SEC_COLORS[s], label=SEC_LABEL[s])
               for s in SEC_ORDER]
model_handles = [plt.Line2D([0],[0], marker=MODEL_MARKER[m], color='#555',
                             markersize=7, ls='none', label=m) for m in MODELS]
model_handles += [plt.Line2D([0],[0], marker='o', color='#555',
                              markersize=11, ls='none', label='Section mean')]

leg1 = ax.legend(handles=sec_handles, fontsize=8.5, title='CPC Section',
                 title_fontsize=8.5, frameon=True, framealpha=0.92,
                 loc='upper left', edgecolor='#ccc')
ax.add_artist(leg1)
ax.legend(handles=model_handles, fontsize=8.5, title='Model',
          title_fontsize=8.5, frameon=True, framealpha=0.92,
          loc='lower right', edgecolor='#ccc')

ax.set_xlabel('Baseline MCC', fontsize=11)
ax.set_ylabel('Tool (ADM) MCC', fontsize=11)
ax.set_xlim(*lim); ax.set_ylim(*lim)
ax.set_aspect('equal')
ax.tick_params(labelsize=9)
ax.grid(alpha=0.18, lw=0.6)
ax.spines[['top','right']].set_visible(False)

plt.tight_layout()
plt.savefig(FIGS / 'tech8_scatter_mcc_baseline_vs_tool.png',
            bbox_inches='tight', dpi=150)
plt.close()
print("  saved tech8_scatter_mcc_baseline_vs_tool.png")

# =============================================================================
# Print summary table
# =============================================================================
print("\n=== Summary: Accuracy & MCC by mode × CPC section ===")
print("\nAccuracy:")
print(cell.groupby(['mode','sec'])['acc'].mean().unstack().reindex(columns=SEC_ORDER).round(3))
print("\nMCC:")
print(cell.groupby(['mode','sec'])['MCC'].mean().unstack().reindex(columns=SEC_ORDER).round(3))
print("\nΔMCC (tool − baseline):")
m = cell.groupby(['mode','sec'])['MCC'].mean().unstack().reindex(columns=SEC_ORDER)
print((m.loc['tool'] - m.loc['baseline']).round(3))
print("\nAll figures written to", FIGS)
