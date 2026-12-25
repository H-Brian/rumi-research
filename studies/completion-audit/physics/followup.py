"""Exploratory revocation and pose-calibration stress tests using fixed traces."""
import csv,gzip,json,pathlib,collections
import numpy as np
from simulate import first_run,after_seen,TARGET
ROOT=pathlib.Path(__file__).parent
r=json.loads((ROOT/'results/episodes.json').read_text())
counts=collections.defaultdict(collections.Counter)
revoked=collections.defaultdict(collections.Counter)
sensitivity=collections.defaultdict(collections.Counter)
per=[]
for e in r:
 p=ROOT/'results'/f'trace_{e["seed"]}_{e["scenario"]}.csv.gz'
 with gzip.open(p,'rt') as f:
  rows=list(csv.DictReader(f))
 a={k:np.array([float(x[k]) for x in rows]) for k in rows[0]}
 cutoff=e['decision_cutoff']+1
 obj=np.c_[a['objx'],a['objy'],a['objz']][:cutoff]
 gap=a['gap'][:cutoff];speed=a['speed'][:cutoff]
 reopen=after_seen(gap<=.055)&(gap>=.068)
 geom=(np.linalg.norm(obj[:,:2]-TARGET[:2],axis=1)<=.03)&(np.abs(obj[:,2]-TARGET[2])<=.015)
 mask=geom&reopen
 t=first_run(mask,5);assert t==e['triggers']['release_pose5']
 # Report revocation if five invalid samples occur after first approval.
 rev=None if t is None else first_run(~mask[t+1:],5)
 rev=t+1+rev if rev is not None else None
 active=bool(mask[-5:].all())
 counts['active_at_cutoff'][e['actual']+('_approve' if active else '_abstain')]+=1
 if t is not None:
  revoked[e['actual']][('revoked' if rev is not None else 'not_revoked')]+=1
 # Illustrative threshold stress: constant 5mm or 10mm offset, both horizontal axes.
 for bias_mm in [-10,-5,0,5,10]:
  for axis in [0,1]:
   pos=obj.copy();pos[:,axis]+=bias_mm/1000
   gg=(np.linalg.norm(pos[:,:2]-TARGET[:2],axis=1)<=.03)&(np.abs(pos[:,2]-TARGET[2])<=.015)
   pred=first_run(gg&reopen,5) is not None
   sensitivity[f'{bias_mm:+d}mm_{"xy"[axis]}'][e['actual']+('_approve' if pred else '_abstain')]+=1
 per.append(dict(seed=e['seed'],scenario=e['scenario'],outcome=e['actual'],first_approval=t,first_revocation=rev,active_at_cutoff=active))
out={'comment':'Post hoc; status at fixed decision cutoff knows planned timing, not future outcomes. Five invalid samples revoke a prior provisional status. Bias shifts only detector input; outcome unchanged.',
     'counts':{k:dict(v) for k,v in counts.items()},'revocations':{k:dict(v) for k,v in revoked.items()},'sensitivity':{k:dict(v) for k,v in sensitivity.items()},'per_episode':per}
(ROOT/'results/followup.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='per_episode'},indent=1))
