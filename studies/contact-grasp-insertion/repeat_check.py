import csv,pathlib,collections,math
p=pathlib.Path(__file__).parent
a=list(csv.DictReader((p/'results/Jolt-240.csv').open()))
b=list(csv.DictReader((p/'rerun/Jolt-240.csv').open()))
assert len(a)==len(b)==9664 and all((x['id'],x['t'])==(y['id'],y['t']) for x,y in zip(a,b))
numeric=[k for k in a[0] if k not in ['id','t','left','right']]
different=[(x,y) for x,y in zip(a,b) if x!=y]
numeric_diffs={k:max(abs(float(x[k])-float(y[k])) for x,y in zip(a,b)) for k in numeric}
flags={k:sum(x[k]!=y[k] for x,y in zip(a,b)) for k in ['left','right']}
def final_map(data):
 d=collections.defaultdict(list)
 for r in data:
  if float(r['t'])>=7.25:d[int(r['id'])].append(r)
 return {i:all(float(v['z'])<.075 and math.hypot(float(v['x']),float(v['y'])-.16)<.07 and float(v['speed'])<.03 and v['left']=='0' and v['right']=='0' for v in rr) for i,rr in d.items()}
fa,fb=final_map(a),final_map(b)
print('Jolt 240 Hz repeat:',len(a),'rows,',len(different),'nonidentical; numeric maxima:',numeric_diffs)
print('Native contact flag differences:',flags,'rows with any flag change:',sum(any(x[k]!=y[k] for k in flags) for x,y in zip(a,b)))
print('Changed cases with contact flags:',len(set(x['id'] for x,y in different)),'final placed outcome changes:',sum(fa[i]!=fb[i] for i in fa))
print('Contact flag differences in lift window',sum(any(x[k]!=y[k] for k in flags) for x,y in zip(a,b) if 2.55<=float(x['t'])<=2.85))
assert all(v==0 for v in numeric_diffs.values()) and fa==fb
