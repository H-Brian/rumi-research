"""Reproduce the cross-configuration comparisons, including the excluded run."""
import analyze as a
import math

g=a.run()
s=a.summary(g)
eng=a.engines
core=range(8,136)
def split(group,i):
    return len(set(g[e,'plan'][i]['done'] for e in group))>1
four=[i for i in core if split(eng[:4],i)]
five=[i for i in core if split(eng,i)]
assert (len(four),len(five))==(28,67)
assert s['mainVotes'][0]==4 and s['mainVotes'][5]==57
print('Split among first four:',len(four),'All five:',len(five))
for e in eng:
    data=g[e,'plan']
    assert data[11]['near']==1
    def key(v):
        return tuple(v[f] for f in ['hz','yaw','shift','mu'])
    old={key(v):v['done'] for v in data if v['suite']=='main' and v['width']==44 and v['lower']==1 and v['offset']==3}
    new={key(v):v['done'] for v in data if v['suite']=='fixed' and v['fixed']==2}
    assert len(old)==16 and old.keys()==new.keys()
    print(e,'2 mm gained',sum(new[k]>v for k,v in old.items()),'lost',sum(new[k]<v for k,v in old.items()),'trial 11 done',data[11]['done'])
def controls(name,n):
    rows=[a.parse(r) for r in a.load('drake/'+name+'.csv')]
    assert len(rows)==n and [r['id'] for r in rows]==list(range(n))
    assert all(math.isfinite(v) for r in rows for v in r.values())
    failed=[]
    for r in rows[:8]:
        goal=[(1,1,1),(0,0,0),(1,1,0),(0,0,0)][r['id']%4]
        if (r['lift'],r['carry'],r['done'])!=goal:failed.append(r['id'])
    assert failed==([4] if name=='stiff' else [])
    print(name,'failed controls',failed)
    return rows
stiff=controls('stiff',5)
soft=controls('soft',352)
differences=[i for i in core if soft[i]['done']!=g['drake','plan'][i]['done']]
total=sum(soft[i]['done'] for i in core)
new_splits=sum(i in four or soft[i]['done']!=g['mj','plan'][i]['done'] for i in core)
assert (total,len(differences),new_splits)==(91,32,63)
print('0.5 MPa, placements:',total,'changed:',len(differences),'five-way splits:',new_splits)
