"""Exploratory offline inspection queues, fixed per-run budgets; no threshold tuning."""
import argparse, json, pathlib
import numpy as np
import pandas as pd

def summarize(g,k):
 # Rank score high (possible failure), earliest episode ID breaks exact score ties without outcome.
 # Also report random tie expectation, which is exact conditional on cutoff score.
 g=g.sort_values(['score','episode_index'],ascending=[False,True]); selected=g.head(k)
 boundary=selected.score.iloc[-1]; sure=g[g.score>boundary]; tied=g[g.score==boundary]; m=k-len(sure)
 out={}
 for label in ('fail','success','unstable'):
  out[label]=int(selected.label.eq(label).sum())
  out['expected_'+label]=float(sure.label.eq(label).sum()+m*tied.label.eq(label).mean())
 out['episodes']=selected.episode_index.tolist();return out

def main():
 arg=argparse.ArgumentParser();arg.add_argument('--results',type=pathlib.Path,default=pathlib.Path('results'));a=arg.parse_args()
 df=pd.read_csv(a.results/'predictions.csv' if (a.results/'predictions.csv').exists() else a.results/'predictions.csv.gz');df=df[(df.split=='logo') & (df.horizon.astype(str)=='60')];assert len(df)==184*6 and df.score.notna().all()
 out={}
 for k in (1,2,3):
  out[str(k)]={}
  for method,tab in df.groupby('method'):
   runs={r:summarize(g,k) for r,g in tab.groupby('run')}; assert len(runs)==15
   out[str(k)][method]={'reviewed':15*k,'by_run':runs,'totals':{key:sum(x[key] for x in runs.values()) for key in ['fail','success','unstable','expected_fail','expected_success','expected_unstable']}}
 r={'note':'Post-hoc offline triage based on primary held-out scores; inspecting complete run only. Ties resolved in original episode order, plus exact random-tie expectation. All unstable episodes retained in the queue. Not a stopping rule. No tune or model retraining.','budgets':out}
 (a.results/'triage.json').write_text(json.dumps(r,indent=2)+'\n')
 for k,x in out.items():
  print('Per-run budget',k)
  for m,v in x.items():print(m,v['totals'])
if __name__=='__main__':main()
