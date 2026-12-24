"""Frozen per-task 7-fold policy holdout. Fits lightweight logistic observation models."""
import pandas as pd, numpy as np, json, time, hashlib
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from pathlib import Path
from metadata_audit import metrics
ROOT=Path(__file__).resolve().parent
def get_features(r):
    d=np.load(ROOT/'cache/features'/f'{r.episode_index}.npz')
    ids=d['indices']; idx=lambda k:np.searchsorted(ids,k)
    vision=d['vision'].astype(np.float32)/255
    state=d['state']
    return {'endpoint':vision[idx(r.length-1)],'initial':vision[idx(0)],'t2':vision[idx(40)],'final_seq':vision[idx(d['final'])],'seq':vision[idx(d['seq'])],'seq_indices':d['seq'],'state_endpoint':state[idx(r.length-1)],'state_initial':state[idx(0)],'state_t2':state[idx(40)]}
def lr(standardize=False):
    m=LogisticRegression(C=.1,class_weight='balanced',random_state=0,max_iter=1000)
    return make_pipeline(StandardScaler(),m) if standardize else m
def compare(s):
    features=[get_features(r) for r in s.itertuples(index=False)]
    # 2-view thumbnail features, no duration, timestamps, file names or policy IDs.
    fields=['endpoint','initial','t2','state_endpoint','state_initial','state_t2']
    arrs={k:np.stack([x[k] for x in features]) for k in fields}
    arrs['gripper_endpoint']=arrs['state_endpoint'][:,-1:]
    arrs['duration']=s.seconds.to_numpy()[:,None]
    s['row']=np.arange(len(s))
    names=['duration','endpoint','initial','t2','state_endpoint','state_initial','state_t2','gripper_endpoint','endpoint_front','endpoint_top','endpoint_on_initial','endpoint_on_t2','endpoint_persistent','any_trigger','persistent_trigger','first_trigger_s','first_persistent_s']
    for n in names:s[n]=np.nan
    trace=[]
    for t,g in s.groupby('task_id'):
      for p in sorted(g.policy_type.unique()):
        train=g.loc[g.policy_type.ne(p),'row'].to_numpy();test=g.loc[g.policy_type.eq(p),'row'].to_numpy()
        assert set(s.loc[train,'group']).isdisjoint(s.loc[test,'group'])
        assert len(set(s.loc[train,'y']))==2
        for k,X in arrs.items():
            model=lr(k.startswith('state') or k in ['gripper_endpoint','duration'])
            model.fit(X[train],s.loc[train,'y'])
            s.loc[test,k]=model.predict_proba(X[test])[:,1]
            if k=='endpoint':
                for other in ['initial','t2']:
                    s.loc[test,'endpoint_on_'+other]=model.predict_proba(arrs[other][test])[:,1]
                for j in test:
                    f=features[j]
                    end=model.predict_proba(f['final_seq'])[:,1]
                    scores=model.predict_proba(f['seq'])[:,1]
                    binary=scores>=.5
                    starts=np.flatnonzero(binary)
                    persistence=np.flatnonzero(np.convolve(binary.astype(int),np.ones(3,dtype=int),'valid')==3)+2
                    s.loc[j,'endpoint_persistent']=float(end.min())
                    s.loc[j,'any_trigger']=float(scores.max())
                    s.loc[j,'persistent_trigger']=float(max([min(scores[i-2:i+1]) for i in range(2,len(scores))],default=0))
                    s.loc[j,'first_trigger_s']=float(f['seq_indices'][starts[0]]/20) if len(starts) else -1
                    s.loc[j,'first_persistent_s']=float(f['seq_indices'][persistence[0]]/20) if len(persistence) else -1
                    trace.extend(dict(episode_index=int(s.loc[j,'episode_index']),frame=int(frame),score=float(score)) for frame,score in zip(f['seq_indices'],scores))
        for k,sl in [('endpoint_front',slice(0,3072)),('endpoint_top',slice(3072,6144))]:
            X=arrs['endpoint'][:,sl];m=lr().fit(X[train],s.loc[train,'y']);s.loc[test,k]=m.predict_proba(X[test])[:,1]
    assert not s[names].isna().any().any()
    s.drop(columns=['row']).to_csv(ROOT/'visual_predictions.csv',index=False)
    pd.DataFrame(trace).to_csv(ROOT/'causal_trace.csv',index=False)
    score_names=[k for k in names if not k.startswith('first_')]
    result={'overall':{k:metrics(s.y,s[k]) for k in score_names},'tasks':{},'by_policy':{},'paired':{}}
    for t,g in s.groupby('task_id'):result['tasks'][t]={k:metrics(g.y,g[k]) for k in score_names}
    for p,g in s.groupby('policy_type'):result['by_policy'][p]={k:metrics(g.y,g[k]) for k in score_names}
    for a,b in [('endpoint','endpoint_persistent'),('endpoint','initial'),('endpoint','t2'),('endpoint','duration'),('any_trigger','persistent_trigger')]:
        ca=(s[a]>=.5)==s.y;cb=(s[b]>=.5)==s.y
        result['paired'][f'{a} vs {b}']={'first_only_correct':int((ca&~cb).sum()),'second_only_correct':int((cb&~ca).sum()),'both_correct':int((ca&cb).sum()),'both_wrong':int((~ca&~cb).sum())}
    return result
if __name__=='__main__':
    start=time.monotonic();s=pd.read_csv(ROOT/'sample.csv')
    manifest=pd.read_csv(ROOT/'decode_manifest.csv')
    s=s.merge(manifest[['episode_index','status','initial_sha','final_sha']],on='episode_index',validate='1:1')
    s=s[s.status.eq('ok')].reset_index(drop=True)
    assert len(s)>0
    for c in ['initial_sha','final_sha']:
        print('duplicate two-view frame digests',c,int(s[c].duplicated().sum()))
    r=compare(s)
    r['cpu_wall_seconds']=time.monotonic()-start
    (ROOT/'visual_results.json').write_text(json.dumps(r,indent=2))
    for k,v in r['overall'].items(): print(k,v)
    print('paired',r['paired'])
