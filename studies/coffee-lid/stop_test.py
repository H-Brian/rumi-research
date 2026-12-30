"""Repeat the paired motion with a lower travel limit on the lid throughout the trial."""
from experiment import *
import random

def roll(e,src,out,arm):
    seed=src['seed']
    np.random.seed(seed);random.seed(seed);e.reset()
    assert hashlib.sha256(e.sim.data.qpos.tobytes()).hexdigest()==src['initial_hash']
    j=e.sim.model.joint_name2id('coffee_machine_lid_main_joint0')
    limits=e.sim.model._model.jnt_range[j]
    old=limits.copy()
    assert e.sim.model._model.jnt_limited[j] and old[0]<=0.01
    try:
        limits[0]=np.deg2rad(16)
        angles=[]
        for a in src['actions']:
            e.step(np.array(a,float))
            angles.append(float(np.rad2deg(e.sim.data.qpos[e.hinge_qpos_addr])))
        start=watch(e)
        trial=dict(start_hash=digest(state(e)),start=start,angles=angles,old_limit=old.tolist(),samples=[],looks={})
        save=seed==7100035
        if arm=='wait':trial['looks']['now']=see(e,src,out,'now',save)
        if not start['clear'] or not start['pod'] or start['lid']:
            trial['ineligible']=True
            return trial
        for i,a,w in run_path(e,arm):
            trial['samples'].append(dict(action=a.tolist(),**w))
            if i==20:trial['looks']['early']=see(e,src,out,arm+'-early',save)
        trial['looks']['final']=see(e,src,out,arm+'-final',save)
        return trial
    finally:limits[:]=old

def test(repo,folder,seeds):
    e=make(repo)
    try:
        for s in seeds:
            source=json.loads((folder/'starts'/f'{s}.json').read_bytes())
            out=folder/'stops'/str(s);out.mkdir(parents=True,exist_ok=True)
            dest=out/'stop.json'
            if dest.exists():continue
            report=dict(seed=s,nominal_deg=16)
            for arm in ['wait','move']:
                x=roll(e,source,out,arm);report[arm]=x
                print(s,arm,'start',round(x['start']['lid_deg'],3),'scores',[(k,round(v['truth']['lid_deg'],3),v['route'],round(v['mm'],2)) for k,v in x['looks'].items()],flush=True)
            assert report['wait']['start_hash']==report['move']['start_hash']
            f=dest.with_suffix('.tmp');f.write_text(json.dumps(report,allow_nan=False)+'\n');f.rename(dest)
    finally:e.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('folder',type=Path)
    p.add_argument('seeds',nargs='+',type=int)
    args=p.parse_args();test(args.repo,args.folder,args.seeds)
