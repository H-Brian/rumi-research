"""Recount the paired study, validate controls and generate dashboard data (stdlib)."""
from pathlib import Path
import csv,json,math,itertools,hashlib,sys
from collections import Counter
import protocol,followup
P=Path(__file__).resolve().parent
engines=['mj','bullet','jolt','physx','drake']
def load(path):
    with (P/path).open(newline='') as f:
        return list(csv.DictReader(f))
def parse(r):
    return {k:(v if k in ['suite','scenario'] else (float(v) if any(t in v for t in '.eE') else int(v))) for k,v in r.items()}
def run():
    groups={}
    for name,file,suffix,raw in [('plan','cases.csv','out.csv',protocol.cases()),('extra','extra.csv','extra-out.csv',followup.rows())]:
        inputs=[parse(r) for r in load(file)]
        assert inputs==[dict(zip(protocol.INPUT,r)) for r in raw]
        for e in engines:
            outputs=[parse(r) for r in load(e+'/'+suffix)]
            assert len(outputs)==len(inputs),(e,file,len(outputs))
            assert list(outputs[0])==protocol.OUTPUT
            for u,v in zip(inputs,outputs):
                assert v['id']==u['id'] and all(map(math.isfinite,v.values()))
                assert all(v[k] in (0,1) for k in ['lift','carry','near','done'])
                assert v['carry']<=v['lift'] and max(v['near'],v['done'])<=v['carry']
                if u['suite']=='control':assert (v['lift'],v['carry'],v['done'])==[(1,1,1),(0,0,0),(1,1,0),(0,0,0)][v['id']%4]
                if v['done']:assert v['endZ']<=65.001 and math.hypot(v['endX'],v['endY'])<=30.001
                if v['near']:assert v['preZ']<=140.001 and v['preTilt']<=10.001 and math.hypot(v['preX'],v['preY'])<=30.001
                want=protocol.feedback(v['sensed'],0,0,u['loss'])[1] if u['feedback'] else u['fixed']
                assert abs(want-v['applied'])<2e-6,(u,v,want)
            groups[e,name]=[u|v for u,v in zip(inputs,outputs)]
    return groups

def count(rows,key='done',**filters):
    return sum(r[key] for r in rows if all(r[k]==v for k,v in filters.items()))
def paired(rows):
    assert len(rows)%2==0
    pairs=list(zip(rows[::2],rows[1::2]))
    for l,r in pairs:
        assert l['feedback']==0 and r['feedback']==1
        assert all(l[k]==r[k] for k in protocol.INPUT if k not in ['feedback','id'])
        assert abs(l['sensed']-r['sensed'])<.0001
    return dict(n=len(pairs),off=sum(l['done'] for l,r in pairs),on=sum(r['done'] for l,r in pairs),rescued=sum(r['done']>l['done'] for l,r in pairs),lost=sum(r['done']<l['done'] for l,r in pairs))
def summary(g):
    result={}
    for e in engines:
        a=g[e,'plan'];b=g[e,'extra']
        main=a[8:136];fixed=a[136:184];stress=a[184:];angle=b[8:40];play=b[40:]
        for k in range(8):
            assert all(a[k][f]==b[k][f] for f in protocol.OUTPUT)
        for r in angle[::2]+play[:14]:
            match=[v for v in (main if r['suite']=='angle' else stress[:14]) if all(v[f]==r[f] for f in protocol.INPUT[3:])]
            assert len(match)==1 and all(r[f]==match[0][f] for f in protocol.OUTPUT[1:]),(e,r['id'])
        row=dict(lift=count(main,'lift'),carry=count(main,'carry'),near=count(main,'near'),falseNear=count(main,'near',done=0),done=count(main),wide=count(main,width=60),
                 high=count(main,lower=0),low=count(main,lower=1),center=count(main,width=44,offset=0,lower=1),off=count(main,width=44,offset=3,lower=1),highOff=count(main,width=44,offset=3,lower=0),
                 fixed=[count(fixed,fixed=n) for n in (1,2,3)],fixedYaw=[count(fixed,fixed=2,yaw=y) for y in [0,15]],
                 stepChanges=sum(x['done']!=y['done'] for x,y in zip(main[:64],main[64:])),
                 stress={n:paired([x for x in stress if x['scenario']==n]) for n in dict.fromkeys(x['scenario'] for x in stress)},
                 yaw=[paired([x for x in angle if x['yaw']==y]) for y in (0,15)],
                 play=[paired([x for x in play if x['scenario']==n]) for n in ('play0','play25','play50')])
        result[e]=row
    for suite,ids in [('main',range(8,136)),('fixed',range(136,184)),('stress',range(184,352))]:
        result[suite+'Votes']=list(Counter(sum(g[e,'plan'][idx]['done'] for e in engines) for idx in ids)[n] for n in range(6))
    return result
def generate():
    g=run();s=summary(g)
    (P/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
    with (P/'paired.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['engine','grid']+protocol.INPUT+protocol.OUTPUT[1:])
        for (e,grid),rows in g.items():
            for r in rows:w.writerow([e,grid]+[r[k] for k in protocol.INPUT+protocol.OUTPUT[1:]])
    print('Main-grid counts by number of engines completing, zero through five:',s['mainVotes'])
    for e in engines:
        r=s[e]
        print(e, 'main',r['done'],'fixed',r['fixed'],'clean',r['stress']['clean'],'bias3',r['stress']['bias3'])
if __name__=='__main__':generate()
