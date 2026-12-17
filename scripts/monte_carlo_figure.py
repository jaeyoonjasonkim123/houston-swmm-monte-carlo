"""Plots the recorded solver outputs, requiring no SWMM runtime."""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
with (ROOT/'output'/'pilot.csv').open() as f:
    rows=list(csv.DictReader(f))
fig,axes=plt.subplots(1,2,figsize=(10,3.9))
col=['#a94524','#176c94']
for ax,key,header in zip(axes,['ST4_max','outflow_max'],['(a) Peak ST4 street flow','(b) Peak modeled system outflow']):
    for group,c in zip(['shared','independent'],col):
        v=np.sort([float(r[key]) for r in rows if r['case'].startswith(group)])
        ax.step(v,np.arange(1,len(v)+1)/len(v),where='post',label=f'{group.capitalize()} (n={len(v)})',color=c,lw=2)
        q=np.quantile(v,.95)
        ax.plot(q,.95,'o',color=c,ms=6)
        ax.axvline(q,ls=':',color=c,lw=1)
    ax.axhline(.95,color='#a2aab0',ls='--',lw=.8)
    ax.set_title(header,loc='left',size=12,weight='bold')
    ax.set_xlabel('Peak flow (ft³/s)')
    ax.set_ylim(0,1.035)
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.23)
axes[0].set_ylabel('Empirical cumulative probability')
handles,labels=axes[0].get_legend_handles_labels()
fig.legend(handles,labels,loc='lower center',bbox_to_anchor=(.5,.025),ncols=2,frameon=False)
fig.tight_layout(rect=(0,.11,1,1),w_pad=2.2)
fig.savefig(ROOT/'figures'/'Monte_Carlo_Peaks.png',dpi=220,bbox_inches='tight',facecolor='white')
fig.savefig(ROOT/'figures'/'Monte_Carlo_Peaks.pdf',bbox_inches='tight',facecolor='white')
