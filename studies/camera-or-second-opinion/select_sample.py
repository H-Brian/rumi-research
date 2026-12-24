"""Reconstruct the previous 84 and the next disjoint 56 from the two pinned tables."""
import hashlib
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'cache'
def cohort():
    n=pd.read_parquet(CACHE/'native/meta/episodes/chunk-000/file-000.parquet',
        columns=['episode_index','tasks','length','success_class','policy_type'])
    r=pd.read_parquet(CACHE/'robo/so101/train-00000-of-00001.parquet',
        columns=['id','task','frames','quality_label'])
    r[['dataset','task_id','policy','session','ep','view']]=r.id.str.split('/',expand=True)
    r['source_id']=r.id.str.rsplit('/',n=1).str[0]
    g=r.groupby('source_id')
    assert g.size().eq(3).all() and g.view.nunique().eq(3).all()
    assert g.task.nunique().eq(1).all() and g.quality_label.nunique().eq(1).all()
    a=r[r.view=='front'].reset_index(drop=True).copy()
    assert len(a)==len(n)==2499
    assert (n.tasks.map(lambda x:x[0])==a.task).all()
    assert (n.policy_type==a.policy).all() and (n.success_class==a.quality_label).all()
    a['length']=n.length
    a['episode']=n.episode_index
    a=a[a.task_id.isin(['eye_drops_to_basket','ring_insert']) & a.policy.ne('teleoperated') &
        a.quality_label.isin(['successful','failure'])].copy()
    assert len(a)==495
    a['y']=a.quality_label.eq('successful').astype(int)
    a['hash']=a.source_id.map(lambda x:hashlib.sha256(('20261224|'+x).encode()).hexdigest())
    a=a.sort_values('hash')
    a['rank']=a.groupby(['task_id','policy','y']).cumcount()+1
    a=a[a['rank']<=5].copy()
    a['split']=a['rank'].map(lambda i:'reference' if i<=3 else 'fresh')
    assert len(a)==140 and a.episode.is_unique and a.source_id.is_unique
    assert (a.groupby(['task_id','policy','y','split']).size().unstack()[['fresh','reference']].values==[2,3]).all()
    v=r.pivot(index='source_id',columns='view',values='frames')
    a=a.drop(columns=['view','frames']).join(v[['front','top']],on='source_id')
    assert a.front.nunique()==a.top.nunique()==140 and set(a.front).isdisjoint(a.top)
    return a.reset_index(drop=True)
if __name__=='__main__':
    print(cohort().groupby(['split','task_id','y']).size())
