"""Aggregate matched comparisons and verify accounting from the episode CSV."""
import csv,json,collections,pathlib,sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'results')
r=json.loads((root/'results.json').read_text())
by=collections.defaultdict(list)
for row in csv.DictReader((root/'episodes.csv').open()):by[row['slice']].append(row)
out={}
for s in r['slices']:
 k=s['key']; rows=by[k]; n=s['counts']['episodes']; assert len(rows)==n
 assert len({i['seed'] for i in rows})==n
 for name,counts in s['rules'].items():
  if '/' in name:assert sum(counts.values())==n,(k,name,counts,n)
 if 'geom5' in s['rules']:
  paired=collections.Counter()
  for i in rows:
   a,b=i['label5_geometry_next5'],i['geom5_geometry_next5']
   if a in ('pass','fail') and b in ('pass','fail'):paired[a+'_'+b]+=1
  out[k]={'matched_label5_vs_geom5_geometry':dict(paired)}
out['overlap_lift_seeds']=len({i['seed'] for i in by['lift_joint']}&{i['seed'] for i in by['lift_ee']})
out['total_episodes']=sum(s['counts']['episodes'] for s in r['slices'])
out['total_frames']=sum(s['counts']['frames'] for s in r['slices'])
(root/'matched.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
