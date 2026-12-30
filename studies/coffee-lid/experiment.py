"""Paired no-motion and withdrawal checks on the same exact rollout state."""
from pathlib import Path
import numpy as np
from types import SimpleNamespace
import argparse,json,time,hashlib,zlib,base64
from PIL import Image
from motion import run_path
from scene import make,replay,watch,image,cams,site
from collect import state

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,allow_nan=False).encode()).hexdigest()
def see(e,src,folder,tag,save):
    from verify_lid import run as verify,_world
    machine=src['machine'];h=machine['holder_center'];rim=machine['rim_z']
    frames=[];stats={};heights=[]
    for cam in cams:
        f,seg=image(e,cam)
        frames.append(f)
        rgb=f['rgb'].astype('int32');w=_world(f)
        z=w[:,:,2]-rim
        gray=(np.abs(rgb[:,:,0]-rgb[:,:,1])<14)&(np.abs(rgb[:,:,1]-rgb[:,:,2])<14)&(rgb[:,:,0]>95)
        near=np.hypot(w[:,:,0]-h['x'],w[:,:,1]-h['y'])<.12
        selected=gray&near&(z>.014)&(z<.14)
        heights.append(z[selected]*1000)
        stats[cam]={'gripper':int(seg.sum()),'in_filter':int((seg&selected).sum()),'chosen':int(selected.sum()),
                    'rgb_sha256':hashlib.sha256(f['rgb'].tobytes()).hexdigest(),'depth_sha256':hashlib.sha256(f['depth'].tobytes()).hexdigest()}
        if save:
            Image.fromarray(f['rgb']).save(folder/(tag+'-'+cam+'.png'),compress_level=2)
    values=np.concatenate(heights)
    assert len(values)>0
    try:
        result=verify(SimpleNamespace(tool=lambda _:dict(cameras=frames)),h,rim)
        assert result['n_lid']==len(values)
        assert abs(result['lid_top_above_rim_m']*1000-np.percentile(values,95))<1e-7
        reading=result['lid_top_above_rim_m']*1000
        route=result['route']
    except RuntimeError as cause:
        if len(values)>=30:raise
        reading=None;route='unknown'
    # All selected heights in mm, as float64 little-endian, for independent percentile verification.
    raw=base64.b64encode(zlib.compress(values.astype('<f8').tobytes(),2)).decode()
    return dict(views=stats,mm=reading,route=route,truth=watch(e),heights=raw)

def sample(e,src,folder,arm,save):
    replay(e,src)
    begin=watch(e)
    audit=dict(start_hash=digest(state(e)),start=begin,samples=[],looks={})
    if arm=='wait':
        audit['looks']['now']=see(e,src,folder,'now',save)
    for i,a,w in run_path(e,arm):
        audit['samples'].append(dict(action=a.tolist(),**w))
        if i==20:
            audit['looks']['early']=see(e,src,folder,arm+'-early',save)
    audit['looks']['final']=see(e,src,folder,arm+'-final',save)
    audit['terminal_hash']=digest(state(e))
    j=e.sim.model.joint_name2id('coffee_machine_lid_main_joint0')
    addr=e.sim.model._model.jnt_dofadr[j]
    for deg in [14,16,20,30,120]:
        e.sim.data.qpos[e.hinge_qpos_addr]=np.deg2rad(deg)
        e.sim.data.qvel[addr]=0.
        e.sim.forward()
        audit['looks'][str(deg)]=see(e,src,folder,arm+'-'+str(deg),save)
    return audit

def run(repo,folder,seeds):
    e=make(repo)
    try:
        for s in seeds:
            srcfile=folder/'starts'/f'{s}.json'
            while not srcfile.exists(): time.sleep(2)
            src=json.loads(srcfile.read_bytes())
            dest=folder/'records'/str(s)
            dest.mkdir(parents=True,exist_ok=True)
            f=dest/'pair.json'
            if f.exists():continue
            tic=time.monotonic()
            row=dict(seed=s,original=src['verification'],eligible=bool(src['success'] and src['verification'] and src['end']['clear']))
            if row['eligible']:
                for arm in ['wait','move']:
                    row[arm]=sample(e,src,dest,arm,s in (7100035,7100000))
                    print(s,arm,round(time.monotonic()-tic,2),'s',[(k,r['route'],round(r['mm'] or 0,2)) for k,r in row[arm]['looks'].items()])
                assert row['wait']['start_hash']==row['move']['start_hash']==digest(src['state'])
            row['seconds']=round(time.monotonic()-tic,3)
            p=f.with_suffix('.tmp');p.write_text(json.dumps(row,allow_nan=False)+'\n');p.rename(f)
            print('done',s,row['eligible'],row['seconds'],flush=True)
    finally:e.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('folder',type=Path)
    p.add_argument('seeds',nargs='+',type=int)
    args=p.parse_args();run(args.repo,args.folder,args.seeds)
