"""Run the previously fixed schedule under errors in the reported load."""
from pathlib import Path
from itertools import product
from multiprocessing import get_context
from functools import partial
from transfer import trial
if __name__=='__main__':
    Path('weights').mkdir(exist_ok=True)
    jobs=[(d,y,g,m,e) for g,d,y,e,m in product([150,50,100],["down","up"],[-50,-35,35,50],[-20,0,20],["full","earlier"])]
    with get_context('fork').Pool(8) as pool:
        pool.map(partial(trial,folder='weights'),jobs,chunksize=1)
