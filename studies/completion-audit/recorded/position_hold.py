"""Exploratory independent position-displacement outcome, not the fixed primary outcome."""
import argparse,collections,csv,io,json,pathlib,zipfile
import h5py,numpy as np
from audit import SLICES,extract,RULES
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 rows=collections.defaultdict(list)
 for row in csv.DictReader((a.out/'episodes.csv').open()):rows[row['slice']].append(row)
 result={}
 for task,mode,key,_ in SLICES:
  if task=='PegInsertionSide-v1':continue
  count=collections.defaultdict(collections.Counter)
  with zipfile.ZipFile(a.data/(task+'.zip')) as z,h5py.File(io.BytesIO(z.read(task+'/'+mode+'.h5')),'r') as f:
   for row in rows[key]:
    g=f['traj_'+row['id']];_,geo,_,_,_,_,_,_=extract(g,task)
    name=next(k for k in g['env_states/actors'] if k.startswith('peg') or k=='cube')
    xyz=g['env_states/actors/'+name][1:,:3].astype(float)
    for rule in RULES:
     if not row[rule]:o='no_trigger'
     else:
      t=int(row[rule])
      if t+5>=len(xyz):o='unknown'
      else:o='pass' if geo[t+1:t+6].all() and np.linalg.norm(xyz[t+1:t+6]-xyz[t],axis=1).max()<=.005 else 'fail'
     count[rule][o]+=1
  result[key]={k:dict(v) for k,v in count.items()}
 (a.out/'position_hold.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
