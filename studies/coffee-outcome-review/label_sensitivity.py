"""Exploratory comparison using the two older source-summary labels (not a correction)."""
import argparse,json,pathlib
from audit import read_data,predict,metrics
import numpy as np

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=pathlib.Path,default=pathlib.Path('input'));p.add_argument('--out',type=pathlib.Path,default=pathlib.Path('results'));a=p.parse_args();l,f,_=read_data(a.input);r=json.loads((a.out/'event_reconciliation.json').read_text());alt=l.copy();
 for q in r['label_record_disagreements']:alt.loc[alt.episode_index==q['episode_index'],'outcome']=q['raw_episode_label']
 eligible=np.array([x is not None for x in f[60]]);out={}
 for method in ('step','duration','step_duration','motion','step_motion'):
  s,ev=predict(alt,f,60,eligible,method);out[method]=metrics(alt,s,ev)
 (a.out/'label_sensitivity.json').write_text(json.dumps({'note':'Post-hoc retraining and reevaluation after using two older success labels, not a claim that they are correct. Primary retains publisher merged labels.','methods':out},indent=2)+'\n')
 print({m:(round(v['ap_failure'],3),v['selective']['false_approvals'],v['selective']['correct_approvals']) for m,v in out.items()})
if __name__=='__main__':main()
