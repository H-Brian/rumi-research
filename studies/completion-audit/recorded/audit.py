#!/usr/bin/env python3
"""Recorded-trajectory, CPU-only completion audit. No simulation or training."""
import argparse, collections, csv, hashlib, io, json, math, pathlib, time, zipfile
import h5py
import numpy as np

REV='d674485bbffdd533914e52d272fdda34c0515608'
FILES={
 'LiftPegUpright-v1':'f5372f9fdcfa82728b2868613aba7b56d7d27cd26633b00ff06245c144775adf',
 'PickCube-v1':'b2d4afb30fa309755862b98c342e6ee18918253c93f3bbac16ed6670748f26d8',
 'PegInsertionSide-v1':'7d61e4319a0395b220574f1e26ea65bd4ad1406387fb3debfbea96a2ddbb6a9c'}
SLICES=[
 ('LiftPegUpright-v1','rl/trajectory.none.pd_joint_delta_pos.physx_cuda','lift_joint','exploratory'),
 ('LiftPegUpright-v1','rl/trajectory.none.pd_ee_delta_pose.physx_cuda','lift_ee','controller check'),
 ('PickCube-v1','rl/trajectory.none.pd_joint_delta_pos.physx_cuda','cube_joint','task control'),
 ('PickCube-v1','rl/trajectory.none.pd_ee_delta_pose.physx_cuda','cube_ee_pose','controller/task control'),
 ('PickCube-v1','rl/trajectory.none.pd_ee_delta_pos.physx_cuda','cube_ee_pos','controller/task control'),
 ('PickCube-v1','motionplanning/trajectory','cube_mp','planner control'),
 ('PickCube-v1','teleop/trajectory','cube_teleop','teleop control'),
 ('PegInsertionSide-v1','rl/trajectory','insertion_rl','label-only control'),
 ('PegInsertionSide-v1','motionplanning/trajectory','insertion_mp','label-only control')]
HORIZONS=[1,5,10]
RULES=['label1','label5','geom1','geom5','stable5']

def first_run(mask,k):
    mask=np.asarray(mask,bool)
    if len(mask)<k:return None
    indices=np.flatnonzero(np.convolve(mask.astype(int),np.ones(k,dtype=int),'valid')==k)
    return int(indices[0]+k-1) if len(indices) else None
def outcome(mask,t,h):
    if t is None:return 'no_trigger'
    if t+h>=len(mask):return 'unknown'
    return 'pass' if mask[t+1:t+h+1].all() else 'fail'
def rotate(q,axis):
    q=np.asarray(q,dtype=float);q=q/np.linalg.norm(q,axis=1,keepdims=True);v=q[:,1:];w=q[:,:1]
    c=2*np.cross(v,np.broadcast_to(axis,v.shape))
    return axis+w*c+np.cross(v,c)
def extract(g,task):
    y=g['success'][:].astype(bool)
    target=next(k for k in g['env_states/actors'] if k.startswith('peg') or k=='cube')
    obj=g['env_states/actors/'+target][1:].astype(float)
    assert len(obj)==len(y) and obj.shape[1]==13 and np.isfinite(obj).all()
    speed=np.linalg.norm(obj[:,7:10],axis=1)
    ang_speed=np.linalg.norm(obj[:,10:13],axis=1)
    geo=angle=height=source_eval=None
    if task=='LiftPegUpright-v1':
        rx=rotate(obj[:,3:7],np.array([1.,0.,0.])); ry=rotate(obj[:,3:7],np.array([0.,1.,0.]))
        angle=np.arctan2(np.linalg.norm(rx[:,:2],axis=1),np.abs(rx[:,2]))
        height=np.abs(obj[:,2]-.12)<.005
        geo=(angle<.08)&height
        z_euler=np.arctan2(-ry[:,0],rx[:,0])
        source_eval=(np.abs(np.abs(z_euler)-np.pi/2)<.08)&height
    elif task=='PickCube-v1':
        goal=g['env_states/actors/goal_site'][1:,:3].astype(float)
        geo=np.linalg.norm(obj[:,:3]-goal,axis=1)<=.025
    stable=None if geo is None else geo&(speed<=.05)&((ang_speed<=.5) if angle is not None else True)
    return y,geo,stable,speed,ang_speed,angle,height,source_eval

def run_slice(root,task,mode,key,category):
    c=collections.Counter(); stats=collections.defaultdict(collections.Counter)
    paired=collections.defaultdict(collections.Counter); sens=collections.defaultdict(collections.Counter)
    rows=[]; seedset=set()
    with zipfile.ZipFile(root/(task+'.zip')) as z:
        path=task+'/'+mode
        meta=json.loads(z.read(path+'.json'))
        with h5py.File(io.BytesIO(z.read(path+'.h5')),'r') as f:
            for e in meta['episodes']:
                seed=int(e['episode_seed']);eid=int(e['episode_id'])
                if seed in seedset:
                    c['repeat_seed_excluded']+=1;continue
                seedset.add(seed)
                g=f['traj_'+str(eid)]
                y,geo,stable,speed,angular,angle,height,source_eval=extract(g,task)
                n=len(y); first=first_run(y,1); c['episodes']+=1;c['frames']+=n
                c['terminal_label_positive']+=int(y[-1]);c['any_label_positive']+=int(y.any())
                c['meta_terminal_disagreements']+=int(bool(e.get('success',False))!=y[-1])
                if first is not None:c['label_reversed_after_first']+=int((~y[first+1:]).any())
                row=dict(slice=key,id=eid,seed=seed,steps=n,end_label=int(y[-1]),label1=first)
                triggers={'label1':first,'label5':first_run(y,5)}
                targets={'label':y}
                if geo is not None:
                    triggers.update(geom1=first_run(geo,1),geom5=first_run(geo,5),stable5=first_run(stable,5))
                    targets.update(geometry=geo,stable=stable)
                    c['terminal_geometry_positive']+=int(geo[-1])
                    c['terminal_stable_positive']+=int(stable[-1])
                    c['terminal_label_geometry_conflict']+=int(y[-1] and not geo[-1])
                    c['positive_frames_geometry_conflict']+=int((y&~geo).sum())
                    c['positive_frames']+=int(y.sum())
                    row.update(end_geometry=int(geo[-1]),end_stable=int(stable[-1]),end_speed=float(speed[-1]),end_angular=float(angular[-1]))
                    if angle is not None:
                        c['source_euler_label_disagreements']+=int((y!=source_eval).sum())
                        row['end_tilt_deg']=float(np.degrees(angle[-1]))
                        for threshold in [10,15,30]:c['terminal_label_tilt_over_'+str(threshold)]+=int(y[-1] and angle[-1]>np.radians(threshold))
                    for k in [3,5,10]:
                        for v in [.025,.05,.1]:
                            for tol in ([.08,np.radians(10)] if angle is not None else [None]):
                                gm=geo if tol is None else (angle<tol)&height
                                sm=gm&(speed<=v)&((angular<=.5) if angle is not None else True)
                                t=first_run(sm,k); sk=f'k{k}_v{v}_tilt{tol}'
                                sens[sk][outcome(stable,t,5)]+=1
                    # paired comparison: both first-label and rule have 5 observable future frames.
                    for rule,t in triggers.items():
                        for target in ['geometry','stable']:
                            a=outcome(targets[target],first,5);b=outcome(targets[target],t,5)
                            if a in ('pass','fail') and b in ('pass','fail'):
                                paired[f'{rule}/{target}'][a+'_'+b]+=1
                for rule,t in triggers.items():
                    row[rule]=t
                    if t is not None:
                        stats[rule]['triggered']+=1
                        if first is not None:
                            stats[rule]['delay_sum_from_label']+=t-first
                            stats[rule]['delay_n']+=1
                        stats[rule]['trigger_step_sum']+=t
                    else:stats[rule]['no_trigger']+=1
                    for target,mask in targets.items():
                        for h in HORIZONS:
                            o=outcome(mask,t,h)
                            stats[f'{rule}/{target}/{h}'][o]+=1
                            if h==5:row[f'{rule}_{target}_next5']=o
                rows.append(row)
    return dict(task=task,mode=mode,key=key,category=category,commit=meta.get('commit_info',{}),counts=dict(c),rules={k:dict(v) for k,v in stats.items()},paired={k:dict(v) for k,v in paired.items()},sensitivity={k:dict(v) for k,v in sens.items()}),rows

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--data',type=pathlib.Path,required=True);parser.add_argument('--out',type=pathlib.Path,default=pathlib.Path('results'));a=parser.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    for name,expected in FILES.items():
        p=a.data/(name+'.zip')
        assert hashlib.sha256(p.read_bytes()).hexdigest()==expected,f'checksum mismatch: {p}'
    report={'revision':REV,'archive_sha256':FILES,'slices':[]};rows=[]
    for t,m,k,c in SLICES:
        r,rr=run_slice(a.data,t,m,k,c);report['slices'].append(r);rows.extend(rr)
        print(k,r['counts'],flush=True)
    report['runtime_seconds']=round(time.monotonic()-start,3)
    (a.out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (a.out/'episodes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
