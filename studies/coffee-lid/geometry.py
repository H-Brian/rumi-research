"""Generate initial poses with the pinned Coffee task, with no controller rollout."""
import argparse,csv,json,math,random
from pathlib import Path
import numpy as np

def geometry(env):
    d=env.sim.data
    def idx(k):return env.obj_body_id['coffee_'+k]
    a=d.body_xmat[idx('machine')].reshape(3,3)
    return [float(x) for x in (*d.body_xpos[idx('pod'),:2],*d.body_xpos[idx('pod_holder'),:2],math.atan2(a[1,0],a[0,0]))]

def main(root,out):
    import robosuite,mimicgen
    task=json.loads((root/'programs/mimicgen/coffee_d1/task.json').read_bytes())
    kw=task['environment']['env_args']['env_kwargs']
    kw.update(hard_reset=False,use_camera_obs=False,has_offscreen_renderer=False)
    env=robosuite.make('Coffee_D1',**kw)
    try:
        with out.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['episode','pod_x','pod_y','holder_x','holder_y','machine_yaw'])
            for seed,_,_ in json.loads((root/'programs/mimicgen/coffee_d1/heldout.json').read_bytes())['results']:
                np.random.seed(seed);random.seed(seed);env.reset()
                w.writerow([seed,*geometry(env)])
                if seed%100==0:print(seed,geometry(env),flush=True)
    finally:env.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path);parser.add_argument('out',type=Path)
    args=parser.parse_args()
    main(args.root,args.out)
