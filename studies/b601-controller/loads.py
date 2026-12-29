from pathlib import Path
from itertools import product
from multiprocessing import get_context
import numpy as np
import sys
import driver

def trial(job):
    kind,plane,dy,estimate=job
    if kind=='lift':
        import lift_driver
        r=lift_driver.run(dy,100,estimate)
    else:
        r=driver.run(plane,dy,100,"dls",.15,2,estimate)
    name=f"{kind}/{plane}_{dy}_{estimate}.npz"
    np.savez_compressed(name,plane=plane,dy=dy,estimate=estimate,**r)
    print(name,r['status'],len(r['samples']),flush=True)

if __name__=='__main__':
    kind=sys.argv[1]
    assert kind in ('load','lift')
    if kind=='lift':
        assert Path("advance.txt").read_text().strip()=="yes"
    Path(kind).mkdir(exist_ok=True)
    jobs=list(product([kind],["front","base"] if kind=="load" else ["vertical"],[-20,-10,10,20],[0,50,100]))
    with get_context('fork').Pool(7) as pool: pool.map(trial,jobs,chunksize=1)
