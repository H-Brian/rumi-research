"""Run-group-held-out, causal telemetry pilot. No media, no policy inference."""
from __future__ import annotations
import argparse, csv, json, hashlib, pathlib, time, platform
import numpy as np
import pandas as pd
import pyarrow
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, balanced_accuracy_score

HORIZONS=(30,60,90,150)
METHODS=('always_success','step','duration','step_duration','motion','step_motion')
FPS=30

def verify_manifest(p):
 m=json.loads((p/'manifest.json').read_text())
 for name,v in m['files'].items():
  b=(p/name).read_bytes()
  assert len(b)==v['bytes'] and hashlib.sha256(b).hexdigest()==v['sha256'],name
 return m

def features(state,action,h):
 # Never inspect beyond first h samples; deterministically refuse insufficient/invalid prefix.
 s=np.asarray(state[:h],dtype=np.float64); a=np.asarray(action[:h],dtype=np.float64)
 if s.shape!=(h,6) or a.shape!=(h,6) or not (np.isfinite(s).all() and np.isfinite(a).all()):return None
 def channel(m):
  d=np.abs(np.diff(m,axis=0))
  return np.concatenate([m[0],m[-1],m.mean(0),m.std(0),m.min(0),m.max(0),m[-1]-m[0],d.mean(0),d.max(0)])
 r=a-s
 return np.concatenate([channel(s),channel(a),r.mean(0),np.abs(r).mean(0),np.abs(r).max(0)])

def read_data(p):
 verify_manifest(p)
 info=json.loads((p/'info.json').read_text()); assert info['fps']==FPS and info['total_episodes']==184 and info['total_frames']==38718
 assert info['features']['observation.state']['names']==info['features']['action']['names'] and len(info['features']['action']['names'])==6
 l=pd.read_csv(p/'labels.csv').sort_values('episode_index').reset_index(drop=True); assert l.episode_index.tolist()==list(range(184)); assert l[['run','source_episode']].duplicated().sum()==0
 assert set(l.outcome)=={'fail','success','unstable'}; assert l.run.nunique()==15; assert set(l.step_index)==set(range(1,11)); assert l.outcome.value_counts().to_dict()=={'success':149,'fail':31,'unstable':4}
 ep=pd.read_parquet(p/'episodes.parquet',columns=['episode_index','tasks','length','dataset_from_index','dataset_to_index','data/chunk_index','data/file_index']).sort_values('episode_index'); assert ep.episode_index.tolist()==list(range(184)); assert (ep[['data/chunk_index','data/file_index']]==0).all().all()
 df=pd.read_parquet(p/'data.parquet'); assert len(df)==38718 and df['index'].tolist()==list(range(len(df))); assert int(ep.length.sum())==len(df)
 task=pd.read_parquet(p/'tasks.parquet'); mapping=dict(zip(task.task_index,task.index)); assert len(mapping)==8
 feats={h:[] for h in HORIZONS}; counts=[]; max_timestamp_error=0; last_to=0
 for i,r in enumerate(ep.itertuples(index=False,name=None)):
  eid,tasklist,length,first,last,*_=r
  assert int(eid)==i and first==last_to and last-first==length; last_to=last
  d=df.iloc[first:last]; assert d.episode_index.eq(i).all(); assert np.array_equal(d.frame_index.to_numpy(),np.arange(length)); assert d.task_index.nunique()==1
  expected=mapping[d.task_index.iloc[0]]; assert list(tasklist)==[expected] and l.iloc[i].instruction.strip()==expected.strip(),(i,expected,l.iloc[i].instruction)
  err=float(np.max(np.abs(d.timestamp.to_numpy()-np.arange(length)/FPS))); max_timestamp_error=max(max_timestamp_error,err); assert err<1e-4 and np.all(np.diff(d.timestamp)>0)
  s=np.stack(d['observation.state'].to_numpy()); a=np.stack(d.action.to_numpy()); assert s.shape==a.shape==(length,6); assert np.isfinite(s).all() and np.isfinite(a).all()
  counts.append(length)
  for h in HORIZONS:
   f=features(s,a,h)
   if f is not None:
    # Direct future invariance check for every eligible episode/horizon, plus exact truncation.
    np.testing.assert_array_equal(f,features(s[:h],a[:h],h))
    ss=s.copy(); aa=a.copy(); ss[h:]=np.nan; aa[h:]=np.nan
    np.testing.assert_array_equal(f,features(ss,aa,h))
   feats[h].append(f)
 assert last_to==len(df); l['frames']=counts
 meta={'episodes':len(l),'frames':len(df),'runs':int(l.run.nunique()),'labels':{str(k):int(v) for k,v in l.outcome.value_counts().items()},'unique_instructions':len(mapping),'max_timestamp_error_s':max_timestamp_error,'prefix_feature_count':126,'all_rows_aligned':True,'future_invariance_verified':True}
 return l,feats,meta

def Xframe(l,feats,h,method):
 x=pd.DataFrame(index=l.index)
 if method in ('step','step_duration','step_motion'):x['step']=l.step_index.astype(str)
 if method in ('duration','step_duration'):x['log_frames']=np.log(l.frames)
 if method in ('motion','step_motion'):
  mat=np.stack([f if f is not None else np.full(126,np.nan) for f in feats[h]])
  x=pd.concat([x,pd.DataFrame(mat,index=l.index,columns=[f'm{i:03d}' for i in range(mat.shape[1])])],axis=1)
 return x

def predict(l,feats,h,eligible,method,mode='logo',strict=False):
 # Train only on known binary labels for primary. Scores for unstable are kept for separate reporting.
 y=(l.outcome!='success' if strict else l.outcome=='fail').to_numpy(int)
 labeled=np.ones(len(l),bool) if strict else l.outcome.ne('unstable').to_numpy()
 runs=l.run.to_numpy(); scores=np.full(len(l),np.nan); evaluated=np.zeros(len(l),bool)
 x=Xframe(l,feats,h,method)
 groups=sorted(set(runs))
 folds=[(runs!=g,runs==g) for g in groups] if mode=='logo' else [(np.isin(runs,groups[:10]),np.isin(runs,groups[10:]))]
 for tr,te in folds:
  assert set(runs[tr]).isdisjoint(set(runs[te])); tr=tr&eligible&labeled; se=te&eligible
  evaluated|=te
  if not se.any():continue
  if method=='always_success': scores[se]=0.;continue
  if len(np.unique(y[tr]))<2:continue
  cols=x.columns.tolist(); cat=['step'] if 'step' in cols else []; num=[c for c in cols if c not in cat]
  t=[]
  if cat:t.append(('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),cat))
  if num:t.append(('num',StandardScaler(),num))
  model=make_pipeline(ColumnTransformer(t),LogisticRegression(C=1,class_weight='balanced',max_iter=1000,solver='lbfgs',random_state=0))
  model.fit(x.loc[tr],y[tr]); scores[se]=model.predict_proba(x.loc[se])[:,1]
 return scores,evaluated

def metrics(l,scores,evaluated,strict=False):
 y=(l.outcome!='success' if strict else l.outcome=='fail').to_numpy(int)
 allvalid=evaluated & (np.ones(len(l),bool) if strict else l.outcome.ne('unstable').to_numpy()); scored=allvalid&np.isfinite(scores)
 pos=allvalid&(y==1); neg=allvalid&(y==0); pred=scores>=.5; app=scores<=.2; rev=scores>=.8; unknown=~(app|rev)
 both=np.unique(y[scored]).size==2
 def count(x):return int(x.sum())
 return {'fail_total':count(pos),'success_total':count(neg),'eligible_fail':count(pos&scored),'eligible_success':count(neg&scored),'unknown_short_or_invalid':count(allvalid&~scored),'ap_failure':float(average_precision_score(y[scored],scores[scored])) if both else None,'roc_auc':float(roc_auc_score(y[scored],scores[scored])) if both else None,'balanced_accuracy_at_0.5':float(balanced_accuracy_score(y[scored],pred[scored])) if both else None,'at_0.5':{'failure_flagged':count(pos&pred&scored),'failure_missed':count(pos&~pred&scored),'success_flagged':count(neg&pred&scored),'success_not_flagged':count(neg&~pred&scored)},'selective':{'false_approvals':count(pos&app),'correct_approvals':count(neg&app),'failure_review':count(pos&rev),'success_review':count(neg&rev),'failure_unknown':count(pos&unknown),'success_unknown':count(neg&unknown),'total_known':count(allvalid&~unknown)},'unstable_scores':[{'episode_index':int(i),'failure_score':float(scores[i]) if np.isfinite(scores[i]) else None} for i in np.where(evaluated & l.outcome.eq('unstable'))[0]]}

def bootstrap(l,base,other,B=1000):
 rng=np.random.default_rng(20261225); runs=sorted(l.run.unique()); y=l.outcome.eq('fail').to_numpy(int); ok=l.outcome.ne('unstable').to_numpy()&np.isfinite(base)&np.isfinite(other); groups={r:np.where(ok&l.run.eq(r).to_numpy())[0] for r in runs}; diffs=[]
 for _ in range(B):
  ix=np.concatenate([groups[r] for r in rng.choice(runs,len(runs),replace=True)])
  if np.unique(y[ix]).size==2:diffs.append(average_precision_score(y[ix],other[ix])-average_precision_score(y[ix],base[ix]))
 return {'draws':len(diffs),'percentile_2.5_50_97.5':[float(x) for x in np.percentile(diffs,[2.5,50,97.5])]}

def pair_review(l,scores):
 pairs=[]
 for i in range(len(l)-1):
  a,b=l.iloc[i],l.iloc[i+1]
  if a.run==b.run and a.step_index==b.step_index and a.outcome=='fail' and b.outcome=='success':
   pairs.append((i,i+1))
 good=tie=bad=unknown=0
 for i,j in pairs:
  if not np.isfinite(scores[[i,j]]).all():unknown+=1
  elif scores[i]>scores[j]+1e-12:good+=1
  elif scores[i]<scores[j]-1e-12:bad+=1
  else:tie+=1
 return {'pairs':len(pairs),'failure_higher':good,'success_higher':bad,'ties':tie,'unknown':unknown,'episode_pairs':pairs}

def main():
 arg=argparse.ArgumentParser();arg.add_argument('--input',type=pathlib.Path,default=pathlib.Path('input'));arg.add_argument('--out',type=pathlib.Path,default=pathlib.Path('results'));a=arg.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
 l,feats,meta=read_data(a.input); print('Validated data:',meta,flush=True)
 all_ok={h:np.array([f is not None for f in feats[h]]) for h in HORIZONS}; modes={}; primary={}; rows=[]
 for mode,strict,horizons,common in [('logo',False,HORIZONS,False),('chrono',False,(60,),False),('logo',True,(60,),False),('logo',False,HORIZONS,True)]:
  key=mode+('_strict' if strict else '')+('_common150' if common else ''); modes[key]={}
  for h in horizons:
   eligible=all_ok[150] if common else all_ok[h]
   out={}; print(key,h,'eligible',int(eligible.sum()),flush=True)
   for m in METHODS:
    scores,evaluated=predict(l,feats,h,eligible,m,mode,strict)
    mm=metrics(l,scores,evaluated,strict); out[m]=mm
    if key=='logo' and h==60: primary[m]=scores
    for i in np.where(evaluated)[0]:rows.append({'split':key,'horizon':h,'method':m,'episode_index':int(i),'run':l.run[i],'step':int(l.step_index[i]),'label':l.outcome[i],'frames':int(l.frames[i]),'score':float(scores[i]) if np.isfinite(scores[i]) else None})
   modes[key][str(h)]=out
 # Entire episode retrospective comparisons deliberately use length, irrespective of prefix availability.
 retro={}
 for m in ('always_success','step','duration','step_duration'):
  sc,ev=predict(l,feats,60,np.ones(len(l),bool),m); retro[m]=metrics(l,sc,ev)
  for i in range(len(l)):rows.append({'split':'full_retrospective','horizon':'all','method':m,'episode_index':int(i),'run':l.run[i],'step':int(l.step_index[i]),'label':l.outcome[i],'frames':int(l.frames[i]),'score':float(sc[i]) if np.isfinite(sc[i]) else None})
 outcomes_by_step=pd.crosstab(l.step_index,l.outcome).to_dict(orient='index'); coverage={str(h):{k:int(np.sum(all_ok[h] & l.outcome.eq(k).to_numpy())) for k in ['success','fail','unstable']} for h in HORIZONS}
 st6=l.step_index.eq(6).to_numpy(); by_step6={m:metrics(l,s,st6) for m,s in primary.items()}
 paired={m:pair_review(l,s) for m,s in primary.items()}
 r={'metadata':meta,'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'pyarrow':pyarrow.__version__,'sklearn':sklearn.__version__},'input_manifest':json.loads((a.input/'manifest.json').read_text()),'step_counts':outcomes_by_step,'coverage':coverage,'modes':modes,'full_retrospective':retro,'primary_AP_difference_bootstrap':bootstrap(l,primary['step'],primary['step_motion']),'primary_step6':by_step6,'primary_consecutive_pairs':paired}
 (a.out/'results.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
 pd.DataFrame(rows).to_csv(a.out/'predictions.csv',index=False,float_format='%.10g'); l[['episode_index','run','step_index','outcome','frames']].to_csv(a.out/'episodes.csv',index=False)
 print('Primary comparison:')
 for k,v in modes['logo']['60'].items():print(k,v['ap_failure'],v['balanced_accuracy_at_0.5'],v['selective'])
 print('Bootstrap:',r['primary_AP_difference_bootstrap'])
if __name__=='__main__':main()
