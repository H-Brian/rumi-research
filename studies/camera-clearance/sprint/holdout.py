"""Additional unseen starts. Keep the same simulator and settings."""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import gate as g
from run_gates import paired
if __name__=='__main__':
    g.init(g.folder)
    with (g.here/'holdout_states.csv').open() as fp:rows=list(csv.DictReader(fp))
    assert len(rows)==224 and all(r['split']=='holdout' for r in rows)
    # Score the predictor before running the dynamic simulation.
    predictions=[]
    for r in rows:
        s=g.transfer(r)
        staged=g.eligible(s)=='ready'
        hi=np.max((s[:3]+g.V@g.transforms(s[3:7]).T)[:,2])*1000
        flags=[int(staged and int(r['clear'])==1 and hi+bias<=30.) for bias in (0,-2,2)]
        predictions.append(dict(uid=r['uid'],staged=int(staged),top_mm=hi,admit=flags[0],bias_low=flags[1],bias_high=flags[2]))
    g.write(g.here/'predictions.csv',predictions)
    with ProcessPoolExecutor(max_workers=4,initializer=g.init,initargs=(g.folder,)) as pool:
        for name in ('primary','half_step'):
            out=[r for pair in pool.map(paired,[(r,name) for r in rows],chunksize=2) for r in pair]
            assert len(out)==448
            g.write(g.here/('holdout_'+name+'.csv'),out)
