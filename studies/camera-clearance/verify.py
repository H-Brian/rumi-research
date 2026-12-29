"""Offline audit for the released archive. Standard Python only, no downloads."""
from pathlib import Path
from hashlib import sha256
import csv, json, base64

root=Path(__file__).resolve().parent
v=root/'vision'
def table(name):
    with (v/name).open(encoding='utf-8') as src:return list(csv.DictReader(src))
def audit():
    if not __debug__:raise RuntimeError("Run without -O to enable checks.")
    for line in (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        digest,path=line.split('  ',1)
        assert sha256((root/path).read_bytes()).hexdigest()==digest,path
    state=table('../sprint/states.csv')+table('../sprint/holdout_states.csv')
    prior={int(r['uid']) for r in state if r['published_rule']=='1'}
    c={int(r['uid']):r for r in table('cases.csv')}
    transfer={u for u in c if u<1000}
    exact={u for u,r in c.items() if float(r['thickness_mm'])==32}
    grid=set(c)-transfer-exact
    assert prior<=transfer and (len(state),len(prior),len(transfer),len(grid),len(exact))==(686,107,201,165,15)
    results={}
    for engine,names in {'mj':['mj_results.csv'],'bt':['bullet.csv','bullet_half.csv']}.items():
        for name in names:
            for row in table(name):
                key=engine,float(row['step_ms']),int(row['height_mm']),int(row['uid'])
                assert key not in results
                assert float(row['peak_overlap_mm'])<=1 and float(row['max_drive_N'])<=2.000001
                assert (row['result']=='passed')==(row['passed']=='1')
                results[key]=row
    assert len(results)==3048
    def winners(engine,dt,h,ids):
        return {u for u in ids if results[engine,dt,h,u]['passed']=='1'}
    low=winners('mj',1,32,transfer)
    thinner={u for u in grid if float(c[u]['thickness_mm'])<32}
    assert (len(low),len(prior&low),len(thinner))==(66,3,105)
    stable=prior.copy()
    for dt in [1,.5]:
        both=[]
        for e in ['mj','bt']:
            assert winners(e,dt,32,transfer)==low
            assert winners(e,dt,32,grid)==thinner
            assert winners(e,dt,32,exact)==(exact if e=='bt' else set())
            assert all(results[e,dt,70,u]['crossed']=='1' for u in c)
            a=winners(e,dt,70,prior)
            stable&=a
            both.append(a)
        a,b=both
        assert (len(a),len(b),len(a&b),len(a^b))=={1:(68,72,56,28),.5:(74,60,48,38)}[dt]
    assert len(stable)==32
    observations=table('observations.csv')
    assert len(observations)==3048
    index={(int(x['uid']),int(x['width']),float(x['pitch']),x['fault']):x for x in observations}
    assert len(index)==len(observations)
    for u in c:
        for fault in ['marker','gray']:assert index[u,320,0,fault]['choice']=='Unknown'
    for w in [320,640]:
        for pitch in [-.5,0,.5]:
            assert {u for u in transfer if index[u,w,pitch,'none']['choice']=='Try'}==low
    for pitch in [-.5,0,.5]:
        hits=[]
        for rule in ('fixed','choice'):
            tries={u for u in grid if index[u,320,pitch,'none'][rule]=='Try'}
            hits.extend([len(tries&thinner),len(tries-thinner),len(thinner-tries)])
        assert hits=={-.5:[15,0,90,60,0,45],0:[73,0,32,73,0,32],.5:[105,44,0,99,0,6]}[pitch]
    selected={u for u in grid if index[u,320,.5,'none']['choice']=='Try'}
    assert sum(float(c[u]['thickness_mm'])>30 for u in selected)==39
    assert sum(index[u,640,.5,'none']['choice']=='Try' for u in grid)==45
    if not (v/'Nightbench-Camera-Replay.html').exists():
        print("Checked source hashes, 3,048 scored pushes, 3,048 image records and main findings. For the replay check, use the offline package or generate the viewer.")
        return
    html=(v/'Nightbench-Camera-Replay.html').read_text(encoding='utf-8')
    demo=json.loads(html.split('id="data" type="application/json">')[1].split('</script>')[0])
    assert len(demo['cases'])==6
    for case in demo['cases']:
        u=case['uid']
        checks={r['sha256']:r for r in observations if int(r['uid'])==u}
        assert len(case['views'])==8
        for view in case['views']:
            frame=base64.b64decode(view['img'].split(',')[1])
            actual=checks[sha256(frame).hexdigest()]
            assert all(actual[k]==view[k] for k in ('fixed','choice','ruler'))
        for h,label in [(32,'low'),(70,'high')]:
            for dt,speed in [(1,'base'),(.5,'fine')]:
                for e in ['mj','bt']:
                    replay=case[label][speed][e];ref=results[e,dt,h,u]
                    assert replay['ok']==(ref['passed']=='1')
                    assert len(replay['frames'])==183 and replay['frames'][-1][0]==4.55
                    assert abs(min(p[0] for p in replay['frames'][-1][2])-float(ref['final_trailing_mm']))<.011
    print("Verified checksums, 3,048 pushes, 3,048 images and key comparisons. All 48 displayed image and replay examples match the data.")
if __name__=='__main__':audit()
