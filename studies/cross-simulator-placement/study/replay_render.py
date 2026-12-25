"""Counterfactual same Bullet state in the original MuJoCo renderer; no MuJoCo dynamics."""
import pathlib, json, argparse, concurrent.futures
import numpy as np
import sim, mujoco
from retreat_sim import tagged_scene,CONFIGS
from vision import observe
ROOT=pathlib.Path('cross-simulator')
def task(path):
    a=json.loads(path.read_text());s=a['summary'];name=s['config']
    config=next(c for c in CONFIGS if c[0]==name);_,cam,roll,gain,cast,dynamic=config
    m,*_=tagged_scene(config,s['seed']);d=mujoco.MjData(m)
    def ident(ty,n):return sim.nameid(m,ty,n)
    fL=ident(mujoco.mjtObj.mjOBJ_GEOM,'fingerL');fR=ident(mujoco.mjtObj.mjOBJ_GEOM,'fingerR');camera=ident(mujoco.mjtObj.mjOBJ_CAMERA,'side');main=ident(mujoco.mjtObj.mjOBJ_LIGHT,'main')
    joints=[m.jnt_qposadr[ident(mujoco.mjtObj.mjOBJ_JOINT,n)] for n in ('intendedjoint','decoyjoint')]
    obs=[]
    with mujoco.Renderer(m,height=sim.H,width=sim.W) as renderer:
        for x in a['reference']:
            for j,pos,quat in zip(joints,([x['x'],x['y'],x['z']],x['otherpos']),(x['quat'],x['otherquat'])):
                d.qpos[j:j+7]=list(pos)+[quat[3],*quat[:3]]
            d.mocap_pos[0]=x['grip'];d.mocap_pos[1]=x['screen']
            opened=x['open_command'];t=x['t']
            m.geom_pos[fL,0]=-.075 if opened else -.045;m.geom_pos[fR,0]=.075 if opened else .045
            if dynamic=='cam_shift' and t>=3:
                new=np.array(cam)+[.065,.035,.04];m.cam_pos[camera]=new;m.cam_quat[camera]=sim.camquat(sim.xyaxes(new,roll+7))
            if dynamic=='red_step' and t>=3:m.light_diffuse[main]=[1.2,.35,.3]
            if dynamic=='dim_step' and t>=3:m.light_diffuse[main]=[.18,.19,.2];m.light_ambient[main]=[.05,.05,.05]
            mujoco.mj_forward(m,d);renderer.update_scene(d,camera='side')
            obs.append(observe(renderer.render(),t,x['grasp_command'],opened))
    a['observations']=obs
    target=ROOT/'replay'/path.parent.name;target.mkdir(parents=True,exist_ok=True)
    (target/path.name).write_text(json.dumps(a,separators=(',',':')))
    return path.stem
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--split',required=True);ap.add_argument('--workers',type=int,default=3);args=ap.parse_args()
    files=[f for f in sorted((ROOT/'input'/args.split).glob('*.json')) if not (ROOT/'replay'/args.split/f.name).exists()]
    with concurrent.futures.ProcessPoolExecutor(args.workers) as ex:
        for n in ex.map(task,files):print(n,flush=True)
