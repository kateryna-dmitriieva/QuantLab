"""Generate figures from saved synthetic results."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from discovery_study import HERE

with (HERE/'results/family_results.csv').open() as f:
    rows=list(csv.DictReader(f))
labels={'unadjusted':'Unadjusted','bonferroni':'Bonferroni','holm':'Holm','maxT':'Calibrated maxT','selected_holdout':'Selected holdout'}
colors=['#bc533c','#4f7098','#438c7a','#9465a6','#c18b32']
methods=list(labels)
fig,ax=plt.subplots(1,2,figsize=(12,5.3),layout='constrained')
fig.suptitle('Pattern discovery: synthetic family-level error and detection',fontsize=15,fontweight='bold')
for i,m in enumerate(methods):
    rr=[x for x in rows if x['method']==m and x['shift']=='0.0']
    for j,c in enumerate(['0.0','0.6']):
        selected=[x for x in rr if x['c']==c]
        y=np.array([float(x['false_any_rate'])*100 for x in selected])
        center=i+(-.15 if j==0 else .15)
        ax[0].scatter(np.full(len(y),center),y,color=colors[i],marker='o' if j==0 else 'D',s=40,alpha=.72,edgecolor='white',linewidth=.5)
ax[0].axhline(5,color='#343a40',linestyle='--',linewidth=1,label='5% nominal family level')
ax[0].set_xticks(range(5),[labels[m] for m in methods],rotation=25,ha='right')
ax[0].set_ylim(0,100);ax[0].set_ylabel('Any false rejection (%)')
ax[0].set_title('A. Complete null (64 candidates)')
ax[0].scatter([],[],marker='o',color='#777',label='Candidate correlation 0')
ax[0].scatter([],[],marker='D',color='#777',label='Candidate correlation 0.6')
ax[0].legend(loc='upper right',fontsize=8)
for i,m in enumerate(methods):
    rr=[x for x in rows if x['method']==m and x['shift']=='0.2' and x['c']=='0.6']
    rr=sorted(rr,key=lambda x:(int(x['n']),float(x['rho'])))
    ax[1].bar(np.arange(4)+(i-2)*.15,[float(x['true_rate'])*100 for x in rr],width=.14,color=colors[i],label=labels[m])
ax[1].set_xticks(range(4),['240 / 0','240 / 0.8','960 / 0','960 / 0.8'])
ax[1].set_xlabel('Sample size / serial correlation')
ax[1].set_ylabel('True candidate detected (%)');ax[1].set_ylim(0,105)
ax[1].set_title('B. One 0.2 SD shift; candidate correlation 0.6')
ax[1].legend(loc='upper center',bbox_to_anchor=(0.5,-0.17),ncol=3,fontsize=8)
for a in ax:
    a.grid(axis='y',alpha=.2);a.spines[['top','right']].set_visible(False)
fig.savefig(HERE/'figures/discovery_error_and_detection.png',dpi=180)
plt.close(fig)

m=398
b=np.arange(2000,12001)
fig,ax=plt.subplots(figsize=(8,4.6),layout='constrained')
ax.plot(b,100*m/(b+1),color='#4f7098',linewidth=2,label='Minimum Holm-adjusted p')
ax.axhline(5,color='#438c7a',linestyle='--',label='5% gate')
ax.scatter([4999,7959],[7.96,5],c=['#bc533c','#438c7a'],zorder=3)
ax.annotate('4,999 draws: 7.96%',(4999,7.96),xytext=(4100,14),arrowprops={'arrowstyle':'->','color':'#555'})
ax.annotate('7,959 draws: 5.00%',(7959,5),xytext=(8600,9),arrowprops={'arrowstyle':'->','color':'#555'})
ax.set(xlabel='Monte Carlo draws (B)',ylabel='Minimum adjusted p (%)',title='Finite p-value resolution: a 398-hypothesis family',ylim=(0,22))
ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False);ax.legend(loc='upper right')
fig.savefig(HERE/'figures/pvalue_resolution.png',dpi=180)
plt.close(fig)
