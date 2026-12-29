"""Paired comparisons for the 100 g trials. Scoring needs only NumPy."""
from pathlib import Path
from collections import defaultdict
import numpy as np
from score import write
import sys

def travel(points,start,end):
    d=end-start
    f=(points-start)@d/(d@d)
    dist=np.linalg.norm(points-(start+f[:,None]*d),axis=1)*1000
    mask=(f>=.1)&(f<=.9)
    assert np.all(np.histogram(f[mask],bins=np.linspace(.1,.9,9))[0]>0)
    return np.percentile(dist[mask],95),max(dist[mask]),mask.sum()

def score_load(path,kind):
    with np.load(path,allow_pickle=False) as data:
        r={k:data[k].item() for k in ('plane','dy','estimate','status')}
        s,v=data['samples'],data['vertices']
    if kind=='load' and r['estimate']==0:
        with np.load("test/{}_{}_100_2_dls_0.15.npz".format(r['plane'],r['dy'])) as old:
            assert np.array_equal(s,old["samples"]) and np.array_equal(v,old['vertices'])
    if r['status']!='ok':return r
    assert np.isfinite(s).all() and np.allclose(s[:,0],np.arange(1,len(s)+1)*.004)
    vals=[]
    end_errors=[]
    for i,(a,b) in enumerate(zip(v,v[1:]),1):
        z=s[s[:,1]==i]
        vals.append(travel(z[:,2:5],a,b))
        end_errors.append(1000*np.linalg.norm(z[-1,2:5]-b))
        assert len(z)>=51 and max(np.linalg.norm(z[-51:,2:5]-b,axis=1))*1000<=2 and max(z[-51:,5])<=1
    r.update(p95_mm=max(t[0] for t in vals),peak_mm=max(t[1] for t in vals),
        n_mid=sum(t[2] for t in vals),worst_end_mm=max(end_errors),seconds=z[-1,0])
    if kind=='lift':
        h=s[s[:,1]==2]
        assert len(h)==750 and np.isclose(h[-1,0]-z[-1,0],3.0)
        mm=1000*np.linalg.norm(h[:,2:5]-v[-1],axis=1)
        r.update(hold_peak_mm=max(mm),hold_mean_mm=np.mean(mm),hold_peak_deg=max(h[:,5]),
                 hold_stable=bool(max(mm)<=2 and max(h[:,5])<=1),
                 hold_end_mm=mm[-1],hold_samples=len(mm))
    return r

if __name__=="__main__":
    kind=sys.argv[1]
    rows=[score_load(p,kind) for p in sorted(Path(kind).glob("*.npz"))]
    assert len(rows)==(24 if kind=='load' else 12)
    groups=defaultdict(dict)
    for r in rows:
        groups[(r['plane'],r['dy'])][r['estimate']]=r
    assert all(set(g)=={0,50,100} for g in groups.values())
    for (p,y),g in sorted(groups.items()):
        print(p,y,[(e,round(r['p95_mm'],4) if r['status']=='ok' else r['status']) for e,r in sorted(g.items())])
        for r in g.values():
            if r['status']==g[0]['status']=='ok':
                r["improvement_pct"]=100*(1-r['p95_mm']/g[0]['p95_mm'])
                r["time_change_pct"]=100*(r['seconds']/g[0]['seconds']-1)
    write(kind+'.csv',rows)
    for p in sorted(set(r['plane'] for r in rows)):
        for e in (0,50,100):
            done=[r for r in rows if r['plane']==p and r['estimate']==e and r['status']=='ok']
            print(p,e,'completed',len(done),'medians',[(k,round(float(np.median([r[k] for r in done if k in r])),5)) for k in ['p95_mm','peak_mm','worst_end_mm','seconds','improvement_pct','time_change_pct','hold_peak_mm','hold_mean_mm','hold_peak_deg'] if any(k in r for r in done)])
            if kind=='lift':
                print('stable',sum(r['hold_stable'] for r in done),'of 4','hold peaks',[(r['dy'],round(r['hold_peak_mm'],4)) for r in done])
            if p=="front" and e==100:
                ok=len(done)==4 and all("improvement_pct" in r for r in done) and np.median([r['improvement_pct'] for r in done])>=20
                Path('advance.txt').write_text('yes' if ok else 'no')
