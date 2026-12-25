"""Join independent masked visual observations and frozen indicator scores to earlier labels/predictions."""
import argparse,csv,hashlib,json,pathlib
import pandas as pd
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',default='coffee-vision');ap.add_argument('--previous',default='coffee-audit');a=ap.parse_args();root=pathlib.Path(a.root);prev=pathlib.Path(a.previous);out=root/'results'
 ann=root/'study/visual_annotations.csv';p=pd.DataFrame(json.loads((out/'lamp_events.json').read_text())); z=pd.read_csv(ann).merge(p,on='clip',validate='one_to_one')
 assert len(z)==28 and all(z.run.str[-2:].astype(int)>3);z['manual_event']=z.first_lit_s.notna();z['detector_event']=z.right_confirm_frame.notna()
 assert all(z.initial=='off');z['onset_interval_match']=z.detector_event & z.right_first_on_frame.div(30).gt(z.previous_unlit_s) & z.right_first_on_frame.div(30).le(z.first_lit_s)
 lab=pd.read_csv(prev/'study/results/episodes.csv').query('step_index==6');p=p.merge(lab,on=['episode_index','run','frames'],validate='one_to_one');z=z.merge(lab,on=['episode_index','run','frames'],validate='one_to_one')
 predictions=pd.read_csv(prev/'study/results/predictions.csv');predictions=predictions[(predictions.split=='logo')&predictions.horizon.isin(['60','90'])&predictions.method.isin(['step','step_motion'])]
 nframes=pd.read_csv(out/'frame_scores.csv');assert len(nframes)==p.frames.sum() and len(p)==33
 manifest=[json.loads((root/'input'/f'{c}-range-manifest.json').read_text()) for c in ['front','wrist']]
 source_decode={}
 for c in ['front','wrist']:
  dec=json.loads((root/'input'/f'{c}-decoded.json').read_text());assert len(dec)==33
  source_decode[c]={'clips':len(dec),'sampled_frames':sum(len(r['samples']) for r in dec),'decoded_samples_including_gop_edges':sum(r['decoded_samples'] for r in dec),'hashes':{'decoded_manifest_sha256':digest(root/'input'/f'{c}-decoded.json')}}
  assert sorted((r['episode_index'],r['frames']) for r in dec)==sorted(zip(p.episode_index,p.frames))
 def count(d,mask):
  return {str(label):{'n':int((d.outcome==label).sum()),'approved':int(((d.outcome==label)&mask).sum()),'not_approved':int(((d.outcome==label)&~mask).sum())} for label in ['success','fail','unstable']}
 tables={}
 for scope,d in [('all_33',p),('held_28',z),('development_5',p[p.run.str[-2:].astype(int)<=3])]:
  t={}
  for h in [60,90,120,None]:
   key='full_retrospective' if h is None else str(h)
   t[key]={}
   for method in ['right','right_no_baseline','left','left_no_baseline']:
    f=d[method+'_confirm_frame']; mask=f.notna() if h is None else f.notna()&(f<h)
    t[key][method]=count(d,mask)
   if h in (60,90):
    for method in ['step','step_motion']:
     pp=predictions[(predictions.horizon==str(h))&(predictions.method==method)][['episode_index','score']]
     dd=d.merge(pp,on='episode_index',validate='one_to_one');assert len(dd)==len(d) and dd.score.notna().all()
     t[key][method]=count(dd,dd.score<=.20)
     if scope=='held_28':
      z=z.merge(pp.rename(columns={'score':f'{method}_{h}_failure_score'}),on='episode_index',validate='one_to_one')
  tables[scope]=t
 observed=z[z.detector_event]
 timing={'first_ON_seconds_min':float(observed.right_first_on_frame.min()/30),'confirm_seconds_min':float(observed.right_confirm_frame.min()/30),'confirm_seconds_median':float(observed.right_confirm_frame.median()/30),'confirm_seconds_max':float(observed.right_confirm_frame.max()/30)}
 results={'source_revision':manifest[0]['revision'],'media_bytes':sum(m['bytes'] for m in manifest),'decode':source_decode,'held_runs':int(z.run.nunique()),'held_attempts':len(z),'held_manual_transition':int(z.manual_event.sum()),'held_detector_transition':int(z.detector_event.sum()),'held_manual_agreement':int((z.manual_event==z.detector_event).sum()),'first_ON_within_manual_onset_interval':int(z.onset_interval_match.sum()),'held_timing':timing,'all_episode_frames':int(p.frames.sum()),'tables':tables,'annotation_sha256':digest(ann),'previous_episode_table_sha256':digest(prev/'study/results/episodes.csv'),'previous_predictions_sha256':digest(prev/'study/results/predictions.csv')}
 (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
 z.sort_values('clip').to_csv(out/'held_comparison.csv',index=False)
 p.sort_values('clip').to_csv(out/'all_events_with_publisher_labels.csv',index=False)
 print(json.dumps({k:v for k,v in results.items() if k!='tables'},indent=2)); print('HELD')
 for h,t in tables['held_28'].items():
  print(h,{k:[v[s]['approved'] for s in ['success','fail','unstable']] for k,v in t.items()})
 print('HELD counts',z.outcome.value_counts().to_dict());print('ALL count',p.outcome.value_counts().to_dict())
 print('DISAGREEMENTS',z[((z.outcome=='success')!=z.detector_event)][['clip','episode_index','outcome','right_confirm_frame']].to_dict('records'))
 print('ALL', {h:{m:[v[s]['approved'] for s in ['success','fail','unstable']] for m,v in t.items()} for h,t in tables['all_33'].items()})
if __name__=='__main__':main()
