"""Compare paired simulator verdicts and image-only decisions. No calibration or fitting."""
from pathlib import Path
from hashlib import sha256
import numpy as np
import pandas as pd
from prepare import home

def load(fname):
    return pd.read_csv(home/fname,keep_default_na=False)

def main():
    for f in ['PLAN.sha256','CAMERA.sha256']:
        for line in (home/f).read_text().splitlines():
            digest,name=line.split()
            assert sha256((home/name).read_bytes()).hexdigest()==digest
    c=load('cases.csv')
    s=pd.concat([load('../sprint/'+p+'states.csv') for p in ['','holdout_']])
    assert len(s)==s.uid.nunique()==686
    assert len(c)==c.uid.nunique()==381
    assert set(s.loc[s.published_rule==1,'uid'])<=set(c.uid)
    c=c.merge(s[['uid','published_rule','split']],how='left',validate='one_to_one')
    c['split']=c['split'].fillna('clearance')
    sets={'prior':c.source=='previous','original_pass':c.published_rule==1,
        'grid':c.source=='clearance','grid_nonexact':(c.source=='clearance')&(c.thickness_mm!=32),
        'grid_exact':c.thickness_mm==32}
    for name in ['public','intermediate','fresh','holdout']:
        sets[name]=c.split==name
        sets[name+'_pass']=(c.split==name)&(c.published_rule==1)
    ids={k:set(c.loc[v,'uid']) for k,v in sets.items()}
    assert (len(ids['original_pass']),len(ids['prior']),len(ids['grid']))==(107,201,180)
    keys=['uid','height_mm','step_ms']
    mj=load('mj_results.csv')
    bt=pd.concat([load('bullet.csv'),load('bullet_half.csv')])
    for d in (mj,bt):
        assert len(d)==1524 and (d.groupby('uid').size()==4).all()
        assert (d.passed.eq(1)==d.result.eq('passed')).all()
        assert d.max_drive_N.max()<=2.000001
        assert set(d.uid)==set(c.uid)
    cols=keys+['passed','result','crossed']
    pair=mj[cols].merge(bt[cols],on=keys,validate='one_to_one',suffixes=('_mj','_bt')).merge(c[['uid','source','thickness_mm','split','published_rule']],on='uid',validate='many_to_one')
    assert len(pair)==1524
    pair['agree']=pair.passed_mj.eq(pair.passed_bt).astype(int)
    pair.sort_values(keys).to_csv(home/'paired.csv',index=False,float_format='%g')
    def cells(a,b):
        return dict(n=len(a),a_wins=a.sum(),b_wins=b.sum(),both=(a&b).sum(),a_only=(a&~b).sum(),b_only=(b&~a).sum(),neither=(~a&~b).sum(),disagree=(a!=b).sum())
    comparisons=[]
    for (h,dt),df in pair.groupby(['height_mm','step_ms']):
        assert len(df)==381
        for name,uids in ids.items():
            sub=df.loc[df.uid.isin(uids)]
            assert len(sub)==len(uids)
            comparisons.append(dict(group=name,height_mm=h,step_ms=dt,**cells(sub.passed_mj.astype(bool),sub.passed_bt.astype(bool)),mj_cross=sub.crossed_mj.sum(),bt_cross=sub.crossed_bt.sum()))
    out=pd.DataFrame(comparisons)
    out.to_csv(home/'agreement.csv',index=False)
    print('A = MuJoCo, B = Bullet')
    print(out[out.group.isin(['prior','original_pass','grid'])].to_string(index=False))
    step=[]
    for name,uids in ids.items():
        for h in [32,70]:
            sub=pair.loc[pair.uid.isin(uids)&pair.height_mm.eq(h)]
            for engine in ['mj','bt']:
                tab=sub.pivot(index='uid',columns='step_ms',values='passed_'+engine).astype(bool)
                step.append(dict(group=name,height_mm=h,engine=engine,**cells(tab[1],tab[.5])))
    step=pd.DataFrame(step)
    step.to_csv(home/'step_changes.csv',index=False)
    print('A = 1 ms, B = 0.5 ms')
    print(step[(step.height_mm==70)&step.group.isin(['prior','original_pass'])].to_string(index=False))
    assert not step[step.height_mm==32].disagree.any()
    robust=[]
    for name,uids in ids.items():
        for h in [32,70]:
            sub=pair.loc[pair.uid.isin(uids)&pair.height_mm.eq(h)]
            tab=sub.pivot(index='uid',columns='step_ms',values=['passed_mj','passed_bt'])
            counts=tab.sum(axis=1).value_counts().reindex(range(5),fill_value=0)
            robust.append(dict(group=name,height_mm=h,n=len(tab),**{f'pass_{v}_of_4':int(counts[v]) for v in range(5)}))
    pd.DataFrame(robust).to_csv(home/'robustness.csv',index=False)
    # Recheck the empirical boundary and crossing results for this release.
    grid32=pair[(pair.source=='clearance')&(pair.height_mm==32)]
    assert (grid32.passed_mj==(grid32.thickness_mm<32)).all()
    assert (grid32.passed_bt==(grid32.thickness_mm<=32)).all()
    assert pair.loc[pair.height_mm.eq(70),'crossed_mj'].eq(1).all()
    assert pair.loc[pair.height_mm.eq(70),'crossed_bt'].eq(1).all()
    obs=load('observations.csv')
    assert len(obs)==3048 and obs.groupby('uid').size().eq(8).all()
    assert not obs.duplicated(['uid','width','pitch','fault']).any()
    assert set(obs.uid)==set(c.uid)
    faults=obs[obs.fault!='none']
    assert len(faults)==762 and faults.choice.eq('Unknown').all()
    faults.groupby(['fault','choice','fixed','ruler']).size().reset_index(name='n').to_csv(home/'missing.csv',index=False)
    images=obs[obs.fault.eq('none')].merge(pair.loc[(pair.height_mm==32)&pair.step_ms.eq(1),['uid','passed_mj','passed_bt','thickness_mm']],on='uid',validate='many_to_one')
    images['always']='Try'
    report=[]
    for name,uids in ids.items():
        for w,views in images[images.uid.isin(uids)].groupby('width'):
            for pitch,rows in [('all',views),*views.groupby('pitch')]:
                assert len(rows)==len(uids)*(3 if pitch=='all' else 1)
                for engine in ['mj','bt']:
                    success=rows['passed_'+engine].to_numpy()==1
                    for rule in ['always','ideal','ruler','fixed','choice']:
                        vals=rows[rule].to_numpy()
                        go=vals=='Try'
                        report.append(dict(group=name,width=w,pitch=pitch,engine=engine,rule=rule,
                            poses=len(uids),views=len(go),tries=go.sum(),completions=(go&success).sum(),
                            failed_tries=(go&~success).sum(),missed_completions=(~go&success).sum(),
                            unknown=(vals=='Unknown').sum(),different_from_ideal=(vals!=rows.ideal.to_numpy()).sum()))
    report=pd.DataFrame(report)
    report.to_csv(home/'decisions.csv',index=False)
    print(report.query("group=='grid' and engine=='mj' and (width==320 or rule=='choice')").to_string(index=False))
    images.assign(tries=images.choice.eq('Try').astype(int)).query("source=='clearance'").groupby(['width','pitch','thickness_mm']).tries.sum().reset_index().to_csv(home/'marker_by_size.csv',index=False)

if __name__=='__main__':main()
