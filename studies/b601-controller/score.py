"""Measure distance to the *finite* commanded edge in world coordinates."""
import csv
from pathlib import Path
from collections import defaultdict
import sys
import numpy as np

def distance(x, a, b):
    vec=b-a
    frac=np.clip(((x-a)@vec)/(vec@vec),0.,1.)
    return np.linalg.norm(x-(a+frac[:,None]*vec),axis=1)*1000

def score(path):
    with np.load(path,allow_pickle=False) as data:
        row={k:data[k].item() for k in ('plane','dy','g','tol','mode','damping','status')}
        x,v=data['samples'],data['vertices']
    assert np.isfinite(x).all() and np.isfinite(v).all()
    assert np.allclose(np.linalg.norm(np.diff(v,axis=0),axis=1),0.16)
    assert np.allclose(v[0],v[4])
    assert np.allclose(x[:,0],np.arange(1,len(x)+1)*.004)
    assert np.all(np.diff(x[:,1])>=0)
    edges=[]
    row['ticks']=len(x)
    for i,(a,b) in enumerate(zip(v,v[1:]),1):
        z=x[x[:,1]==i]
        if len(z)==0: continue
        assert np.all(np.diff(z[:,6:9],axis=0)>=0)
        err=distance(z[:,2:5],a,b)
        calls,prop,applied=map(int,z[-1,6:9])
        assert 0 <= applied <= prop <= calls
        if row['mode']=='zero': assert applied==prop==0
        edges.append(dict(**row,edge=i,edge_s=len(z)*.004,p95_mm=np.percentile(err,95),
                           peak_mm=max(err),end_mm=np.linalg.norm(z[-1,2:5]-b)*1000,
                           end_deg=z[-1,5],calls=calls,proposed=prop,accepted=applied))
    for k in ('calls','proposed','accepted'):
        row[k]=sum(e[k] for e in edges)
    if row['status']=='ok':
        assert len(edges)==4
        row.update(seconds=x[-1,0],**{k:max(e[k] for e in edges) for k in ('p95_mm','peak_mm','end_mm','end_deg')})
    return row,edges

def write(path,rows):
    with open(path,'w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)

if __name__=='__main__':
    phase=sys.argv[1]
    rows=[]; edges=[]
    for item in sorted(Path(phase).glob('*.npz')):
        r,e=score(item)
        rows.append(r)
        edges.extend(e)
    assert len(rows)=={'dev':24,'test':96}[phase],len(rows)
    write(phase+'.csv',rows)
    write(phase+'_edges.csv',edges)
    if phase=='dev':
        options=[]
        for damp in [.01,.05,.15]:
            done=[r for r in rows if r['damping']==damp and r['status']=='ok']
            assert done
            options.append((-len(done),np.mean([r['p95_mm'] for r in done]),np.mean([r['seconds'] for r in done]),damp))
        print(options)
        Path('chosen.txt').write_text(str(min(options)[-1])+'\n')
