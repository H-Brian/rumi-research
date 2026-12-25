"""Check reopening-only baselines against publisher labels. No object pose in this dataset."""
import collections,csv,json,pathlib,hashlib
import numpy as np,pyarrow.parquet as pq
ROOT=pathlib.Path(__file__).parent; p=ROOT/'exylos'
a=json.loads((p/'annotations.json').read_text())['episodes']
def trigger(v):
 v=v[:,7]+v[:,8]
 c=np.maximum.accumulate(v<=.055)
 hits=np.flatnonzero(c&(v>=.068))
 return int(hits[0]) if len(hits) else None
records=[];c=collections.defaultdict(collections.Counter);frames=0
manifest={}
for record in a:
 eid=record['episode_id'];f=p/'data/chunk-000'/f'{eid}.parquet';manifest[str(f.relative_to(p))]=hashlib.sha256(f.read_bytes()).hexdigest()
 t=pq.read_table(f,columns=['observation.state','action','frame_index','timestamp','next.done','next.success'])
 x=np.asarray(t['observation.state'].to_pylist(),dtype=float);u=np.asarray(t['action'].to_pylist(),dtype=float)
 y=np.asarray(t['next.success'].to_pylist(),bool);d=np.asarray(t['next.done'].to_pylist(),bool)
 assert len(x)==len(y) and x.shape[1]==9 and np.isfinite(x).all()
 assert np.array_equal(np.arange(len(x)),np.asarray(t['frame_index'].to_pylist()))
 assert (x[:,7:]>=-1e-5).all() and (x[:,7:]<=.041).all()
 frames+=len(x)
 aopen,sopen=trigger(u),trigger(x);truth=bool(record['success'])
 # Reserve the last 30 frames only for observation, no claim of independent label.
 rec=dict(id=eid,success=truth,reason=record['failure_reason'],frames=len(x),action_open=aopen,state_open=sopen,
          state_wait8=sopen+8 if sopen is not None and sopen+8<len(x) else None,
          end_success=bool(y[-1]),any_success=bool(y.any()),done_count=int(d.sum()),
          publisher_place_phases=[dict(range=ph['frame_range'],quality=ph.get('execution_quality'),alignment=ph.get('task_alignment')) for ph in record['phase_annotations'] if ph['phase']=='place'],
          action_shift_identical_rows=int((u[:-1]==x[1:]).all(axis=1).sum()),shift_rows=len(x)-1)
 records.append(rec)
 for k in ['action_open','state_open','state_wait8']:
  c[k][('pass' if truth else 'fail')+('_approve' if rec[k] is not None else '_abstain')]+=1
c['annotation_vs_terminal']['agree']=sum(r['success']==r['end_success'] for r in records)
res={'revision':'c28315b295edc0cc2a61bf1b39b72eed4a88a849','frames':frames,'episodes':len(records),'counts':{k:dict(v) for k,v in c.items()},'records':records,'manifest':manifest,
     'action_shift_exact_rows':sum(r['action_shift_identical_rows'] for r in records),'shift_rows':sum(r['shift_rows'] for r in records)}
(ROOT/'results/external_state.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps({k:v for k,v in res.items() if k not in ['records','manifest']},indent=1))
