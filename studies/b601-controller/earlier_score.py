"""Compare each schedule with the full-compensation control on fresh starts."""
import numpy as np
from pathlib import Path
from collections import defaultdict
from score import write
from transfer_score import one,pairs,med

def collect():
    groups=defaultdict(dict)
    rows=[]
    for p in sorted(Path('earlier').glob('*.npz')):
        row,entry,s,c=one(p)
        groups[(row['direction'],row['g'],row['dy'])][row['mode']]=(row,entry,s,c)
        rows.append(row)
        if row['status']!='ok':continue
        with np.load(p,allow_pickle=False) as z: a,b=z['vertices']
        frac=(s[:,4]-a[2])/(b[2]-a[2])
        j=np.flatnonzero(frac>=.7)[0]
        row['last30_mm']=1000*np.max(np.linalg.norm(s[j:,2:4]-a[:2],axis=1))
        row['last30_step_mm']=1000*np.max(np.linalg.norm(np.diff(s[j-1:,2:5],axis=0),axis=1))
        if row['mode']!='full':
            start,stop=(.70,.90) if row['mode']=='earlier' else (.90,1.)
            u=np.clip((c[:,0]-start)/(stop-start),0,1)
            assert np.allclose(c[:,1],.5+.5*(3*u**2-2*u**3),atol=1e-12,rtol=0)
            assert min(c[-750:,1])>=1-1e-8
    assert len(groups)==24 and len(rows)==72
    for g in groups.values():
        assert set(g)=={'full','ramp','earlier'}
        assert all(np.array_equal(g['full'][1],x[1]) for x in g.values())
        if all(g[m][0]['status']=='ok' for m in ['ramp','earlier']):
            first=np.flatnonzero(g['earlier'][3][:,1]>.5)[0]
            assert np.array_equal(g['earlier'][2][:first],g['ramp'][2][:first])
    write('earlier.csv',rows)
    return groups,rows

if __name__=='__main__':
    groups,rows=collect()
    total=[]
    for m in ('full','ramp','earlier'):
        done=[r for r in rows if r['status']=='ok' and r['mode']==m]
        print(m,'finished / stable / tight',len(done),sum(r['stable'] for r in done),sum(r['tight'] for r in done))
        for d in ('up','down'):
            sub=[r for r in done if r['direction']==d]
            print(d,'median drift / late / peak hold / time',*[round(med(sub,k),5) for k in ('mid_mm','late_mm','hold_mm','arrival_s')])
        if m=='full': continue
        pp=pairs(groups,m)
        for p in pp:
            if 'reduction_pct' not in p:continue
            g=groups[(p['direction'],p['g'],p['dy'])]
            for key in ('last30_mm','last30_step_mm'):
                p[key+'_delta']=g[m][0][key]-g['full'][0][key]
        total+=pp
        gate=True
        for d in ('up','down'):
            x=[p for p in pp if p['direction']==d and 'reduction_pct' in p]
            gain=med(x,'reduction_pct')
            gate=gate and gain>=20
            print(d,'wins',sum(p['reduction_pct']>0 for p in x),'of',len(x),'median reduction %',round(gain,3),
                  'by mass',[(g,round(med([p for p in x if p['g']==g],'reduction_pct'),3)) for g in (50,100,150)])
        for k in ('hold_change_mm','late_change_mm','last30_mm_delta','step_change_mm','last30_step_mm_delta','time_cost_pct'):
            vals=[p[k] for p in pp if k in p]
            print(k,'median, max, count >0.10',round(np.median(vals),5),round(max(vals),5),sum(val>.1 for val in vals))
        gate=gate and all('reduction_pct' in p and not p['lost_run'] and not p['lost_hold'] and max(p['hold_change_mm'],p['late_change_mm'])<=.1 for p in pp) and med(pp,'time_cost_pct')<=5
        print("Passed original rule",gate)
    write('earlier_pairs.csv',total)
