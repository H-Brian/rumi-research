"""Validate and summarize the paired travel-to-hold follow-up."""
from collections import defaultdict
from pathlib import Path
import numpy as np
from score import write
from load_score import travel

def one(p):
    with np.load(p,allow_pickle=False) as f:
        r={k:f[k].item() for k in ('direction','dy','g','mode','status')}
        s,v,c,entry=(f[k] for k in ('samples','vertices','command','entry'))
    r['stable']=False
    r['tight']=False
    if r['status']!='ok':return r,entry,s,c
    assert len(s)==len(c) and np.isfinite(s).all() and np.isfinite(c).all()
    assert np.allclose(s[:,0],np.arange(1,len(s)+1)*.004)
    m=s[s[:,1]==1]; h=s[s[:,1]==2]
    assert len(h)==750 and len(m)>=51 and np.all(h==s[-750:])
    a,b=v
    assert (a[2]>b[2])==(r['direction']=='down')
    pos=s[:,2:5]
    assert max(np.linalg.norm(m[-51:,2:5]-b,axis=1))*1000<=2 and max(m[-51:,5])<=1
    drift,peak,n=travel(m[:,2:5],a,b)
    side=np.linalg.norm(pos[:,:2]-a[:2],axis=1)*1000
    frac=(pos[:,2]-a[2])/(b[2]-a[2])
    mid=(frac>=.1)&(frac<=.9)&(s[:,1]==1)
    assert abs(np.percentile(side[mid],95)-drift)<1e-9
    # Include all samples from the first physical crossing through the end of the hold.
    first=np.flatnonzero(frac>=.9)[0]
    jump=1000*np.linalg.norm(np.diff(pos[first-1:],axis=0),axis=1)
    err=np.linalg.norm(h[:,2:5]-b,axis=1)*1000
    angle=max(h[:,5])
    r.update(mid_mm=drift,mid_peak_mm=peak,mid_n=n,late_mm=max(side[first:]),step_mm=max(jump),
             hold_mm=max(err),hold_deg=angle,stable=bool(max(err)<=2 and angle<=1),
             tight=bool(max(err)<=1 and angle<=1),arrival_s=m[-1,0],accepted=int(m[-1,8]),
             hold_gain_min=min(c[-750:,1]),hold_gain_max=max(c[-750:,1]),
             x_bias_mm=np.median((pos[mid,0]-b[0])*1000))
    if r["mode"] in ("ramp","earlier"):
        assert np.min(c[:,1])==.5 and np.max(c[:,1])<=1
    else:
        assert np.all(c[:,1]==dict(full=1.,half=.5,zero=0.)[r['mode']])
    return r,entry,s,c

def med(rows,k):
    return float(np.median([r[k] for r in rows if k in r]))

def pairs(groups,mode):
    paired=[]
    for (direction,g,y),data in groups.items():
        x=data[mode][0]; ref=data['full'][0]
        p=dict(direction=direction,g=g,dy=y,alternative=mode,
               lost_run=ref['status']=='ok' and x['status']!='ok',lost_hold=ref['stable'] and not x['stable'])
        if ref['status']==x['status']=='ok':
            p.update(reduction_pct=(1-x['mid_mm']/ref['mid_mm'])*100,
                     hold_change_mm=x['hold_mm']-ref['hold_mm'],late_change_mm=x['late_mm']-ref['late_mm'],
                     step_change_mm=x['step_mm']-ref['step_mm'],time_cost_pct=(x['arrival_s']/ref['arrival_s']-1)*100)
        paired.append(p)
    return paired

if __name__=='__main__':
    grouped=defaultdict(dict)
    trials=[]
    for path in sorted(Path("transfer").glob("*.npz")):
        info=one(path)
        r=info[0]
        trials.append(r)
        grouped[(r['direction'],r['g'],r['dy'])][r['mode']]=info
    assert len(trials)==96 and len(grouped)==24
    for g in grouped.values():
        assert set(g)=={'full','half','zero','ramp'}
        assert all(np.array_equal(g['full'][1],u[1]) for u in g.values())
        if g['ramp'][0]['status']=='ok' and g['half'][0]['status']=='ok':
            first=np.flatnonzero(g['ramp'][3][:,1]>.5)[0]
            assert np.array_equal(g['ramp'][2][:first],g['half'][2][:first])
    write('transfer.csv',trials)
    print('Rows',len(trials),'matched sets',len(grouped))
    paired=[]
    for m in ('zero','half','ramp'):
        paired+=pairs(grouped,m)
    write('transfer_pairs.csv',paired)
    for d in ('up','down'):
        for m in ('zero','half','full','ramp'):
            rows=[r for r in trials if r['mode']==m and r['direction']==d]
            print(d,m,'finished / 2mm / 1mm',sum(r['status']=='ok' for r in rows),sum(r["stable"] for r in rows),sum(r['tight'] for r in rows),
                  'medians drift / late / step / hold / time',*[round(med(rows,k),5) for k in ('mid_mm','late_mm','step_mm','hold_mm','arrival_s')])
        for m in ('half','ramp'):
            done=[p for p in paired if p['alternative']==m and p['direction']==d and 'reduction_pct' in p]
            print(m,d,"wins vs full",sum(r['reduction_pct']>0 for r in done),"of",len(done),"median improvement %",round(med(done,"reduction_pct"),3),
                  "by grams",[(g,round(med([p for p in done if p['g']==g],'reduction_pct'),3)) for g in [50,100,150]])
    ramp=[p for p in paired if p['alternative']=='ramp']
    for k in ('hold_change_mm','late_change_mm','step_change_mm','time_cost_pct'):
        print(k,'median / worst',med(ramp,k),max(p[k] for p in ramp if k in p))
    print('Minimum ramp gain during hold',min(r['hold_gain_min'] for r in trials if r['mode']=='ramp' and r['status']=='ok'))
    advance=(all('reduction_pct' in p and not p['lost_run'] and not p['lost_hold'] and
                 max(p['hold_change_mm'],p['late_change_mm'])<=.1 for p in ramp)
             and all(med([p for p in ramp if p['direction']==d],'reduction_pct')>=20 for d in ('up','down'))
             and med(ramp,'time_cost_pct')<=5)
    print('Promote transition:',advance)
