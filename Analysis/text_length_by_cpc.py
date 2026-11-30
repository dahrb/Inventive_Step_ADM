"""
Mean & median text length (word count) per CPC section, across the test set.
Supports the "text-heavy domains" claim in RQ4.
Output -> Figs/Tech_Breakdown/tech_text_length_by_cpc.png
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path('/users/sgdbareh/scratch/ADM_JURIX')
FIGS = BASE / 'Figs' / 'Tech_Breakdown'

SEC_LABEL = {'G': 'G · Physics/Computing', 'H': 'H · Electricity',
             'A': 'A · Human Necessities', 'B': 'B · Operations/Transport',
             'C': 'C · Chemistry',         'F': 'F · Mechanical Eng.'}
SEC_ORDER  = ['G', 'H', 'A', 'B', 'C', 'F']   # by test-set frequency
SEC_COLORS = {'G': '#1565C0', 'H': '#00838F', 'A': '#2E7D32',
              'B': '#6A1B9A', 'C': '#E65100', 'F': '#AD1457'}
TEXT_FIELDS = ['Summary Facts', 'Decision Reasons', 'Order']

def cpc(c):
    s = str(c).strip() if not pd.isna(c) else ''
    return s[0].upper() if s else 'Other'

d = pd.read_pickle(BASE / 'Data' / 'test_data_Inv_Step.pkl')
d['sec'] = d['Classification'].apply(cpc)
d['wc']  = d[TEXT_FIELDS].fillna('').agg(' '.join, axis=1).str.split().apply(len)
d = d[d['sec'].isin(SEC_ORDER)]

stats = d.groupby('sec')['wc'].agg(['mean', 'median', 'count']).reindex(SEC_ORDER)
print(stats.round(0))

x = np.arange(len(SEC_ORDER)); w = 0.38
fig, ax = plt.subplots(figsize=(10, 5.2))
means   = [stats.loc[s, 'mean']   for s in SEC_ORDER]
medians = [stats.loc[s, 'median'] for s in SEC_ORDER]
bcols   = [SEC_COLORS[s] for s in SEC_ORDER]

b1 = ax.bar(x - w/2, means,   w, color=bcols, alpha=0.95, edgecolor='white',
            linewidth=0.6, zorder=3, label='Mean')
b2 = ax.bar(x + w/2, medians, w, color=bcols, alpha=0.55, edgecolor='white',
            linewidth=0.6, hatch='//', zorder=3, label='Median')
for xi, (m, md) in enumerate(zip(means, medians)):
    ax.text(xi - w/2, m + 40, f'{m:,.0f}', ha='center', va='bottom', fontsize=8.5, color='#222')
    ax.text(xi + w/2, md + 40, f'{md:,.0f}', ha='center', va='bottom', fontsize=8.5, color='#222')

ax.set_xticks(x)
ax.set_xticklabels([f"{SEC_LABEL[s]}\n(n={int(stats.loc[s,'count'])})" for s in SEC_ORDER],
                   fontsize=9, rotation=20, ha='right')
for tick, s in zip(ax.get_xticklabels(), SEC_ORDER):
    tick.set_color(SEC_COLORS[s])
ax.set_ylabel('Case text length (words)', fontsize=12, fontweight='bold')
ax.grid(axis='y', alpha=0.3); ax.spines[['top', 'right']].set_visible(False)

# solid vs hatched legend (colour-neutral)
from matplotlib.patches import Patch
leg = [Patch(facecolor='#777', alpha=0.95, label='Mean'),
       Patch(facecolor='#777', alpha=0.55, hatch='//', label='Median')]
ax.legend(handles=leg, fontsize=10, frameon=False, loc='upper right')

plt.tight_layout()
out = FIGS / 'tech_text_length_by_cpc.png'
plt.savefig(out, bbox_inches='tight', dpi=150)
plt.close()
print("saved", out)
