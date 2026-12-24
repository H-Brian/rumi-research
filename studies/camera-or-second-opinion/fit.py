"""Out-of-policy predictions from the original fixed thumbnail learner."""
import hashlib, time, json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from select_sample import ROOT,CACHE,cohort

def features(r):
    with np.load(CACHE/'endpoints'/f'{r.episode}.npz') as data:
        pair=np.concatenate([data['front_32'].ravel(),data['top_32'].ravel()])
    assert hashlib.sha256(pair.tobytes()).hexdigest()==r.pair_sha256
    return pair.astype('float32')/255

def run():
    d=cohort().merge(pd.read_csv(ROOT/'integrity.csv'),on='episode',validate='one_to_one')
    assert len(d)==140 and (d.length==d.frames).all()
    assert all(d[c].is_unique for c in ['front_small','top_small','front_sha256','top_sha256','pair_sha256'])
    x=np.stack([features(r) for r in d.itertuples()])
    y=d.y.to_numpy()
    scores={}; timings={}
    for name,X in [('front',x[:,:3072]),('top',x[:,3072:]),('pair',x)]:
        p=np.full(len(d),np.nan)
        fit_seconds=0
        inference=[]
        for task,g in d.groupby('task_id'):
            for policy,h in g.groupby('policy'):
                train=g[(g.policy!=policy)&(g.split=='reference')]
                assert len(train)==36 and len(h)==10 and train.y.sum()==18
                assert set(train.session).isdisjoint(h.session)
                assert set(train.source_id).isdisjoint(h.source_id)
                assert set(train.policy).isdisjoint(h.policy)
                model=LogisticRegression(C=.1,class_weight='balanced',random_state=0,max_iter=1000)
                start=time.process_time()
                model.fit(X[train.index],y[train.index])
                fit_seconds+=time.process_time()-start
                assert model.n_iter_.max()<1000
                p[h.index]=model.predict_proba(X[h.index])[:,1]
                # Amortize timer noise, measuring one pre-scaled input per call.
                for i in h.index:
                    a=X[i:i+1]
                    start=time.process_time_ns()
                    for _ in range(20):model.predict_proba(a)
                    inference.append((time.process_time_ns()-start)/20e9)
        assert np.isfinite(p).all()
        scores[name+'_prob']=p
        timings[name]=dict(fit_cpu_seconds=fit_seconds,median_call_cpu_seconds=float(np.median(inference)))
    out=d[['episode','split','task_id','policy','y']].assign(**scores)
    out.to_csv(ROOT/'logistic.csv',index=False)
    (ROOT/'time_lr.json').write_text(json.dumps(timings,indent=2)+'\n')
    print('verified folds',14,'cases',len(out),'sessions',d.groupby('split').session.nunique().to_dict())
    print('shared session names',len(set(d[d.split=='reference'].session)&set(d[d.split=='fresh'].session)))
    print(timings)
if __name__=='__main__':run()
