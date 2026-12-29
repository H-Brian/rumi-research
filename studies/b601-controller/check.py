"""Cross-check results from raw traces via an independent axis-aligned distance formula."""
from pathlib import Path
import csv
import numpy as np

for phase in ('load','lift'):
    with open(phase+'.csv') as f:
        records=list(csv.DictReader(f))
    assert len(records)==(24 if phase=='load' else 12)
    checks=0
    for r in records:
        assert r['status']=='ok'
        p=Path(phase)/"{plane}_{dy}_{estimate}.npz".format(**r)
        with np.load(p,allow_pickle=False) as f:
            z,v=f['samples'],f['vertices']
        scores=[]
        for i,(a,b) in enumerate(zip(v,v[1:]),1):
            axis,=np.flatnonzero(abs(b-a)>1e-10)
            j,k=sorted({0,1,2}-{axis})
            lo,hi=sorted([a[axis],b[axis]])
            u=z[z[:,1]==i,2:5]
            mid=u[(u[:,axis]>=lo+.016)&(u[:,axis]<=hi-.016)]
            distance=np.hypot(mid[:,j]-a[j],mid[:,k]-a[k])*1000
            scores.append(np.quantile(distance,.95))
            checks+=1
        assert abs(max(scores)-float(r['p95_mm']))<1e-9
        if phase=='lift':
            hold=z[z[:,1]==2]
            assert hold.shape==(750,9) and np.isfinite(hold).all()
            assert abs(max(np.linalg.norm(hold[:,2:5]-v[1],axis=1)*1000)-float(r['hold_peak_mm']))<1e-9
            assert np.max(hold[:,5])<=1
    print(phase,checks,"independent segment checks passed")
