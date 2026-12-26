import csv
a,b=[list(csv.DictReader(open(p+'.csv'))) for p in ['results','recovery']]
def key(r):return tuple(list(r.values())[:7])
assert len(set(map(key,a)))==len(a)==128 and len(set(map(key,b)))==len(b)==64
assert all(r['carry']==r['lift']=='1' and r['lower']==r['near'] for r in a)
assert all(int(r['done'])==(float(r['endZ'])<65 and float(r['endX'])**2+float(r['endY'])**2<900) for r in a+b)
for h in ['240','480']:
    for l in ['0','1']:
        subset=[r for r in a if r['hz']==h and r['lower']==l]
        off=[r for r in subset if r['width']=='44' and r['offset']=='3']
        assert len(off)==8 and all(int(r['done']) for r in subset if r not in off)
        assert sum(int(r['done']) for r in off)==(0 if int(l) else (5 if h=='240' else 8))
for r in b:
    if r['correction']=='0':
        assert any(key(t)[:6]==key(r)[:6] and t['lower']=='1' and list(t.values())[7:]==list(r.values())[7:] for t in a)
assert [sum(int(r['done']) for r in b if r['correction']==str(i)) for i in range(4)]==[0,15,16,16]
print('Counts and paired baselines verified')
