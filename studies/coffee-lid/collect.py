"""Capture the original terminal states and action streams before any intervention."""
from pathlib import Path
import json,argparse,hashlib
import numpy as np
from replay import Observer,measure
import deferred

def state(e):
    d=e.sim.data
    out={key:getattr(d._data,key).tolist() for key in ['qpos','qvel','qacc_warmstart','act','ctrl','mocap_pos','mocap_quat','qfrc_applied','xfrc_applied']}
    out['time']=float(d.time)
    out['grip']=np.asarray(e.robots[0].gripper.current_action).tolist()
    return out

class Capture(Observer):
    def _camera_env(self,e,seed,cfg,cameras):
        w,p=super()._camera_env(e,seed,cfg,cameras)
        self.actions=[]
        w.add_step_observer(lambda a,*unused:self.actions.append(np.asarray(a,dtype=float).tolist()))
        return w,p

def run(repo,dest,seeds):
    root=repo.resolve()/'programs/mimicgen/coffee_d1'
    deferred.install()
    backend=Capture(json.loads((root/'task.json').read_bytes()))
    e=backend.make_env(render=False,camera='agentview',width=512,height=512,render_gpu=0)
    e.hard_reset=False
    dest.mkdir(parents=True,exist_ok=True)
    try:
        for seed in seeds:
            f=dest/f'{seed}.json'
            if f.is_file(): continue
            deferred.begin('base')
            cfg=dict(video_dir=None,camera='agentview',horizon=400,video_stride=1,trace_dir=str(dest/'trace'/str(seed)),trace_level='none',perception_perturbation=None)
            r=backend.run_one(e,'graph',root/'workflow',seed,cfg)
            nodes={n['name']:n.get('output') for n in r['graph']['trace_summary']['nodes']}
            assert len(backend.actions)==r['steps']
            assert hashlib.sha256(np.array(backend.actions,dtype=np.float64).tobytes()).hexdigest()==backend.path.hexdigest()
            row=dict(seed=seed,initial_hash=backend.qhash,action_hash=backend.path.hexdigest(),actions=backend.actions,
                  graph_exit=r['graph']['exit_status'],success=r['success'],steps=r['steps'],error=r['graph']['error'],
                  verification=nodes.get('close_lid.verify'),machine=nodes.get('perceive_scene.locate_machine'),
                  end=measure(e),state=state(e),frames=deferred.reads[-3:])
            f.with_suffix('.tmp').write_text(json.dumps(row,allow_nan=False)+'\n')
            f.with_suffix('.tmp').rename(f)
            print(seed,r['steps'],row['end']['native'],row['verification'],flush=True)
    finally:e.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('repo',type=Path);p.add_argument('dest',type=Path)
    p.add_argument('seeds',nargs='+',type=int)
    a=p.parse_args();run(a.repo,a.dest,a.seeds)
