"""Post-hoc reconciliation of explicit-ID anomalies using independently recorded metadata fields.
Only for interpreting provenance. Does not modify inputs or outcome labels.
"""
import argparse,json,hashlib,pathlib,urllib.request
import pandas as pd
from fetch import PIN,REPO

def main():
 arg=argparse.ArgumentParser();arg.add_argument('--input',type=pathlib.Path,default=pathlib.Path('input'));arg.add_argument('--out',type=pathlib.Path,default=pathlib.Path('results'));a=arg.parse_args()
 l=pd.read_csv(a.input/'labels.csv');ep=pd.read_parquet(a.input/'episodes.parquet',columns=['episode_index','length']);l=l.merge(ep,on='episode_index',validate='one_to_one'); anomaly=[]; revisions=[]; unique=0; id_equal=0; matched_button={k:{'count':0,'flag_true':0} for k in ('success','fail','unstable')}; used=set(); max_dt=0
 for run,g in l.groupby('run'):
  x=json.loads((a.input/f'{run}_meta.json').read_text());events=x['events'];raw={z['id']:z for z in x['episodes']}
  for _,r in g.iterrows():
   z=raw[int(r.source_episode)]; eid=int(r.episode_index)
   # Unique exact metadata tuple + within 10ms of raw ended_at (that timestamp is not task-completion time).
   hits=[(i,e) for i,e in enumerate(events) if e['type']=='episode_end' and e['task_index']==z['task_index'] and e['cycle']==z['cycle'] and e['n_frames']==z['n_frames'] and abs(e['ts']-z['ended_at'])<=.01]
   if len(hits)==1:
    i,e=hits[0];assert (run,i) not in used;used.add((run,i));unique+=1;id_equal+=e['episode']==r.source_episode;max_dt=max(max_dt,abs(e['ts']-z['ended_at']))
    marker=i+1<len(events) and events[i+1]['type']=='task_end_button' and 0<=events[i+1]['ts']-e['ts']<=.1
    matched_button[r.outcome]['count']+=1;matched_button[r.outcome]['flag_true']+=bool(marker)
    direct=[j for j,q in enumerate(events) if q['type']=='episode_end' and q['episode']==z['id']]
    if len(direct)!=1 or e['episode']!=z['id']:anomaly.append({'episode_index':eid,'run':run,'source_episode':int(z['id']),'matching_event_episode':int(e['episode']),'step':int(z['task_index']),'frames':int(z['n_frames']),'direct_id_hit_count':len(direct),'metadata_time_disagreement_s':float(e['ts']-z['ended_at'])})
   else:anomaly.append({'episode_index':eid,'run':run,'source_episode':int(z['id']),'tuple_hit_count':len(hits)})
   if z['label']!=r.outcome:
    # Compare later label events and copied converted metadata only for discrepancies.
    alt=f'{run}_converted_meta.json'; f=a.input/alt;path=f'runs/{run}/lerobot_ds/run_meta.json';url=f'https://huggingface.co/datasets/{REPO}/resolve/{PIN}/{path}'
    if not f.exists():
     with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Nightbench-check'}),timeout=30) as resp:b=resp.read(50001)
     assert len(b)<=50000;f.write_bytes(b)
    b=f.read_bytes();copy=json.loads(b);c=next(q for q in copy['episodes'] if q['id']==z['id']); ups=[q for q in events if q['type']=='episode_update' and q.get('episode')==z['id']]
    revisions.append({'episode_index':eid,'run':run,'source_episode':int(z['id']),'step':int(z['task_index']),'raw_episode_label':z['label'],'converted_episode_label':c['label'],'merged_label':r.outcome,'label_events':[{'label':q.get('label'),'event_source':q.get('source'),'seconds_after_raw_end':float(q['ts']-z['ended_at'])} for q in ups],'converted_meta_pin':{'path':path,'url':url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}})
 result={'method':'Secondary post-hoc unique match by task_index, cycle, n_frames and end timestamp within 10 ms; no outcome label used for matching. These are recording events, not physical-completion timestamps. Label revisions inspected separately.','unique_matches':unique,'matching_event_id_equal':id_equal,'max_abs_end_timestamp_difference_s':max_dt,'direct_id_anomalies':anomaly,'reconciled_end_button_marker':matched_button,'label_record_disagreements':revisions}
 (a.out/'event_reconciliation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
