import json,collections,hashlib,pathlib
ROOT=pathlib.Path(__file__).parent
d=json.loads((ROOT/'results/external_state.json').read_text());r=d['records']
v=json.loads((ROOT/'results/external_visual.json').read_text())
out={}
out['reopened_by_reason']={k:dict(collections.Counter('reopened' if x['state_open'] is not None else 'not_reopened' for x in r if x['reason']==k)) for k in sorted({x['reason'] for x in r})}
early=[]
for x in r:
 if not x['success']:continue
 good=[a for a in x['publisher_place_phases'] if a['quality']=='success' and a['alignment']=='correct']
 if good and x['state_open'] is not None:
  first=min(a['range'][0] for a in good)
  early.append(dict(id=x['id'],open=x['state_open'],annotated_place=first,earlier_seconds=(first-x['state_open'])/30))
out['successful_place_timing']=early
out['label_disagreements']=[{k:x[k] for k in ['id','success','end_success','reason','publisher_place_phases']} for x in r if x['success']!=x['end_success']]
out['visual_cross_tab']={str(k):dict(collections.Counter(x['visible_completion'] for x in v if x['label']==k)) for k in [False,True]}
out['input_meta_hashes']={p:hashlib.sha256((ROOT/'exylos'/p).read_bytes()).hexdigest() for p in ['README.md','annotations.json','info.json','episodes.jsonl']}
out['video_hashes']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'external_review').glob('*.mp4'))}
(ROOT/'results/external_summary.json').write_text(json.dumps(out,indent=2)+'\n')
print('external results and hashes saved')
