import pandas as pd,numpy as np, hashlib, json
from fetch import REPOS,ROOT
n=pd.read_parquet(ROOT/'cache/native/meta/episodes/chunk-000/file-000.parquet',columns=['episode_index','tasks','length','success_class','policy_type','policy_repo_id','data/chunk_index','data/file_index','dataset_from_index','dataset_to_index'])
n['task']=n.tasks.map(lambda x:x[0]); n=n.drop(columns='tasks')
r=pd.read_parquet(ROOT/'cache/robo/so101/train-00000-of-00001.parquet',columns=['id','task','frames','quality_label','is_robot'])
r[['dataset','task_id','policy','session','ep','view']]=r.id.str.split('/',expand=True)
r['source_id']=r.id.str.rsplit('/',n=1).str[0]
assert r.groupby('source_id').size().eq(3).all()
assert r.groupby('source_id').quality_label.nunique().eq(1).all()
assert r.groupby('source_id').view.nunique().eq(3).all()
a=r[r.view=='front'].reset_index(drop=True)
assert len(n)==len(a)==2499
assert (n.task==a.task).all() and (n.success_class==a.quality_label).all() and (n.policy_type==a.policy).all()
n=pd.concat([n,a[['task_id','session','source_id']]],axis=1)
n['seconds']=n.length/20.
n['group']=n.task_id+'/'+n.policy_type+'/'+n.session
n['y']=(n.success_class=='successful').astype(int)
n['source_mapping']='ordered task/policy/outcome match; selected duration validation required'
n.to_csv(ROOT/'population.csv',index=False)
s=n[n.task_id.isin(['ring_insert','eye_drops_to_basket']) & n.policy_type.ne('teleoperated') & n.success_class.isin(['successful','failure'])].copy()
s['sample_hash']=s.source_id.map(lambda x:hashlib.sha256(('20261224|'+x).encode()).hexdigest())
s=s.sort_values('sample_hash').groupby(['task_id','policy_type','success_class'],sort=True).head(3)
assert len(s)==84 and s.groupby(['task_id','policy_type','success_class']).size().eq(3).all()
f=r.pivot(index='source_id',columns='view',values='frames').rename(columns={'front':'front_file','top':'top_file','wrist':'wrist_file'})
s=s.merge(f,on='source_id',validate='1:1')
sz={k:{x['rfilename']:x.get('size',0) for x in v['siblings']} for k,v in REPOS.items()}
s['data_file']=s.apply(lambda x:f'data/chunk-{x["data/chunk_index"]:03d}/file-{x["data/file_index"]:03d}.parquet',axis=1)
s['front_bytes']=s.front_file.map(sz['robo'])
s['top_bytes']=s.top_file.map(sz['robo'])
assert s[['front_bytes','top_bytes']].notna().all().all()
s.to_csv(ROOT/'sample.csv',index=False)
v=int(s.front_bytes.sum()+s.top_bytes.sum()); d=sum(sz['native'][x] for x in s.data_file.unique()); m=sum(p.stat().st_size for p in (ROOT/'cache').rglob('*') if p.is_file())
print(json.dumps({'episodes':len(s),'groups':s.group.nunique(),'video_bytes':v,'native_data_bytes':d,'metadata_bytes':m,'total_bytes':v+d+m,'duration_min':float(s.seconds.min()),'duration_max':float(s.seconds.max())},indent=2))
assert v+d+m<500_000_000, 'cap exceeded'
