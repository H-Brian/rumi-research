"""Evaluate the same two opening heights on every endpoint and keep skipped starts explicit."""
from pathlib import Path
import argparse,csv,sys,time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gate as g

variants={'primary':(2,.001,True),'half_step':(2,.0005,True),'weak':(1,.001,True),'strong':(4,.001,True),'open':(2,.001,False)}
def paired(args):
    r,scenario=args
    cap,h,stop=variants[scenario]
    s=g.transfer(r)
    start=g.eligible(s)
    output=[]
    for height in [32,70]:
        if start=='ready':
            details=g.run(s,height,cap=cap,h=h,stop=stop)
        else:details=dict(result=start,passed=0)
        output.append(dict(uid=r['uid'],split=r['split'],method=r['method'],published_rule=r['published_rule'],
                  variant=scenario,force_cap_N=cap,step_ms=h*1000,stop=int(stop),height_mm=height,start_status=start,**details))
    return output
def evaluate(where,inputs,workers):
    with (where/'states.csv').open() as fp:rows=list(csv.DictReader(fp))
    assert len(rows)==462 and len({r['uid'] for r in rows})==462
    assert all(r['expected']==r['published_rule'] for r in rows if r['split']=='public')
    controls=g.check(inputs)
    assert all(r['passed'] for r in controls if r['name'] in ('flat','flipped') or (r['name'] in ('across','upright') and r['height_mm']==70))
    assert not any(r['passed'] for r in controls if r['name']=='no_push')
    g.write(where/'controls.csv',controls)
    g.write(where/'controls_open.csv',g.check(inputs,stop=False))
    start=time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers,initializer=g.init,initargs=(inputs,)) as pool:
        for variant in variants:
            data=[line for pair in pool.map(paired,[(r,variant) for r in rows],chunksize=2) for line in pair]
            assert len(data)==924
            g.write(where/(variant+'.csv'),data)
            for ht in (32,70):
                x=[r for r in data if r['height_mm']==ht]
                print(variant,ht,'counts',dict(Counter(r['result'] for r in x)), 'among upstream passes',dict(Counter(r['result'] for r in x if r['published_rule']=='1')),flush=True)
            print('Elapsed seconds',round(time.perf_counter()-start,2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers',type=int,default=3)
    p.add_argument('--inputs',type=Path,default=g.folder)
    args=p.parse_args()
    evaluate(g.here,args.inputs,args.workers)
