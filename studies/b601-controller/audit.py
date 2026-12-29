"""Check pair integrity against the raw samples. Recompute summary and exploratory timing."""
from pathlib import Path
from collections import defaultdict
import numpy as np
from score import score,distance,write
groups=defaultdict(dict)
trials=[]
for path in sorted(Path("test").glob("*.npz")):
    r,edges=score(path)
    with np.load(path,allow_pickle=False) as f:
        s,v=f['samples'],f['vertices']
    key=(r['tol'],r['plane'],r['g'],r['dy'])
    groups[key][r['mode']]=(r,s)
    errs=[]
    for i in range(1,5):
        z=s[s[:,1]==i]
        if len(z)==0:continue
        errs.extend(distance(z[:,2:5],v[i-1],v[i]))
        ix=np.flatnonzero(np.diff(z[:,6],prepend=0)>0)+1
        assert set(ix%5).issubset({0,3})
        if r["status"]=="ok":
            # 51 samples at 250 Hz span 200 milliseconds.
            assert len(z)>=51 and np.max(np.linalg.norm(z[-51:,2:5]-v[i],axis=1))*1000<=r['tol']
            assert max(z[-51:,5])<=1
    first=np.flatnonzero(s[:,6]>0)
    r["first_call_s"]=s[first[0],0] if len(first) else None
    r["peak_s"]=s[np.argmax(errs),0] if r['status']=='ok' else None
    r["active_edges"]=sum(e['accepted']>0 for e in edges)
    trials.append(r)
assert len(groups)==32 and len(trials)==96
for key,g in groups.items():
    assert set(g)=={'zero','dls','ppo'}
    assert len(set(r["first_call_s"] for r,s in g.values()))==1
    t=g["ppo"][0]["first_call_s"]
    p=[s[s[:,0]<=t,:6] if t else s[:,:6] for r,s in g.values()]
    assert all(np.array_equal(p[0],x) for x in p)
print("32 matched triplets and all completed corner holds verified")
write("audit.csv",trials)
for tol in (2,1):
    print("Corner tolerance mm",tol)
    for m in ['zero','dls','ppo']:
        rows=[r for r in trials if r['tol']==tol and r['mode']==m]
        done=[r for r in rows if r['status']=='ok']
        print(m,"finished",len(done),"applied / edges / runs",sum(r['accepted'] for r in rows),sum(r['active_edges'] for r in rows),sum(r['accepted']>0 for r in rows),
              "over tolerance during travel",sum(r['peak_mm']>tol for r in done))
        for k in ['p95_mm','peak_mm','end_mm','seconds']:
            print(k,'median, max',np.round([np.median([r[k] for r in done]),max(r[k] for r in done)],6))
    for c in ['zero','dls']:
        pairs=[(g[c][0],g['ppo'][0]) for key,g in groups.items() if key[0]==tol]
        print("PPO vs",c,"new completions / losses",sum(a['status']!='ok' and b['status']=='ok' for a,b in pairs),sum(a['status']=='ok' and b['status']!='ok' for a,b in pairs))
        both=[(a,b) for a,b in pairs if a['status']==b['status']=='ok']
        for k in ['p95_mm','end_mm','seconds']:
            d=np.array([a[k]-b[k] for a,b in both])
            print(k,"better/tie/worse",sum(d>1e-9),sum(abs(d)<=1e-9),sum(d< -1e-9),"control - PPO min/median/max",np.round([min(d),np.median(d),max(d)],7))
        print("median paired time increase %",100*np.median([b["seconds"]/a["seconds"]-1 for a,b in both]))
for key,g in sorted(groups.items()):
    if key[:3]==(2,'front',100):
        r=g['ppo'][0]
        assert r['peak_s']<r['first_call_s'] and r['peak_mm']==g['dls'][0]['peak_mm']
        print('Exploratory check',key,'peak mm, peak s, first proposal s',r['peak_mm'],r['peak_s'],r['first_call_s'])
