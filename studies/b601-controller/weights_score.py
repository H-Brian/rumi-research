"""Validate the estimated mass, paired starts and independent motion measurements."""
from pathlib import Path
from collections import defaultdict
from itertools import product
import numpy as np
from transfer_score import one, pairs, med, write

def read(p):
    info=one(p)
    r,entry,s,c=info
    with np.load(p,allow_pickle=False) as z:
        v=z['vertices']
        err,est=int(z['error_pct']),int(z['estimate_g'])
    assert est*100==r['g']*(100+err)
    r.update(error_pct=err,estimate_g=est)
    if r['status']=='ok':
        z=np.clip((c[:,0]-.7)/.2,0,1)
        expected=np.ones(len(z)) if r['mode']=='full' else .5+.5*z**2*(3-2*z)
        assert np.allclose(c[:,1],expected,atol=1e-12,rtol=0)
        assert np.allclose(c[:,2],est*expected,atol=1e-10,rtol=0)
        r['max_command_g']=max(c[:,2])
        f=(s[:,4]-v[0,2])/(v[1,2]-v[0,2])
        lat=np.hypot(s[:,2]-v[0,0],s[:,3]-v[0,1])*1000
        r['last30_mm']=max(lat[np.flatnonzero(f>=.70)[0]:])
        r['hold_outside_1mm_s']=np.count_nonzero(np.linalg.norm(s[-750:,2:5]-v[1],axis=1)>.001)*.004
    return info

def collect():
    blocks={err:defaultdict(dict) for err in (-20,0,20)}
    allrows=[]
    for p in sorted(Path('weights').glob('*.npz')):
        info=read(p)
        r=info[0]
        blocks[r['error_pct']][(r['direction'],r['g'],r['dy'])][r['mode']]=info
        allrows.append(r)
    assert len(allrows)==144
    for key in product(('down','up'),(50,100,150),(-50,-35,35,50)):
        entries=[]
        for b in blocks.values():
            assert set(b[key])=={'full','earlier'}
            entries.extend(t[1] for t in b[key].values())
        assert all(np.array_equal(e,entries[0]) for e in entries)
    write('weights.csv',allrows)
    return blocks,allrows

if __name__=="__main__":
    blocks,allrows=collect()
    pp=[]
    gates=[]
    for err,b in blocks.items():
        print("Reported mass error %",err)
        for mode in ('full','earlier'):
            runs=[data[mode][0] for data in b.values()]
            print(mode,'completed / 2mm / 1mm',sum(r['status']=='ok' for r in runs),sum(r['stable'] for r in runs),sum(r['tight'] for r in runs))
        paired=pairs(b,'earlier')
        good=[p for p in paired if 'reduction_pct' in p]
        for p in paired:
            p['error_pct']=err
            g=b[(p['direction'],p['g'],p['dy'])]
            x,y=g['full'][0],g['earlier'][0]
            p['estimate_g']=x['estimate_g']
            if 'reduction_pct' in p:
                p.update(delta_mm=x['mid_mm']-y['mid_mm'],last30_delta_mm=y['last30_mm']-x['last30_mm'],
                         full_mm=x['mid_mm'],earlier_mm=y['mid_mm'],full_hold_mm=x['hold_mm'],earlier_hold_mm=y['hold_mm'])
        pp+=paired
        ok=len(good)==24 and not any(p['lost_run'] or p['lost_hold'] for p in paired)
        for direction in ('up','down'):
            row=[p for p in good if p['direction']==direction]
            reduction=med(row,'reduction_pct')
            print(direction,'median %',round(reduction,3),'wins',sum(p['reduction_pct']>0 for p in row),'of',len(row),
                  'gains % by grams',[(g,round(med([p for p in row if p['g']==g],'reduction_pct'),3)) for g in (50,100,150)])
            ok=ok and reduction>=20
        for k in ('hold_change_mm','late_change_mm','last30_delta_mm','time_cost_pct'):
            vals=[p[k] for p in good]
            print(k,"median / worst / count above 0.1",round(np.median(vals),5),round(max(vals),5),sum(v>.1 for v in vals))
        ok=ok and max(max(p['hold_change_mm'],p['late_change_mm']) for p in good)<=.10 and med(good,'time_cost_pct')<=5
        print("Passed",ok)
        gates.append(ok)
    write('weights_pairs.csv',pp)
    print("Pass all three",all(gates))
