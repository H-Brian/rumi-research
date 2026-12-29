from pathlib import Path
from itertools import product
from multiprocessing import get_context
from functools import partial
from transfer import trial
if __name__=='__main__':
    Path('earlier').mkdir(exist_ok=True)
    jobs=list(product(('up','down'),[-40,-25,25,40],[50,100,150],['full','ramp','earlier']))
    with get_context('fork').Pool(8) as pool:
        pool.map(partial(trial,folder='earlier'),jobs,chunksize=1)
