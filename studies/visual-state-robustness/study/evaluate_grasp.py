"""Audit source-annotated fingertip events vs source-reviewed final outcomes.
The case-control slice cannot estimate field performance; no visual/height ground truth.
"""
import json,pathlib,re,csv
root=pathlib.Path('visual-robustness');inp=root/'input'
ids=[93,94,95,96,97,98,99,100,101,102,105,106]
labels=json.loads((inp/'sotac-episode_annotations.json').read_text())['episodes']
rows=[]
for i in ids:
 label=labels[str(i)]
 row={'episode_index':i,'split':'dev' if i in [93,94] else 'held','publisher_result':label['result'],'publisher_attempts':label['attempts']}
 p=inp/f'sotac-episode_{i:06d}.json'
 if not p.exists():
  row['annotation_available']=False;rows.append(row);continue
 a=json.loads(p.read_text());assert a['episode_index']==i and label['reviewed']
 ev=[]
 for at in a['atoms']:
  m=re.match(r'\[auto:(\w+)\] (\w+) f([01])\b',at['content'])
  if m:ev.append((float(at['timestamp']),m[2],int(m[3]),m[1]))
 ev.sort()
 def first(evtype):return next((t for t,k,f,c in ev if k==evtype),None)
 # Dual annotations are within 200ms of each other; this is NOT verification of simultaneous force or sustained stability.
 def pair(evtype):
  l=[(t,f) for t,k,f,c in ev if k==evtype]
  return min((max(t,s) for t,f in l for s,g in l if f!=g and abs(t-s)<=.2),default=None)
 stable=first('grasp_stable');dual=pair('grasp_stable')
 row.update(annotation_available=True,first_contact_s=first('contact_onset'),dual_contact_s=pair('contact_onset'),first_stable_s=stable,dual_stable_s=dual,first_slip_s=first('slip'),first_drop_s=first('drop'),first_release_s=first('release'),later_slip_or_drop=any(t>stable and k in ('slip','drop') for t,k,f,c in ev) if stable is not None else None,later_slip_or_drop_after_dual=any(t>dual and k in ('slip','drop') for t,k,f,c in ev) if dual is not None else None,event_count=len(ev))
 rows.append(row)
fields=list(dict.fromkeys(k for row in rows for k in row))
with (root/'results/grasp_audit.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
counts={}
for result in ('success','incomplete'):
 rr=[r for r in rows if r['split']=='held' and (r['publisher_result']=='success')==(result=='success')]
 av=[r for r in rr if r['annotation_available']]
 counts[result]={'planned':len(rr),'available':len(av),'any_contact':sum(r['first_contact_s'] is not None for r in av),'dual_contact':sum(r['dual_contact_s'] is not None for r in av),'any_stable':sum(r['first_stable_s'] is not None for r in av),'dual_stable':sum(r['dual_stable_s'] is not None for r in av),'later_slip_drop_after_stable':sum(r['later_slip_or_drop'] is True for r in av),'later_slip_drop_after_dual':sum(r['later_slip_or_drop_after_dual'] is True for r in av)}
(root/'results/grasp_audit.json').write_text(json.dumps({'reference':'Publisher reviewed outcome; not independent task ground truth','event_reference':'Source-provided auto-tagged fingertip annotations, reviewed annotations; not rerun raw force detector','slice':'Case-control red cup task; not population rate','pairing_seconds':.2,'counts':counts,'records':rows},indent=2)+'\n')
print(json.dumps(counts,indent=2));print(*rows,sep='\n')
