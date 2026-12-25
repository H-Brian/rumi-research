"""Exploratory, non-deployable control added after fresh scores: exact configured camera extrinsics.
Does not change any frozen result. Uses detected object and gripper tag corners, no outcome truth.
"""
import json,pathlib,concurrent.futures,argparse
import numpy as np,pandas as pd
import vision,retreat_vision as rv,sim
from fixture import CAMERAS
ROOT=pathlib.Path('fixture-calibration')
def task(path):
 a=json.loads(path.read_text());s=a['summary'];_,cam,roll,gain,cast,dynamic=CAMERAS[s['config']]
 results=[]
 for image in ['original','expanded']:
  tr=[];errors=[]
  for o,ref in zip(a[image],a['reference']):
   c=np.array(cam);r=roll
   if dynamic=='cam_shift' and o['t']>=3:c=c+[.065,.035,.04];r+=7
   xy=sim.xyaxes(c,r);x,y=xy[:3],xy[3:];R=np.stack([x,-y,-np.cross(x,y)]);cal=(R,-R@c,0.,0)
   obj=vision.estimate(o['ids'],cal);g=rv.gripper(o['ids'],cal)
   if obj:errors.append(1000*np.linalg.norm(np.array([obj['x'],obj['y'],obj['z']])-[ref['x'],ref['y'],ref['z']]))
   tr.append(dict(t=o['t'],online=obj,fixed=None,grip_marker=None if g is None else g.tolist(),clearance_z=None if g is None or obj is None else float(g[2]-obj['z']),grasp_command=o['grasp_command'],open_command=o['open_command']))
  z=rv.score(tr,'visual_clearance_dwell')
  results.append(dict(renderer=path.parent.name,episode=path.stem,image=image,truth=s['truth'],ever=z['ever_confirmed'],final=z['final_confirmed'],median_object_error_mm=float(np.median(errors)) if errors else None,object_estimates=len(errors),final_object_y=None if tr[-1]['online'] is None else tr[-1]['online']['y'],final_object_z=None if tr[-1]['online'] is None else tr[-1]['online']['z']))
 return results
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--split',default='fresh');args=ap.parse_args()
 paths=sorted((ROOT/'rendered'/args.split).rglob('*.json'))
 assert len(paths)==(80 if args.split=='fresh' else 200)
 rows=[]
 with concurrent.futures.ProcessPoolExecutor(6) as ex:
  for a in ex.map(task,paths):rows+=a
 d=pd.DataFrame(rows);d.to_csv(ROOT/'results'/f'{args.split}_oracle.csv',index=False)
 for (r,i),x in d.groupby(['renderer','image']):
  print(r,i,'correct',int((x.truth&x.final).sum()),'false',int((~x.truth&x.final).sum()),'ever_false',int((~x.truth&x.ever).sum()))
 print(d[(d.renderer=='bullet')&d.episode.isin(['F2-normal','F2-recovery'])].to_string(index=False))
