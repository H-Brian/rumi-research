"""Exploratory audit of label provenance and future-information shortcuts.
Uses only raw run logs and merged episode metadata, no image/model judgement.
"""
import argparse,json,hashlib,pathlib
import numpy as np
import pandas as pd

def stats(values):
 if not values:return None
 return {'n':len(values),'min':float(min(values)),'median':float(np.median(values)),'max':float(max(values))}

def summarize(rows,flag):
 d=pd.DataFrame(rows); d=d[d[flag].notna()]; return {'evaluated':len(d),'by_outcome':{label:{'count':int((d.outcome==label).sum()),'flag_true':int(((d.outcome==label)&(d[flag]==True)).sum())} for label in ['fail','success','unstable']}}

def main():
 arg=argparse.ArgumentParser();arg.add_argument('--input',type=pathlib.Path,default=pathlib.Path('input'));arg.add_argument('--out',type=pathlib.Path,default=pathlib.Path('results'));a=arg.parse_args()
 l=pd.read_csv(a.input/'labels.csv').sort_values('episode_index'); ep=pd.read_parquet(a.input/'episodes.parquet',columns=['episode_index','length']); l=l.merge(ep,on='episode_index',validate='one_to_one'); man=json.loads((a.input/'logs_manifest.json').read_text()); rows=[]; totals={'raw_episodes':0,'raw_deleted':0,'raw_non_deleted':0}; issues=[]
 for run,g in l.groupby('run',sort=True):
  path=a.input/f'{run}_meta.json';b=path.read_bytes();assert len(b)==man['files'][run]['bytes'] and hashlib.sha256(b).hexdigest()==man['files'][run]['sha256']; x=json.loads(b);assert x['run_name']==run
  raw={e['id']:e for e in x['episodes']}; assert len(raw)==len(x['episodes']); totals['raw_episodes']+=len(raw); totals['raw_deleted']+=sum(bool(e['deleted']) for e in raw.values()); totals['raw_non_deleted']+=sum(not bool(e['deleted']) for e in raw.values())
  # Match using explicit source_episode, not chronological similarity.
  found=set(g.source_episode); undeleted={i for i,e in raw.items() if not e['deleted']};
  if found!=undeleted:issues.append({'run':run,'missing_from_merged':sorted(undeleted-found),'unexpected_in_merged':sorted(found-undeleted)})
  ev=x['events']; assert all(ev[j]['ts']<=ev[j+1]['ts'] for j in range(len(ev)-1)); ends={}; updates={}
  for j,event in enumerate(ev):
   if event['type']=='episode_end':ends.setdefault(event['episode'],[]).append(j)
   if event['type']=='episode_update':updates.setdefault(event['episode'],[]).append(event)
  g=g.sort_values('episode_index').reset_index(drop=True)
  for j,r in g.iterrows():
   src=int(r.source_episode); z=raw[src]
   checks={'label':z.get('label')==r.outcome,'frames':int(z['n_frames'])==int(r.length),'instruction':z['task'].strip()==r.instruction.strip(),'step':int(z['task_index'])==int(r.step_index),'cycle':int(z['cycle'])==int(r.cycle),'not_deleted':not z['deleted']}
   if not all(checks.values()):issues.append({'episode_index':int(r.episode_index),'disagreement':[k for k,v in checks.items() if not v]})
   # Record actual events, not assumed timing. Button marker immediately following matched end within 0.1s.
   ix=ends.get(src,[]); et=ev[ix[0]]['ts'] if len(ix)==1 else None
   if len(ix)!=1:issues.append({'episode_index':int(r.episode_index),'end_event_count':len(ix)})
   elif int(ev[ix[0]]['n_frames'])!=int(r.length):issues.append({'episode_index':int(r.episode_index),'end_event_frames':int(ev[ix[0]]['n_frames'])})
   button=None if et is None else bool(ix[0]+1<len(ev) and ev[ix[0]+1]['type']=='task_end_button' and 0<=ev[ix[0]+1]['ts']-et<=.1)
   ups=[u for u in updates.get(src,[]) if u.get('label')==r.outcome and not u.get('deleted',False)]
   matches_after=[float(u['ts']-et) for u in ups if et is not None and u['ts']>=et]
   next_same=None if j==len(g)-1 else bool(g.iloc[j+1].step_index==r.step_index and g.iloc[j+1].cycle==r.cycle)
   rows.append({'episode_index':int(r.episode_index),'run':str(run),'source_episode':src,'step':int(r.step_index),'outcome':str(r.outcome),'frames':int(r.length),'raw_duration_s':float(z['duration_s']),'csv_matches_raw':bool(all(checks.values())),'end_event_match':len(ix)==1,'end_button_marker':button,'next_same_step_cycle':next_same,'matching_update_count':len(ups),'label_update_after_end_s':min(matches_after) if matches_after else None})
 # All evidence observed from publisher data; not independent physical outcome verification.
 df=pd.DataFrame(rows); a.out.mkdir(parents=True,exist_ok=True); df.to_csv(a.out/'event_records.csv',index=False,float_format='%.10g')
 x={'manifest':man,'counts':totals,'merged_rows':len(rows),'raw_label_alignment_count':int(df.csv_matches_raw.sum()),'issues':issues,'end_event_count':int(df.end_event_match.sum()),'button_marker':summarize(rows,'end_button_marker'),'next_same_step_cycle':summarize(rows,'next_same_step_cycle'),'label_update_after_end':{k:stats([r['label_update_after_end_s'] for r in rows if r['outcome']==k and r['label_update_after_end_s'] is not None]) for k in ['success','fail','unstable']},'duration_by_outcome':{k:stats([r['raw_duration_s'] for r in rows if r['outcome']==k]) for k in ['success','fail','unstable']}}
 (a.out/'event_audit.json').write_text(json.dumps(x,indent=2)+'\n');print(json.dumps({k:v for k,v in x.items() if k!='manifest'},indent=2))
if __name__=='__main__':main()
