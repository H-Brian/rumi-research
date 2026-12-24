"""Policy-family holdout with no training-derived quantities computed on the test fold."""
import pandas as pd, numpy as np, json, sklearn, time
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import balanced_accuracy_score,roc_auc_score,confusion_matrix
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def metrics(y,p):
    pred=np.asarray(p)>=.5; y=np.asarray(y)
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return dict(n=int(len(y)),success=int(y.sum()),failure=int((1-y).sum()),tp=int(tp),tn=int(tn),fp=int(fp),fn=int(fn),accuracy=float((pred==y).mean()),balanced_accuracy=float(balanced_accuracy_score(y,pred)) if len(set(y))==2 else None,auc=float(roc_auc_score(y,p)) if len(set(y))==2 else None)
def models():
    return {
      'duration':make_pipeline(StandardScaler(),LogisticRegression(C=1,class_weight='balanced',random_state=0,max_iter=1000)),
      'task_policy':make_pipeline(OneHotEncoder(handle_unknown='ignore'),LogisticRegression(C=1,class_weight='balanced',random_state=0,max_iter=1000)),
      'duration_task':make_pipeline(ColumnTransformer([('num',StandardScaler(),['seconds']),('cat',OneHotEncoder(handle_unknown='ignore'),['task_id'])]),LogisticRegression(C=1,class_weight='balanced',random_state=0,max_iter=1000))
      }
def run(n,label):
    n=n.copy().reset_index(drop=True)
    cols={'duration':['seconds'],'task_policy':['task_id','policy_type'],'duration_task':['seconds','task_id']}
    n['task_majority']=np.nan
    for col in cols:n[col]=np.nan
    for policy in n.policy_type.unique():
        train=n.policy_type.ne(policy);test=~train
        assert set(n.loc[train,'group']).isdisjoint(n.loc[test,'group'])
        task_means=n.loc[train].groupby('task_id').y.mean()
        n.loc[test,'task_majority']=n.loc[test,'task_id'].map(task_means)
        for col,model in models().items():
            model.fit(n.loc[train,cols[col]],n.loc[train,'y'])
            n.loc[test,col]=model.predict_proba(n.loc[test,cols[col]])[:,1]
    names=['task_majority']+list(cols)
    assert not n[names].isna().any().any()
    out={'overall':{m:metrics(n.y,n[m]) for m in names},'per_task':{},'by_policy':{},'durations':{}}
    for task,g in n.groupby('task_id'):
        out['per_task'][task]={m:metrics(g.y,g[m]) for m in names}
        out['durations'][task]={str(k):{'n':len(a),'p25':float(a.seconds.quantile(.25)),'median':float(a.seconds.median()),'p75':float(a.seconds.quantile(.75))} for k,a in g.groupby('success_class')}
    for p,g in n.groupby('policy_type'): out['by_policy'][p]={m:metrics(g.y,g[m]) for m in names}
    n[['episode_index','source_id','task_id','policy_type','group','success_class','seconds','y']+names].to_csv(ROOT/f'meta_{label}_predictions.csv',index=False)
    return out
if __name__=='__main__':
    start=time.monotonic()
    p=pd.read_csv(ROOT/'population.csv');p=p[p.policy_type.ne('teleoperated')].copy()
    primary=p[p.success_class.isin(['successful','failure'])]
    focus=primary[primary.task_id.isin(['ring_insert','eye_drops_to_basket'])]
    strict=p.copy()
    results={'primary_two_tasks':run(focus,'focus'),'secondary_all_tasks':run(primary,'all'),'secondary_strict_all':run(strict,'strict'),'software':{'sklearn':sklearn.__version__,'numpy':np.__version__,'pandas':pd.__version__}}
    results['cpu_wall_seconds']=time.monotonic()-start
    (ROOT/'metadata_results.json').write_text(json.dumps(results,indent=2))
    for scope,v in results.items():
        if isinstance(v,dict) and 'overall' in v:
            print(scope)
            for m,k in v['overall'].items():print(m,k)
            print('durations',v['durations'])
