#!/usr/bin/env python3
from pathlib import Path
import argparse, csv, json, itertools, collections, time
import numpy as np
import mujoco as mj
ROOT=Path(__file__).resolve().parent
SCENARIOS=['nominal','missed_grasp','early_release','edge_release','no_release','delayed_disturbance','high_release','boundary_release']
TARGET=np.array([.23,.16,.06])
HALF=.055
CORNERS=np.array(list(itertools.product([-.02,.02],repeat=3)))
N_FINAL=30
RULES=['command_open','measured_open','wait8','pose_only','release_pose5','release_stable5','contact5']
def first_run(x,k):
    v=np.asarray(x,dtype=bool)
    if len(v)<k:return None
    a=np.flatnonzero(np.convolve(v.astype(int),np.ones(k,int),'valid')==k)
    return int(a[0]+k-1) if len(a) else None
def after_seen(x):
    return np.maximum.accumulate(np.asarray(x,bool))
def controls(sc,src,dx,dy):
    # Values are palm xyz and finger joint closure command (same for both fingers).
    pick=src.copy()
    if sc=='missed_grasp':pick[0]+=.076
    xy=TARGET[:2].copy()
    if sc=='edge_release':xy[0]+=.045+dx*.003;xy[1]+=.004*dy
    if sc=='boundary_release':xy[0]+=.033+dx*.008;xy[1]+=.004*dy
    lift=.205
    lower=.100 if sc!='high_release' else .150
    initial=np.r_[pick[:2],.19,0.]
    # each keyframe is (seconds, palm xyz/finger command); frame endpoints exact.
    path=[(.45,initial),( .65,np.r_[pick[:2],.060,0.]),
          (.45,np.r_[pick[:2],.060,.038]),
          (.65,np.r_[pick[:2],lift,.038]),
          (.25,np.r_[pick[:2],lift,.038])]
    if sc=='early_release':
        mid=(pick[:2]+xy)*.5
        path.extend([(.55,np.r_[mid,lift,.038]),(.35,np.r_[mid,lift,0.]),(.55,np.r_[xy,lift,0.])])
        closed=0.
    else:
        path.append((1.0,np.r_[xy,lift,.038])); closed=.038
    path.extend([(.70,np.r_[xy,lower,closed]),(.25,np.r_[xy,lower,closed])])
    # physical release requested except the deliberately held-object control
    released=closed if sc=='no_release' else 0.
    path.append((.40,np.r_[xy,lower,released]))
    if sc=='no_release':path.append((.60,np.r_[xy,lower,released]))
    else:path.append((.60,np.r_[xy,.19,released]))
    path.append((2.0,np.r_[xy,lower if sc=='no_release' else .19,released]))
    return initial,path

def rollout(seed,sc):
    rng=np.random.default_rng(seed)
    m=mj.MjModel.from_xml_path(str(ROOT/'model.xml'));d=mj.MjData(m)
    gid=lambda k:mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,k)
    bid=mj.mj_name2id(m,mj.mjtObj.mjOBJ_BODY,'cube')
    cube,floor,platform,left,right=map(gid,['cube_geom','floor','platform','left_finger','right_finger'])
    source=np.array([-.23+rng.uniform(-.004,.004),-.16+rng.uniform(-.004,.004),.020])
    yaw=rng.uniform(-.12,.12);fric=rng.uniform(.65,1.10);mass=rng.uniform(.025,.045)
    dx,dy=rng.uniform(-1,1,2)
    m.geom_friction[cube,0]=fric
    m.body_mass[bid]=mass;m.body_inertia[bid]=2/3*mass*.02**2
    mj.mj_setConst(m,d)
    initial,path=controls(sc,source,dx,dy)
    d.qpos[:5]=[initial[0],initial[1],initial[2],initial[3],initial[3]]
    d.qpos[5:8]=source;d.qpos[8:12]=[np.cos(yaw/2),0,0,np.sin(yaw/2)]
    d.ctrl[:]=[initial[0],initial[1],initial[2],initial[3],initial[3]]
    mj.mj_forward(m,d)
    log=[]; step=0;prev=initial.copy()
    release_end=sum(round(t*240) for t,_ in path[:-1]) # retract ends, 2s settle segment
    for dur,end in path:
        n=round(dur*240)
        for i in range(n):
            # smoothstep interpolation of control commands
            a=(i+1)/n; a=a*a*(3-2*a);u=prev+(end-prev)*a
            d.ctrl[:]=[u[0],u[1],u[2],u[3],u[3]]
            # Delayed unexpected external disturbance during the first half of the settle segment;
            # 50ms force pulse, well after release. No state teleporting.
            d.xfrc_applied[bid,:]=0
            if sc=='delayed_disturbance' and release_end+36<=step<release_end+48:
                d.xfrc_applied[bid,0]=mass*24
            mj.mj_step(m,d);step+=1
            if step%8:continue
            # Refresh kinematics/contact forces at the logged post-integration state.
            mj.mj_forward(m,d)
            pos=d.xpos[bid].copy();rot=d.xmat[bid].reshape(3,3).copy()
            force=collections.defaultdict(float)
            for j in range(d.ncon):
                c=d.contact[j]
                if int(c.geom1)==cube or int(c.geom2)==cube:
                    g=int(c.geom2 if int(c.geom1)==cube else c.geom1)
                    f=np.zeros(6);mj.mj_contactForce(m,d,j,f)
                    force[g]+=max(0,float(f[0]))
            corners=CORNERS@rot.T+pos
            footprint=bool((np.abs(corners[:,:2]-TARGET[:2])<=HALF+0.0005).all())
            log.append(dict(time=step/240,cmd_gap=.082-2*u[3],gap=.082-float(d.qpos[3]+d.qpos[4]),
                            objx=pos[0],objy=pos[1],objz=pos[2],vx=d.qvel[5],vy=d.qvel[6],vz=d.qvel[7],
                            speed=float(np.linalg.norm(d.qvel[5:8])),left_force=force[left],right_force=force[right],
                            support_force=force[platform],floor_force=force[floor],footprint=int(footprint),
                            hx=d.qpos[0],hy=d.qpos[1],hz=d.qpos[2]))
        prev=end.copy()
    return log,dict(mass=mass,friction=fric,yaw=yaw,source=source.tolist())

def assess(log):
    a={k:np.asarray([r[k] for r in log]) for k in log[0]}
    n=len(log); end=n-N_FINAL
    if end<1:raise ValueError('no complete outcome window')
    # Causal primary detector; only past and current samples.
    obj=np.c_[a['objx'],a['objy'],a['objz']]
    closed=after_seen(a['gap']<=.055)
    cmd_close=after_seen(a['cmd_gap']<=.055)
    reopen=closed&(a['gap']>=.068)
    command=cmd_close&(a['cmd_gap']>=.068)
    open_ix=first_run(reopen[:end],1)
    geom=(np.linalg.norm(obj[:,:2]-TARGET[:2],axis=1)<=.030)&(np.abs(obj[:,2]-TARGET[2])<=.015)
    stable=geom&(a['speed']<=.05)
    true_lift=(a['left_force']>.03)&(a['right_force']>.03)&(obj[:,2]>.09)
    supported=(a['support_force']>.02)&(a['floor_force']<.01)
    clear=(a['left_force']<.01)&(a['right_force']<.01)
    contact=after_seen(true_lift)&clear&supported&geom
    triggers={'command_open':first_run(command[:end],1),'measured_open':open_ix,
              'wait8':open_ix+8 if open_ix is not None and open_ix+8<end else None,
              'pose_only':first_run(geom[:end],1),
              'release_pose5':first_run((geom&reopen)[:end],5),
              'release_stable5':first_run((stable&reopen)[:end],5),
              'contact5':first_run(contact[:end],5)}
    # held-out physical adjudication from future contact and actual footprint, not detector thresholds.
    tail=slice(end,None)
    has_lift=bool(true_lift[:end].any())
    target_support=bool(supported[tail].all())
    no_finger=bool(clear[tail].all())
    in_footprint=bool(a['footprint'][tail].all())
    actual=has_lift and target_support and no_finger and in_footprint
    return dict(actual='pass' if actual else 'fail',lifted=has_lift,target_support=target_support,no_finger=no_finger,
                in_footprint=in_footprint,first_lift=first_run(true_lift[:end],1),frames=n,decision_cutoff=end-1,
                end_position=obj[-1].tolist(),min_tail_support_force=float(a['support_force'][tail].min()),
                triggers=triggers)

def main():
    p=argparse.ArgumentParser();p.add_argument('--dev',action='store_true');p.add_argument('--out',type=Path,default=ROOT/'results');a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    seeds=[1] if a.dev else list(range(100,120));results=[];start=time.monotonic()
    for seed in seeds:
        for sc in SCENARIOS:
            trace,params=rollout(seed,sc);res=assess(trace);results.append(dict(seed=seed,scenario=sc,params=params,**res))
            # Save all traces: 140 x ~240 samples, small CSV gzip, for independent verification.
            if a.dev or seed==seeds[0]:
                print(seed,sc,res,flush=True)
            import gzip
            with gzip.open(a.out/f'trace_{seed}_{sc}.csv.gz','wt',newline='') as f:
                w=csv.DictWriter(f,list(trace[0]));w.writeheader();w.writerows(trace)
    (a.out/'episodes.json').write_text(json.dumps(results,indent=2)+'\n')
    summary={'simulator':mj.__version__,'episodes':len(results),'seconds':round(time.monotonic()-start,3),'rules':{},'scenarios':{}}
    for rule in RULES:
        c=collections.Counter()
        for e in results:
            t=e['triggers'][rule];c[e['actual']+('_approve' if t is not None else '_abstain')]+=1
        summary['rules'][rule]=dict(c)
    for sc in SCENARIOS:
        es=[e for e in results if e['scenario']==sc];summary['scenarios'][sc]={'actual':dict(collections.Counter(e['actual'] for e in es)), 'rules':{rule:dict(collections.Counter(e['actual']+('_approve' if e['triggers'][rule] is not None else '_abstain') for e in es)) for rule in RULES}}
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary['rules']),flush=True)
if __name__=='__main__':main()
