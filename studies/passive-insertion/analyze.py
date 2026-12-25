import csv,json,pathlib,math,itertools
from collections import defaultdict
p=pathlib.Path(__file__).parent
cases=json.loads((p/'cases.json').read_text())
data={}
out=[]
for path in sorted((p/'results').glob('*.csv')):
 if path.stem not in [f'{e}-{h}' for e in ['Bullet','MuJoCo','Jolt'] for h in [240,480]]: continue
 runs=defaultdict(list)
 for r in csv.DictReader(path.open()):
  runs[int(r['id'])].append([float(r[k]) for k in ['t','x','y','z','speed']])
 assert len(runs)==64 and all(len(v)==41 for v in runs.values())
 engine,hz=path.stem.split('-'); hz=int(hz)
 verdict={}
 for i,rr in runs.items():
  end=rr[-6:]
  ok=all(r[3]<.075 and math.hypot(r[1],r[2])<.1 and r[4]<.03 for r in end)
  verdict[i]=ok
  out.append(dict(engine=engine,hz=hz,**cases[i],success=ok,final_z_mm=round(rr[-1][3]*1000,3),final_speed_mm_s=round(rr[-1][4]*1000,3)))
 assert verdict[48] and not verdict[0], (engine,hz,verdict[48],verdict[0])
 data[(engine,hz)]=verdict
print('controls passed')
for k,v in data.items():print(k,sum(v.values()),[sum(v[c['id']] for c in cases if c['width']==w) for w in [.038,.042,.048,.06]])
for hz in [240,480]:
 for a,b in itertools.combinations(['Bullet','MuJoCo','Jolt'],2):
  aa,bb=data[(a,hz)],data[(b,hz)]
  print(hz,a,b,'disagree',sum(aa[i]!=bb[i] for i in aa))
for e in ['Bullet','MuJoCo','Jolt']:
 aa,bb=data[(e,240)],data[(e,480)]
 print(e,'step flips',sum(aa[i]!=bb[i] for i in aa))
with (p/'results'/'outcomes.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
(p/'results'/'outcomes.json').write_text(json.dumps(out,separators=(',',':')))
