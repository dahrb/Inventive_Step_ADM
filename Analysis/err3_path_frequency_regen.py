"""
Regenerates err3_path_frequency.png with larger fonts, no title.
"""
import sys
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from matplotlib.colors import Normalize

BASE  = Path('/users/sgdbareh/scratch/ADM_JURIX')
CACHE = BASE / 'Analysis' / '_cache' / 'adm_traces.pkl'
FIGS  = BASE / 'Figs'

CRIT_YES = ['DistinguishingFeatures', 'TechnicalContribution', 'Contribution',
            'Novelty', 'CandidateOTP', 'ValidOTP', 'ObjectiveTechnicalProblem',
            'OTPNotObvious', 'NonObviousOTP']
NO_SHORT = ['SecondaryIndicator', 'SufficiencyOfDisclosure']
NODE_LAYER = {
    'complete_yes': 'Main', 'SecondaryIndicator': 'Main', 'SufficiencyOfDisclosure': 'Main',
    'Novelty': 'Main', 'DistinguishingFeatures': 'Main',
    'NonObviousOTP': 'Sub-ADM 2', 'OTPNotObvious': 'Sub-ADM 2', 'ValidOTP': 'Sub-ADM 2',
    'ObjectiveTechnicalProblem': 'Sub-ADM 2', 'CandidateOTP': 'Sub-ADM 1', 'Contribution': 'Sub-ADM 1',
    'TechnicalContribution': 'Sub-ADM 1', 'unknown': 'Main',
}
CFG = 3

def _gt(fn):
    d = pd.read_pickle(BASE / 'Data' / fn)
    return d.set_index('Reference')['Outcome'].map({'Reversed': 'Yes', 'Affirmed': 'No'}).to_dict()

gt_test, gt_train = _gt('test_data_Inv_Step.pkl'), _gt('train_data_Inv_Step.pkl')

df = pd.read_pickle(CACHE)
df['gt'] = df.apply(lambda r: (gt_test if r['mode'] == 'tool' else gt_train).get(r['case']), axis=1)
df = df[df['gt'].notna()].copy()
df['correct']  = df['verdict'] == df['gt']
df['acc_set']  = df['accepted'].apply(set)

tool3 = df[(df['mode'] == 'tool') & (df['exp_cfg'] == CFG)]

SHORT = {'DistinguishingFeatures': 'DistFeat', 'TechnicalContribution': 'TechContrib',
         'Contribution': 'Contrib', 'Novelty': 'Novelty', 'CandidateOTP': 'CandOTP',
         'ValidOTP': 'ValidOTP', 'ObjectiveTechnicalProblem': 'OTP',
         'OTPNotObvious': 'OTPNotObv', 'NonObviousOTP': 'NonObvOTP'}

def path_sig(acc):
    s = set(acc)
    for sc in NO_SHORT:
        if sc in s:
            return f'{sc} → No'
    parts = []
    for f in CRIT_YES:
        if f in s:
            parts.append(SHORT[f])
        else:
            parts.append('¬' + SHORT[f])
            return ' → '.join(parts) + ' → No'
    return ' → '.join(parts) + ' → Yes'

p = tool3.copy()
p['sig'] = p['accepted'].apply(path_sig)
agg = (p.groupby('sig')
         .agg(runs=('correct', 'size'), correct=('correct', 'mean'))
         .sort_values('runs', ascending=False))
topN = agg.head(14)[::-1]

fig, ax = plt.subplots(figsize=(16, 9))
colors = cm.get_cmap('RdYlGn')(topN['correct'].values)
ax.barh(range(len(topN)), topN['runs'].values, color=colors, edgecolor='#333', linewidth=0.5)
for i, (runs, cor) in enumerate(zip(topN['runs'], topN['correct'])):
    ax.text(runs + max(topN['runs']) * 0.01, i, f'{cor:.0%} correct',
            va='center', fontsize=12, color='#333')
ax.set_yticks(range(len(topN)))
ax.set_yticklabels(topN.index, fontsize=12)
ax.set_xlabel('runs on this path', fontsize=14)
ax.tick_params(axis='x', labelsize=12)
sm = cm.ScalarMappable(cmap='RdYlGn', norm=Normalize(0, 1))
sm.set_array([])
fig.colorbar(sm, ax=ax, label='fraction correct', pad=0.01).ax.tick_params(labelsize=11)
ax.spines[['top', 'right']].set_visible(False)
plt.tight_layout()
out = FIGS / 'err3_path_frequency.png'
plt.savefig(out, bbox_inches='tight', dpi=150)
plt.close()
print("saved", out)
print(agg.head(14).round(3))
