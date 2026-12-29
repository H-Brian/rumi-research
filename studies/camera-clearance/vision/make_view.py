"""Render six paired examples, checking replay outputs and every JPEG against the raw tables."""
from pathlib import Path
import json,base64,hashlib,sys,subprocess,os,tempfile
import numpy as np
from prepare import read,home
samples={
    1137:('When the camera tilts','At 320 pixels wide, switch from level to the upward tilt. The fixed line allows this 33 mm disk through. The two markers still flag it. Both simulators stop it at the roof.'),
    1082:('A push worth keeping','Both engines can push this 31 mm disk through. The level camera skips it. At 320 pixels wide and tilted up, it just passes the marker test. The actual clearance is only 1 mm.'),
    1112:('Exactly 32 mm','The disk and the opening are the same height. Bullet lets the disk through and MuJoCo stops it. Halving the time step leaves the disagreement intact.'),
    487:('A flat landing','The hand left this disk flat on its opposite face. The original placement counted as a success. Both engines also finish the push through either opening.'),
    467:('Crossed, then drifted','Switch to the 70 mm roof. The disk clears it in both simulations. In MuJoCo it leaves the lane. In Bullet it stays just inside. The 32 mm camera check cannot predict this.'),
    462:('A close call on settling','Select 70 mm and switch the simulation step from 1 to 0.5 ms. Bullet’s peak speed in the final quarter second rises from 14.1 to 20.7 mm/s, just over the 20 mm/s limit.'),
}
def check(output,ref):
    for key in ['passed','result','crossed','settled','final_trailing_mm','max_hold_mm_s','max_side_mm','max_drive_N','peak_overlap_mm']:
        assert str(output[key])==ref[key],(key,output[key],ref[key])
def export_bullet(tmp):
    import bullet_station as b
    for dt,suffix in [(.001,''),(.0005,'_half')]:
        refs={(int(a['uid']),int(a['height_mm'])):a for a in read(home/('bullet'+suffix+'.csv'))}
        for r in b.read_cases():
            uid=int(r['uid'])
            if uid not in samples:continue
            for h in [32,70]:
                result,trace=b.run(r,h,dt,save=True)
                check(result,refs[uid,h])
                np.savez(tmp/f'{uid}-{h}{suffix}.npz',**trace)
def frames(r,tr):
    from scipy.spatial import ConvexHull
    import camera
    out=[]
    v=camera.mesh(float(r['thickness_mm']))[0]
    points=tr['centers'][:,None,:]*1000+v@tr['rot'].transpose(0,2,1)
    assert np.allclose(tr['t'],np.arange(911)*.005,atol=1e-8)
    assert np.abs(points[:,:,1]).max()<180
    assert np.max(np.abs(points[:,:,0].min(axis=1)-1000*tr['tail']))<1e-5
    for i in range(0,len(points),5):
        xy=points[i,:,:2]
        contour=np.round(xy[ConvexHull(xy).vertices],2).tolist()
        out.append([round(float(tr['t'][i]),3),round(1000*float(tr['blade'][i]),2),contour])
    return out
def status(ref,fr):
    details={'passed':'settled inside the lane','stopped_at_slot':'stopped at the opening',
             'unsettled':f"still moving at up to {float(ref['max_hold_mm_s']):.1f} mm/s",
             'outside_lane':f"left the lane by {float(ref['max_side_mm'])-120:.1f} mm"}
    return dict(ok=bool(int(ref['passed'])),why=details[ref['result']],frames=fr)
def inputs():
    import camera
    views={}
    for r in read(home/'observations.csv'):
        uid=int(r['uid'])
        if uid in samples:views[uid,int(r['width']),float(r['pitch']),r['fault']]=r
    def make(row):
        settings=[(w,p,'none') for w in (320,640) for p in (.5,0.,-.5)]+[(320,0.,f) for f in ('marker','gray')]
        out=[]
        for w,p,f in settings:
            jpg=camera.render(row,w,p,f)
            ref=views[int(row['uid']),w,p,f]
            assert hashlib.sha256(jpg).hexdigest()==ref['sha256']
            values=camera.measure(jpg)
            assert all(ref[k]==('' if x is None else str(x)) for k,x in values.items())
            name={'gray':'Gray part','marker':'One mark missing','none':{0.:'Level',.5:'Tilt up 0.5°',-.5:'Tilt down 0.5°'}[p]}[f]
            out.append(dict(label=f'{w} px · {name}',w=w,h=w*9//16,img='data:image/jpeg;base64,'+base64.b64encode(jpg).decode('ascii'),**values))
        return out,float(ref['top_mm'])
    return make
def render(tmp):
    import mujoco_station as m
    m.init()
    c={int(r['uid']):r for r in read(home/'cases.csv')}
    look=inputs()
    refs={(int(a['uid']),int(a['height_mm']),float(a['step_ms'])):a for a in read(home/'mj_results.csv')}
    bref={(int(a['uid']),int(a['height_mm']),float(a['step_ms'])):a for s in ('','_half') for a in read(home/('bullet'+s+'.csv'))}
    collection=[]
    for uid,(title,note) in samples.items():
        row=c[uid]
        views,top=look(row)
        v=dict(title=title,uid=uid,note=note,thickness=float(row['thickness_mm']),source='Clearance test' if uid>=1000 else 'Simulated hand placement',views=views,top=top)
        for level,ht in [('low',32),('high',70)]:
            v[level]={}
            for step,dt,suffix in [('base',.001,''),('fine',.0005,'_half')]:
                key=uid,ht,dt*1000
                result,trace=m.run(row,ht,dt=dt,save=True)
                check(result,refs[key])
                mj=status(refs[key],frames(row,trace))
                with np.load(tmp/f'{uid}-{ht}{suffix}.npz') as archive:
                    bt=status(bref[key],frames(row,dict(archive)))
                v[level][step]=dict(mj=mj,bt=bt)
        collection.append(v)
    names={'always':'Try every part','ideal':'Exact 30 mm cutoff','ruler':'Center ruler','fixed':'Fixed line','choice':'Two markers'}
    table=[]
    for r in read(home/'decisions.csv'):
        if (r['group'],r['width'],r['pitch'],r['engine'])!=('grid_nonexact','320','all','mj'):continue
        table.append(dict(rule=names[r['rule']],tries=int(r['tries']),jams=int(r['failed_tries']),misses=int(r['missed_completions']),unknown=int(r['unknown'])))
    assert len(table)==5
    data=dict(cases=collection,rows=table,
       headline='The markers avoided 44 jams. They also missed useful pushes.',
       explanation='Each of 165 staged parts appears in three 320 × 180 views, level and tilted up or down by half a degree. Both simulators agree on these parts. We set aside 15 exact fits where they disagree. The 495 decisions below include repeated views of the same placements.',
       footnote='All 44 fixed-line jams came from the upward tilt. At that angle the markers kept 99 of 105 useful pushes, but 39 accepted parts exceeded the intended 30 mm cutoff. At 640 × 360 the same tilt kept only 45. With a missing marker or a gray part, all 762 separate checks returned unknown.')
    template=(home/'camera_template.html').read_text()
    assert template.count('__PAYLOAD__')==1
    report=template.replace('__PAYLOAD__',json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c'))
    (home/'Nightbench-Camera-Replay.html').write_text(report,encoding='utf-8')
    print('Verified 48 recorded pushes and 48 side images across six examples.')
if __name__=='__main__':
    if sys.argv[1:2]==['--export']:
        export_bullet(Path(sys.argv[2]))
    else:
        python=sys.argv[1] if len(sys.argv)>1 else str(home.parent/'bullet-env/bin/python')
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([python,'-B',str(Path(__file__).resolve()),'--export',folder],check=True,env={k:v for k,v in os.environ.items() if k!='PYTHONPATH'})
            render(Path(folder))
