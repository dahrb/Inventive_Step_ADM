"""
Regenerates err5 sub-ADM 2 error figures as two separate PNGs (no titles):
  err5a_subadm2_qwen_cfg3_nodes.png   — which node fails and in which direction
  err5b_subadm2_qwen_cfg3_mechanism.png — why Sub-ADM 2 rejects (FN mechanism)
"""
import json, sys
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
from matplotlib.patches import Patch

matplotlib.rcParams['figure.dpi'] = 120

BASE  = Path('/users/sgdbareh/scratch/ADM_JURIX')
CACHE = BASE / 'Analysis' / '_cache' / 'adm_traces.pkl'
FIGS  = BASE / 'Figs'

NODE_LAYER = {
    'complete_yes': 'Main', 'SecondaryIndicator': 'Main', 'SufficiencyOfDisclosure': 'Main',
    'Novelty': 'Main', 'DistinguishingFeatures': 'Main',
    'NonObviousOTP': 'Sub-ADM 2', 'OTPNotObvious': 'Sub-ADM 2', 'ValidOTP': 'Sub-ADM 2',
    'ObjectiveTechnicalProblem': 'Sub-ADM 2', 'CandidateOTP': 'Sub-ADM 1', 'Contribution': 'Sub-ADM 1',
    'TechnicalContribution': 'Sub-ADM 1', 'unknown': 'Main',
}

def _gt(fn):
    d = pd.read_pickle(BASE / 'Data' / fn)
    return d.set_index('Reference')['Outcome'].map({'Reversed': 'Yes', 'Affirmed': 'No'}).to_dict()

gt_test, gt_train = _gt('test_data_Inv_Step.pkl'), _gt('train_data_Inv_Step.pkl')

df = pd.read_pickle(CACHE)
df['gt'] = df.apply(lambda r: (gt_test if r['mode'] == 'tool' else gt_train).get(r['case']), axis=1)
df = df[df['gt'].notna()].copy()
df['correct']  = df['verdict'] == df['gt']
df['err_type'] = np.where(df['correct'], '', np.where(df['verdict'] == 'No', 'FN', 'FP'))
df['layer']    = df['term_node'].map(NODE_LAYER).fillna('Main')
df['acc_set']  = df['accepted'].apply(set)

sys.path.insert(0, str(BASE / 'ADM'))
from inventive_step_ADM import sub_adm_2 as make_sub_adm_2

SUB2_NODES = {'OTPNotObvious', 'ValidOTP', 'ObjectiveTechnicalProblem'}

q   = df[(df['mode'] == 'tool') & (df['model'] == 'Qwen') & (df['exp_cfg'] == 3)].copy()
err = q[~q['correct']]
s2  = err[err['term_node'].isin(SUB2_NODES)]
print(f"Qwen·cfg3:  runs={len(q)}  acc={q['correct'].mean():.3f}  errors={len(err)}")
print(f"Sub-ADM 2-localised errors: {len(s2)} ({len(s2)/len(err):.0%} of errors)")

et = (err.groupby(['term_node', 'err_type']).size().unstack(fill_value=0)
         .reindex(columns=['FN', 'FP'], fill_value=0))
et['tot'] = et.sum(axis=1)
et = et[et['tot'] >= 10].sort_values('tot', ascending=False)

probe = make_sub_adm_2('_probe')

def first_trigger(case_set):
    if 'Hindsight' in case_set:
        return 'Hindsight'
    if 'WouldModify' in case_set or 'WouldAdapt' in case_set:
        return 'WouldHaveArrived'
    return 'no valid formulation'

def sub2_instances(row):
    return [s for s in row['subs'] if s['parent_fact'] == 'OTPNotObvious_sub_adm_instances']

trigger_counts = Counter()
for _, row in s2.iterrows():
    for inst in sub2_instances(row):
        trigger_counts[first_trigger(set(inst['case']))] += 1

n_s2_inst = sum(trigger_counts.values())

FN_C, FP_C = '#c44536', '#e0a458'
LAYER_C = {'Main': '#78909C', 'Sub-ADM 1': '#1565C0', 'Sub-ADM 2': '#B71C1C'}

# ── Figure A: which node fails, by direction ──────────────────────────────────
fig, ax = plt.subplots(figsize=(9, 6))
x = np.arange(len(et))
ax.bar(x, et['FN'], color=FN_C, edgecolor='white', label='FN — walk too strict (missed Yes)')
ax.bar(x, et['FP'], bottom=et['FN'], color=FP_C, edgecolor='white',
       label='FP — walk too lenient (false Yes)')
for xi, (n, r) in enumerate(et.iterrows()):
    ax.text(xi, r['tot'] + max(et['tot']) * 0.012, f"{int(r['tot'])}",
            ha='center', va='bottom', fontsize=15, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels([f'{n}\n{NODE_LAYER.get(n, "Main")}' for n in et.index],
                   rotation=25, ha='right', fontsize=14)
for tick, n in zip(ax.get_xticklabels(), et.index):
    tick.set_color(LAYER_C.get(NODE_LAYER.get(n, 'Main'), '#333'))
ax.set_ylabel('# error runs', fontsize=15)
ax.legend(fontsize=13, loc='upper right', frameon=False)
ax.tick_params(axis='y', labelsize=13)
ax.spines[['top', 'right']].set_visible(False)
plt.tight_layout()
out_a = FIGS / 'err5a_subadm2_qwen_cfg3_nodes.png'
plt.savefig(out_a, bbox_inches='tight', dpi=150)
plt.close()
print("saved", out_a)

# ── Figure B: rejection mechanism in Sub-ADM 2 ────────────────────────────────
fig, ax = plt.subplots(figsize=(7, 5.5))
TRIG_LBLS  = ['WouldHaveArrived', 'no valid formulation', 'Hindsight']
TRIG_DESCR = ['WouldHaveArrived\n(judged obvious:\nmodify / adapt)',
              'No valid\nformulation', 'Hindsight\n(kills formulation)']
TRIG_COLS  = [FN_C, '#78909C', '#FF8F00']
tvals = [trigger_counts.get(t, 0) for t in TRIG_LBLS]
xb = np.arange(len(TRIG_LBLS))
bars = ax.bar(xb, tvals, color=TRIG_COLS, edgecolor='white')
ax.bar_label(bars, fmt='%d', fontsize=15, fontweight='bold', padding=2)
ax.set_xticks(xb)
ax.set_xticklabels(TRIG_DESCR, fontsize=14)
ax.set_ylabel('# sub-problem instances', fontsize=15)
ax.tick_params(axis='y', labelsize=13)
ax.spines[['top', 'right']].set_visible(False)
plt.tight_layout()
out_b = FIGS / 'err5b_subadm2_qwen_cfg3_mechanism.png'
plt.savefig(out_b, bbox_inches='tight', dpi=150)
plt.close()
print("saved", out_b)
