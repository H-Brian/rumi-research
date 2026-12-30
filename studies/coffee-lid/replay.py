"""Run one or more Coffee_D1 replays. See README for pinned setup."""
from pathlib import Path
import sys,json,math,time,hashlib,random,argparse
import numpy as np
from geometry import geometry
from arise.backends.robosuite.mimicgen_tasks.coffee import CoffeeBackend
from arise.backends.robosuite.common.vision_env import VisionRobosuiteEnvAdapter
from arise.backends.robosuite.common.perturbed_env import PerturbedVisionEnv

def pairs(root):
    scores=json.loads((root/'heldout.json').read_bytes())['results']
    good={s for s,w,n in scores if w}
    result=[]
    for seed,win,steps in scores:
        if not win:
            neighbor=min(good,key=lambda x:(abs(seed-x),x))
            good.remove(neighbor);result.append((seed,neighbor))
    return result

def measure(e):
    d=e.sim.data
    z=d.site_xpos[e.robots[0].eef_site_id,2]
    rim=d.body_xpos[e.obj_body_id['coffee_pod_holder'],2]+e.pod_holder_size[2]
    gripper=e.robots[0].gripper
    contact=bool(e.check_contact(gripper,e.coffee_machine) or e.check_contact(gripper,e.coffee_pod))
    return dict(height_mm=float(z-rim)*1000,lid_deg=float(np.degrees(d.qpos[e.hinge_qpos_addr])),
                pod=bool(e._check_pod()),lid=bool(e._check_lid()),touch=contact,
                clear=bool(z-rim>=.080 and not contact),native=bool(e._check_success()))

def extra(e,end):
    for name in list(e.observation_names):
        if name.endswith(('_image','_depth')):e.modify_observable(observable_name=name,attribute='enabled',modifier=False)
    x=end; lift=[];hold=[]
    for i in range(20):
        if x['clear']:break
        a=np.zeros(7);a[2]=min(.25,max(0.,(100-x['height_mm'])/50))
        e.step(a);x=measure(e);lift.append(x)
    if not x['clear']:return dict(status='unknown',lift=lift,hold=hold)
    for i in range(20):
        e.step(np.zeros(7));hold.append(measure(e))
    stable=all(t['native'] for t in lift+hold) and all(t['clear'] for t in hold)
    return dict(status='stable' if stable else 'lost',lift=lift,hold=hold)

MODES={'base':None,'sham':{'entries':[]},'shift':{'entries':[dict(type='extrinsic',trans_m=.003,rot_deg=0.,cameras='fixed')]},
       'lag':{'entries':[dict(type='frame_lag',steps=2,cameras='all')]}}

class Observer(CoffeeBackend):
    def _camera_env(self,env,seed,config,cameras):
        w,p=super()._camera_env(env,seed,config,cameras)
        self.wrapper=w
        reset=w.reset
        def start(*args,**kw):
            ans=reset(*args,**kw)
            self.scene=geometry(env)
            self.qhash=hashlib.sha256(env.sim.data.qpos.tobytes()).hexdigest()
            self.path=hashlib.sha256()
            def record(a,obs,r,d):
                self.path.update(np.asarray(a,dtype=np.float64).tobytes())
            w.add_step_observer(record)
            return ans
        w.reset=start
        return w,p

def main():
    p=argparse.ArgumentParser()
    p.add_argument('repo',type=Path);p.add_argument('dest',type=Path)
    p.add_argument('--seeds',type=int,nargs='+')
    p.add_argument('--modes',nargs='+',default=['base'],choices=list(MODES))
    p.add_argument('--reuse',action='store_true')
    p.add_argument('--inspect',action='store_true')
    p.add_argument('--fast',action='store_true')
    args=p.parse_args()
    root=args.repo.resolve()/'programs/mimicgen/coffee_d1'
    out=args.dest;out.mkdir(parents=True,exist_ok=True)
    backend=Observer(json.loads((root/'task.json').read_bytes()))
    group=pairs(root)
    print('pairs',group,flush=True)
    if args.fast:
        import deferred
        deferred.install()
    t=time.monotonic()
    e=backend.make_env(render=False,camera='agentview',width=512,height=512,render_gpu=0)
    if args.reuse:e.hard_reset=False
    print('ready in',time.monotonic()-t,flush=True)
    try:
        for seed in args.seeds or sum(map(list,group),[]):
            for mode in args.modes:
                key=f'{seed}-{mode}'
                tar=out/(key+'.json')
                if tar.exists():continue
                cfg=dict(video_dir=None,camera='agentview',horizon=400,video_stride=1,trace_dir=str(out/'trace'/key),
                         trace_level='none',perception_perturbation=MODES[mode])
                t=time.monotonic()
                if args.fast:deferred.begin(mode)
                r=backend.run_one(e,'graph',root/'workflow',seed,cfg)
                print('return',r.keys(),str(r.get('termination_reason'))[:100],flush=True)
                final=measure(e)
                if args.fast: stats=deferred.stats()
                else:stats={}
                data=dict(seed=seed,mode=mode,success=bool(r['success']),steps=int(r['steps']),reason=r.get('termination_reason'),graph_exit=r['graph']['exit_status'],error=r['graph']['error'],
                     perturbation=r.get('perception_perturbation'),measurement_error=r.get('measurement_error'),
                     initial=backend.scene,initial_hash=backend.qhash,action_hash=backend.path.hexdigest(),
                     end=final,post=extra(e,final) if r['success'] else None,render=stats,
                     seconds=round(time.monotonic()-t,2))
                if r['success']:
                    for name in list(e.observation_names):
                        if name.endswith(('_image','_depth')):e.modify_observable(observable_name=name,attribute='enabled',modifier=True)
                if args.inspect:
                    nodes=(r['graph']['trace_summary'] or {}).get('nodes',[])
                    data['visited']=[n['name'] for n in nodes]
                    data['verification']=[{k:n[k] for k in ['name','status','output'] if k in n}
                       for n in nodes if n['name'].startswith('close_lid')]
                    if not args.fast:
                        from PIL import Image
                        for cam in ('agentview','frontview','robot0_eye_in_hand'):
                            obs=backend.wrapper._current_obs[cam+'_image']
                            Image.fromarray(obs[::-1]).save(out/(key+'-'+cam+'.png'))
                temp=tar.with_suffix('.tmp')
                temp.write_text(json.dumps(data,allow_nan=False,indent=2)+'\n');temp.rename(tar)
                print(key,data['success'],data['steps'],data['reason'],(data['post'] or {}).get('status'),data['seconds'],flush=True)
    finally:e.close()
if __name__=='__main__':main()
