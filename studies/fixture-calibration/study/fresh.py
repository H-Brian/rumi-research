"""Native Bullet outcome and trajectories for fresh cameras; no RGB during physics."""
import concurrent.futures,json,pathlib,sim
from fixture import FRESH
from physics import run
ROOT=pathlib.Path('fixture-calibration/input/fresh')
def task(args):
 c,case,seed=args;a=run(c,case,seed,render=False)
 ROOT.mkdir(parents=True,exist_ok=True)
 (ROOT/f'{c[0]}-{case}.json').write_text(json.dumps(a,separators=(',',':')))
 return c[0],case,a['summary']['truth']
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(8) as ex:
  for x in ex.map(task,[(c,k,20261420+i) for i,c in enumerate(FRESH) for k in sim.CASES]): print(*x,flush=True)
