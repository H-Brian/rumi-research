"""Exploratory diagnostic of calibration rejection; no threshold changes."""
import pathlib,json,collections
import numpy as np,cv2
import vision
from fixture import ALL,ORIGINAL
def reason(o,board):
 pairs=[(vision.corners_world(board[int(i)],.064),np.array(y)) for i,y in o['ids'].items() if int(i) in board]
 if len(pairs)<2:return 'too_few'
 wo=np.concatenate([p[0] for p in pairs]);px=np.concatenate([p[1] for p in pairs])
 ok,rv,tv=cv2.solvePnP(wo,px,vision.K,vision.DIST,flags=cv2.SOLVEPNP_SQPNP)
 if not ok:return 'solve_failed'
 rv,tv=cv2.solvePnPRefineLM(wo,px,vision.K,vision.DIST,rv,tv)
 err=np.sqrt(np.mean(np.sum((cv2.projectPoints(wo,rv,tv,vision.K,vision.DIST)[0].reshape(-1,2)-px)**2,axis=1)))
 center=-cv2.Rodrigues(rv)[0].T@tv.ravel()
 if err>1.5:return 'reprojection'
 if not(-1.3<center[1]<-.35 and .15<center[2]<.85):return 'camera_range'
 return 'ok'
result={}
for engine in ('bullet','mujoco'):
 c=collections.Counter();cfg=collections.Counter()
 for f in sorted(pathlib.Path('fixture-calibration/rendered/fresh',engine).glob('*.json')):
  a=json.loads(f.read_text())
  for o in a['expanded']:
   x=reason(o,ORIGINAL);y=reason(o,ALL);c[x,y]+=1
   if x=='ok' and y!='ok':cfg[a['summary']['config'],y]+=1
 result[engine]={'paired_reason_counts':{'|'.join(k):v for k,v in c.items()},'lost_by_config_reason':{'|'.join(k):v for k,v in cfg.items()}}
pathlib.Path('fixture-calibration/results/fresh_rejections.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
