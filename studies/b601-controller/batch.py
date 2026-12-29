"""Run development trials or the held-out square grid. Writes only local arrays."""
import os
import time
from itertools import product
from multiprocessing import get_context
from pathlib import Path
import sys
import numpy as np
import driver

def trial(job):
    phase, plane, dy, g, tol, mode, damp = job
    name=f"{phase}/{plane}_{dy}_{g}_{tol}_{mode}_{damp}.npz"
    start=time.monotonic()
    r=driver.run(plane,dy,g,mode,damp,tol)
    np.savez_compressed(name,plane=plane,dy=dy,g=g,tol=tol,mode=mode,damping=damp,**r)
    print(name,r['status'],len(r['samples']),round(time.monotonic()-start,1),flush=True)

def run(phase, workers):
    Path(phase).mkdir(exist_ok=True)
    if phase=="dev":
        shifts=[0]
        options=[("dls",d) for d in (.01,.05,.15)]
    else:
        assert phase=="test"
        shifts=[-20,-10,10,20]
        d=float(Path("chosen.txt").read_text())
        options=[("zero",0),("dls",d),("ppo",0)]
    jobs=[(phase,p,dy,g,t,m,d) for t,g,p,dy,(m,d) in product([2,1],[100,0],["front","base"],shifts,options)]
    with get_context('fork').Pool(workers) as pool:
        pool.map(trial,jobs,chunksize=1)
if __name__=="__main__":
    run(sys.argv[1],int(os.environ.get("WORKERS", "6")))
