"""Paired results and stricter hold check; optional chart via matplotlib."""
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

r=list(csv.DictReader(open('weights_pairs.csv')))
raw=list(csv.DictReader(open('weights.csv')))
assert len(r)==72
errs=[-20,0,20]
fig,ax=plt.subplots(figsize=(10,5.5),dpi=160)
fig.subplots_adjust(left=.22,right=.86,bottom=.24,top=.74)
fig.text(.05,.915,'How much does a wrong weight matter?',fontsize=20,weight='bold',color='#122b39')
fig.text(.05,.842,'Change in sideways drift versus full compensation  ·  Each dot pairs the same load and path',fontsize=11,color='#365365')
ax.axvline(0,color='#6b7a82',lw=.9)
ax.axvline(20,color='#aa7022',lw=1.3,ls='--')
groups=[(e,d) for e in errs for d in ('up','down')]
data=[[float(x['reduction_pct']) for x in r if int(x['error_pct'])==e and x['direction']==d] for e,d in groups]
lo=min(-10,10*np.floor(min(map(min,data))/10))
hi=max(80,10*np.ceil(max(map(max,data))/10))
for i,v in enumerate(data):
 z=5-i
 ax.plot([min(v),max(v)],[z,z],lw=2,color='#c3d4da')
 ax.scatter(v,[z]*len(v),s=30,c=['#b8502f' if x<0 else '#007770' for x in v],edgecolor='white',lw=.6,zorder=3)
 ax.scatter([np.median(v)],[z],s=62,marker='D',color='#1a384c',edgecolor='white',lw=.8,zorder=5)
 ax.text(1.115,z,f'{np.median(v):+.1f}%',transform=ax.get_yaxis_transform(),va='center',ha='right',weight='bold',fontsize=11,color='#122b39')
ax.text(1.115,5.75,'Median',transform=ax.get_yaxis_transform(),ha='right',color='#44596a',fontsize=10)
ax.set_yticks(range(5,-1,-1),[f"{e}   ·   {d}" for e in ('20% low','Correct','20% high') for d in ('Lift','Lower')])
ticks=np.arange(np.ceil(lo/20)*20,hi+.1,20)
ax.set_xticks(ticks,[f'{int(t)}%' for t in ticks])
ax.tick_params(length=0,pad=9,labelsize=10,colors='#324957')
ax.set_axisbelow(True)
ax.grid(axis='x',color='#e1e8ed',lw=.7)
ax.set_ylim(-.55,5.5)
ax.set_xlim(lo-3,hi+3)
for s in ax.spines.values():s.set_visible(False)
fig.text(.05,.097,'Right of zero means less drift with the 70–90% transition. The dashed line marks the 20% target.',color='#153949',fontsize=10.5)
fig.text(.05,.043,'Each row covers four paths at each of three simulated loads. The controller receives the stated estimate.',color='#44596a',fontsize=10)
plt.savefig("weight-result.png",facecolor='white')
