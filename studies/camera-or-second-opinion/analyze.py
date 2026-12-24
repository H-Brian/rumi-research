"""Fixed paired comparisons. Gray controls never contribute to accuracy."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parent

def summarize(y,p,b):
    c=p==y
    return dict(n=len(y),failures=int((~y).sum()),successes=int(y.sum()),
        correct=int(c.sum()),wrong_approvals=int((p&~y).sum()),misses=int((~p&y).sum()),
        fixed_vs_front=int((c&(b!=y)).sum()),broke_vs_front=int((~c&(b==y)).sum()),
        approvals=int(p.sum()))

def decisions(k):
    s=pd.read_csv(ROOT/'logistic.csv').set_index('episode')
    if k=='500':s=s[s.split=='fresh']
    r=pd.read_csv(ROOT/f'review{k}.csv')
    gray=r[r.episode=='gray']
    assert len(gray)==2
    r=r[r.episode!='gray'].copy()
    r['episode']=r.episode.astype(int)
    assert len(r)==len(s)*2 and np.isfinite(r[['neutral_margin','skeptic_margin']]).all().all()
    assert set(r.episode)==set(s.index)
    assert (r.task==r.episode.map(s.task_id)).all()
    assert r.groupby('task').tokens.nunique().eq(1).all()
    p=pd.DataFrame(index=s.index)
    p['front']=s.front_prob>=.5
    p['two_cameras']=s.pair_prob>=.5
    p['overhead_only']=s.top_prob>=.5
    p['both_must_pass']=p.front&p.overhead_only
    p['front_060']=s.front_prob>=.6
    for view in ('front','top'):
        a=r[r.view==view].set_index('episode').loc[s.index]
        assert a.index.is_unique
        for role in ('neutral','skeptic'):
            name=role+'_'+view
            p['reader_'+name]=a[role+'_margin']>0
            p[name]=p.front & p['reader_'+name]
    assert not p.isna().any().any()
    out={}
    for split,g in s.groupby('split'):
        d={}
        y=g.y.astype(bool)
        z=p.loc[g.index]
        for key,ix in [('all',g.index),*list(g.groupby('task_id').groups.items()),*list(g.groupby('policy').groups.items())]:
            d[key]={m:summarize(y.loc[ix],z.loc[ix,m],z.loc[ix,'front']) for m in z}
        d['paired']={}
        for first,second in [('two_cameras','neutral_front'),('two_cameras','skeptic_front'),
            ('neutral_top','neutral_front'),('skeptic_top','skeptic_front'),
            ('skeptic_front','neutral_front'),('skeptic_top','neutral_top'),
            ('two_cameras','overhead_only')]:
            a=z[first]==y
            b=z[second]==y
            d['paired'][first+' vs '+second]=dict(first_only=int((a&~b).sum()),second_only=int((b&~a).sum()),
                both_right=int((a&b).sum()),both_wrong=int((~a&~b).sum()))
        if split=='fresh':
            base=d['all']['front']
            d['floor']=bool(base['wrong_approvals']<3)
            d['advance']=[]
            for name,item in d['all'].items():
                if name.startswith('reader_'):continue
                if base['wrong_approvals']-item['wrong_approvals']>=3 and item['misses']<=base['misses']+1 and all(
                        d[q][name]['correct']>=d[q]['front']['correct'] for q in g.task_id.unique()):
                    d['advance'].append(name)
            d['camera_preference']=('two_cameras' in d['advance'] and
                d['all']['two_cameras']['correct']>=d['all']['neutral_front']['correct']+3)
        out[split]=d
    out['gray']={row.task:{r:float(getattr(row,r+'_margin')) for r in ['neutral','skeptic']} for row in gray.itertuples()}
    return out

def costs(k):
    times=pd.read_csv(ROOT/f'time{k}.csv')
    times=times[times.episode!='gray'].copy()
    times['episode']=times.episode.astype(int)
    s=pd.read_csv(ROOT/'logistic.csv').set_index('episode')
    assert not times.duplicated(['episode','view']).any()
    times=times[times.episode.map(s.split)=='fresh']
    assert len(times)==112
    out={}
    for view,g in times.groupby('view'):
        for role in ['neutral','skeptic']:
            d={}
            for suffix in ['_s','_cpu_s']:
                one=g['encode'+suffix]+g[role+suffix]
                d['median'+suffix]=float(one.median())
                d['total'+suffix]=float(one.sum())
                d['positive_only_total'+suffix]=float(one[g.episode.map(s.front_prob)>=.5].sum())
            out[role+'_'+view]=d
    return out

if __name__=='__main__':
    res={k:decisions(k) for k in ('256','500')}
    (ROOT/'results.json').write_text(json.dumps(res,indent=1)+'\n')
    timing={k:costs(k) for k in ('256','500')}
    timing['logistic']=json.loads((ROOT/'time_lr.json').read_text())
    (ROOT/'timing.json').write_text(json.dumps(timing,indent=2)+'\n')
    for k in res:
        d=res[k]['fresh']
        print(k,'fresh',pd.DataFrame(d['all']).T.to_string(),sep='\n')
        print('advance',d['advance'],'camera preference',d['camera_preference'])
