"""Rerun samples end-to-end and compare exact saved simulator/observation output."""
import json, pathlib, concurrent.futures
import sim,retreat_sim
from vision import observe
ROOT=pathlib.Path('marker-lift')
items=[('held','H0','normal'),('held','H6','stuck_grasp'),('retreat-held','G1','normal'),('retreat-held','G6','late_disturbance')]
def one(it):
 split,c,case=it
 p=ROOT/'input'/split/f'{c}-{case}.json';a=json.loads(p.read_text())
 runner=retreat_sim if split.startswith('retreat') else sim
 cfg=next(q for q in runner.CONFIGS if q[0]==c)
 ref,obs,summary=runner.run(cfg,case,a['summary']['seed'],observer=observe)
 return dict(split=split,config=c,case=case,reference_exact=ref==a['reference'],raw_pixels_corners_exact=obs==a['observations'],episode_exact=summary==a['summary'])
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(2) as ex:rows=list(ex.map(one,items))
 (ROOT/'results'/'sample_replay.json').write_text(json.dumps(rows,indent=2)+'\n')
 print(rows)
 assert all(r['reference_exact'] and r['raw_pixels_corners_exact'] and r['episode_exact'] for r in rows)
