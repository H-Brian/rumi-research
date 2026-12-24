"""Recount the saved predictions without model inference or downloads."""
import csv,json,math
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def loadp(path):
    with open(ROOT/path,newline='') as f:return list(csv.DictReader(f))
def recount(rows,name):
    values=[(int(x['y']), float(x[name])>=.5) for x in rows]
    tp=sum(y and p for y,p in values); tn=sum(not y and not p for y,p in values)
    fp=sum(not y and p for y,p in values);fn=sum(y and not p for y,p in values)
    return dict(n=len(values),tp=tp,tn=tn,fp=fp,fn=fn,accuracy=(tp+tn)/len(values))
def check(rows,results):
    for k,v in results.items():
        c=recount(rows,k)
        for metric,x in c.items():assert math.isclose(v[metric],x), (k,metric,v[metric],x)
    assert len({r['episode_index'] for r in rows})==len(rows)
    # The fold key is policy_type; all episodes of the held-out family are absent in training.
    for p in {r['policy_type'] for r in rows}:
        train={r['group'] for r in rows if r['policy_type']!=p}; test={r['group'] for r in rows if r['policy_type']==p}
        assert train.isdisjoint(test)
m=json.load(open(ROOT/'metadata_results.json'))
for key,scope in [('focus','primary_two_tasks'),('all','secondary_all_tasks'),('strict','secondary_strict_all')]:
    rows=loadp('meta_'+key+'_predictions.csv');check(rows,m[scope]['overall'])
    print(key,len(rows),recount(rows,'duration'))
vpath=ROOT/'visual_results.json'
if vpath.exists():
    v=json.load(open(vpath));r=loadp('visual_predictions.csv');check(r,v['overall'])
    decoded=loadp('decode_manifest.csv')
    assert len(decoded)==84 and len([x for x in decoded if x['status']=='ok'])==len(r)
    for name in ['endpoint','initial','t2','state_endpoint','endpoint_persistent','any_trigger','persistent_trigger']:
        print(name,recount(r,name))
    # Check each saved online-style trigger against causal predictions in the trace.
    trace=defaultdict(list)
    for x in loadp('causal_trace.csv'):trace[x['episode_index']].append((int(x['frame']),float(x['score'])))
    for x in r:
        t=sorted(trace[x['episode_index']]); assert t[0][0]==0 and all(b[0]-a[0]==4 for a,b in zip(t,t[1:]))
        first=next((a[0]/20 for a in t if a[1]>=.5),-1)
        persist=next((t[i][0]/20 for i in range(2,len(t)) if min(a[1] for a in t[i-2:i+1])>=.5),-1)
        assert math.isclose(first,float(x['first_trigger_s'])) and math.isclose(persist,float(x['first_persistent_s']))
else:
    print('visual phase not yet available')
print('Recount OK')
