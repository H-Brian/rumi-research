"""Calibrate from only measured corners; use frozen placement score. Evaluate against native states."""
import argparse,pathlib,json,concurrent.futures
import numpy as np,pandas as pd
import vision,retreat_vision as rv
from fixture import ORIGINAL,ALL,CAMERAS
ROOT=pathlib.Path('fixture-calibration')
METHODS=['original','same_image_three','expanded']
SCORES=['online_dwell','wait_05_then_dwell','visual_clearance_dwell']
def xyz(p):return np.array([p['x'],p['y'],p['z']])
def err_mm(a,b):return float(1000*np.linalg.norm(np.asarray(a)-np.asarray(b)))
def task(path):
 a=json.loads(path.read_text());assert len(a['original'])==len(a['expanded'])==len(a['reference'])==76
 s=a['summary'];name=s['config'];case=s['case'];engine=path.parent.name;split=path.parent.parent.name
 _,cam,roll,gain,cast,dynamic=CAMERAS[name]
 result=dict(split=split,renderer=engine,episode=path.stem,config=name,case=case,truth=s['truth'])
 decisions=[];frames=[]
 for method in METHODS:
  board=ALL if method=='expanded' else ORIGINAL
  vision.BOARD={i:vision.corners_world(p,.064) for i,p in board.items()}
  observations=a['original'] if method=='original' else a['expanded'];tracks=[]
  for o,r in zip(observations,a['reference']):
   assert o['t']==r['t']
   cal=vision.calibrate(o['ids']);obj=vision.estimate(o['ids'],cal);g=rv.gripper(o['ids'],cal)
   clear=None if obj is None or g is None else float(g[2]-obj['z'])
   tr=dict(t=o['t'],online=obj,fixed=None,grip_marker=None if g is None else g.tolist(),clearance_z=clear,grasp_command=o['grasp_command'],open_command=o['open_command']);tracks.append(tr)
   # Ground truth is used after estimates have been computed, only to measure errors.
   cp=np.asarray(cam)+([.065,.035,.04] if dynamic=='cam_shift' and o['t']>=3 else np.zeros(3))
   cc=None if cal is None else -cal[0].T@cal[1]
   refobj=np.array([r['x'],r['y'],r['z']]);refgrip=np.array(r['grip'])+[0,-.0385,.066]
   frames.append(dict(**result,board=method,t=o['t'],n_anchors=sum(int(k) in board for k in o['ids']),n_detected=len(o['ids']),cal_ok=cal is not None,obj_ok=obj is not None,grip_ok=g is not None,clear_ok=clear is not None,cam_err_mm=None if cc is None else err_mm(cc,cp),object_err_mm=None if obj is None else err_mm(xyz(obj),refobj),horizontal_err_mm=None if obj is None else err_mm(xyz(obj)[:2],refobj[:2]),height_err_mm=None if obj is None else abs(float(obj['z']-refobj[2]))*1000,grip_err_mm=None if g is None else err_mm(g,refgrip),clearance_err_mm=None if clear is None else abs(float(clear-(refgrip[2]-refobj[2])))*1000,anchor_px_err=None if cal is None else cal[2],anchor_ids=';'.join(str(k) for k in sorted(int(k) for k in o['ids'] if int(k) in board))))
  for scorer in SCORES:
   score=rv.score(tracks,scorer);i=score['first_index']
   decisions.append(dict(**result,board=method,scorer=scorer,first=score['first'],ever=score['ever_confirmed'],final=score['final_confirmed'],revocations=score['revocations'],unknown_frames=score['unknown_frames'],first_released=None if i is None else a['reference'][i]['released'],first_stable=None if i is None else a['reference'][i]['stable']))
 return decisions,frames
def aggregate(decisions,frames):
 d=pd.DataFrame(decisions);f=pd.DataFrame(frames)
 ds=[]
 for (split,engine,board,scorer),x in d.groupby(['split','renderer','board','scorer'],sort=True):
  yes=x.truth;no=~yes
  ds.append(dict(split=split,renderer=engine,board=board,scorer=scorer,n=len(x),true=int(yes.sum()),non_success=int(no.sum()),correct_final=int((yes&x.final).sum()),incorrect_final=int((no&x.final).sum()),ever_incorrect=int((no&x.ever).sum()),revoked_incorrect=int((no&x.ever&~x.final).sum())))
 fs=[]
 for (split,engine,board),x in f.groupby(['split','renderer','board'],sort=True):
  fs.append(dict(split=split,renderer=engine,board=board,n=len(x),mean_anchors=x.n_anchors.mean(),cal_ok=int(x.cal_ok.sum()),obj_ok=int(x.obj_ok.sum()),grip_ok=int(x.grip_ok.sum()),clear_ok=int(x.clear_ok.sum()),cam_err_median_mm=x.cam_err_mm.median(),obj_err_median_mm=x.object_err_mm.median(),horizontal_err_median_mm=x.horizontal_err_mm.median(),height_err_median_mm=x.height_err_mm.median(),clearance_err_median_mm=x.clearance_err_mm.median()))
 pairs=[]
 for (split,engine),x in f.groupby(['split','renderer']):
  for control in ['original','same_image_three']:
   z=x[x.board.isin([control,'expanded'])].pivot(index=['episode','t'],columns='board',values=['cam_err_mm','object_err_mm','horizontal_err_mm','height_err_mm','clearance_err_mm'])
   for metric in ['cam_err_mm','object_err_mm','horizontal_err_mm','height_err_mm','clearance_err_mm']:
    q=z[metric].dropna();pairs.append(dict(split=split,renderer=engine,control=control,metric=metric,n_matched=len(q),control_median_mm=q[control].median(),expanded_median_mm=q.expanded.median(),median_paired_delta_mm=(q.expanded-q[control]).median()))
 switches=[]
 for (split,engine,scorer),x in d.groupby(['split','renderer','scorer']):
  z=x.pivot(index=['episode','truth'],columns='board',values='final')
  for control in ['original','same_image_three']:
   for (episode,truth),row in z.iterrows():
    if row[control]!=row.expanded:switches.append(dict(split=split,renderer=engine,scorer=scorer,control=control,episode=episode,truth=truth,old_final=bool(row[control]),new_final=bool(row.expanded)))
 return d,f,pd.DataFrame(ds),pd.DataFrame(fs),pd.DataFrame(pairs),pd.DataFrame(switches)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--split',choices=['fresh','archived'],required=True);ap.add_argument('--workers',type=int,default=8);args=ap.parse_args()
 files=sorted((ROOT/'rendered'/args.split).rglob('*.json'));expect=200 if args.split=='archived' else 80
 assert len(files)==expect, (len(files),expect)
 decisions=[];frames=[]
 with concurrent.futures.ProcessPoolExecutor(args.workers) as ex:
  for ds,fs in ex.map(task,files):decisions+=ds;frames+=fs
 for label,x in zip(['decisions','frames','summary','pose_summary','matched_errors','switches'],aggregate(decisions,frames)):
  x.to_csv(ROOT/'results'/f'{args.split}_{label}.csv',index=False)
  if label=='summary':print(x[x.scorer=='visual_clearance_dwell'].to_string(index=False))
  if label=='pose_summary':print(x.to_string(index=False))
