"""Run paired, isolated Godot rollouts. Output is for offline policy development."""
import argparse, csv, json, os, subprocess, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from design import SPLITS, cases

ROOT=Path(__file__).resolve().parent

def one(args):
    engine,case,first,retry,f=args
    if f.exists() and len(f.read_text().splitlines())==65:return
    partial=f.with_suffix('.tmp')
    command=['godot','--headless','--single-threaded-scene','--disable-render-loop','--fixed-fps','30','--path',str(ROOT/engine),'--script',str(ROOT/'run.gd'),'--',str(case),str(first),str(retry),str(partial)]
    res=subprocess.run(command,capture_output=True,timeout=180,text=True)
    if res.returncode or 'ERROR:' in res.stderr or len(partial.read_text().splitlines())!=65:
        raise RuntimeError(str(f)+': '+res.stderr[-800:])
    partial.replace(f)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('engine',choices=['jolt','builtin'])
    p.add_argument('split',choices=list(SPLITS))
    p.add_argument('output',type=Path)
    p.add_argument('--workers',type=int,default=4)
    a=p.parse_args()
    rows=list(cases(a.split))
    dest=a.output.resolve()/f'{a.engine}-{a.split}'
    dest.mkdir(exist_ok=True,parents=True)
    work=[]
    for i in range(0,len(rows),64):
        f=dest/f'{i}.json'
        f.write_text(json.dumps(rows[i:i+64],separators=(',',':')))
        work += [(a.engine,f,x,y,dest/f'{i}_{x}_{y}.csv') for x in range(4) for y in range(-1,4)]
    start=time.monotonic()
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for j,_ in enumerate(ex.map(one,work),1):
            if j%10==0:print(j,len(work),round(time.monotonic()-start,2),flush=True)
    with (dest/'all.csv').open('w',newline='') as out:
        w=csv.writer(out)
        seen={}
        for _,_,_,_,f in work:
            it=csv.reader(f.read_text().splitlines())
            hdr=next(it)
            if not seen:w.writerow(hdr)
            for row in it:
                key=tuple(row[:2])
                state=row[3:4]+row[5:16]
                if seen.setdefault(key,state)!=state:raise ValueError(f'First branch changed for {key}')
                w.writerow(row)
        assert len(seen)==4*len(rows)
    print('Checked',len(seen),'first attempts.',flush=True)
if __name__=='__main__':main()
