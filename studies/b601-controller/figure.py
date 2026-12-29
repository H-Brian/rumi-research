"""Paired changes plotted from earlier_pairs.csv. Uses matplotlib and NumPy."""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
rows=[r for r in csv.DictReader(open('earlier_pairs.csv')) if r['alternative']=='earlier']
fig,ax=plt.subplots(figsize=(10.4,5.75),dpi=150)
fig.subplots_adjust(left=.215,right=.89,bottom=.20,top=.77)
fig.text(.05,.92,"When does changing compensation help?",fontsize=20,weight='bold',color='#122b39')
fig.text(.05,.85,'Reduction in sideways drift versus full compensation  ·  Four simulated paths per row',fontsize=12,color='#365365')
ax.axvline(0,color='#405c70',linewidth=1)
for i,(g,d) in enumerate((g,d) for g in (50,100,150) for d in ('up','down')):
 v=sorted(float(r['reduction_pct']) for r in rows if int(r['g'])==g and r['direction']==d)
 z=5-i
 ax.plot([min(v),max(v)],[z,z],lw=3,color='#a8c6c8',solid_capstyle='round')
 ax.scatter(v,[z]*4, s=42,c=['#b8502f' if x<0 else '#007770' for x in v],edgecolor='white',lw=.7,zorder=4)
 ax.text(85,z,f'{np.median(v):+.1f}%',va='center',ha='right',weight='bold',fontsize=11,color='#122b39')
ax.text(85,5.73,'Median',ha='right',color='#44596a',fontsize=10)
ax.set_yticks(range(5,-1,-1),[f"{g} g   ·   {d}" for g in (50,100,150) for d in ('Lift','Lower')])
ax.set_xticks([-10,0,20,40,60,80],['−10%','0','20%','40%','60%','80%'])
ax.tick_params(length=0,pad=9,labelsize=11,colors='#324957')
ax.set_axisbelow(True)
ax.grid(axis='x',color='#dde6ea',linewidth=.7)
ax.set_ylim(-.55,5.5)
ax.set_xlim(-12,80)
for s in ax.spines.values():s.set_visible(False)
fig.text(.05,.058,'The 70–90% transition improved 22 of 24 paths. Both increases in drift occurred while lowering 50 g.',color='#153949',fontsize=11)
plt.savefig("timing.png",facecolor='white')
