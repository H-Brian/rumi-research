import argparse,json,pathlib
import pandas as pd
def main():
 a=argparse.ArgumentParser();a.add_argument('--root',default='visual-robustness');a.add_argument('--previous',default='coffee-vision');args=a.parse_args()
 root=pathlib.Path(args.root);prev=pathlib.Path(args.previous);x=pd.read_csv(root/'results/stress_events.csv');ann=pd.read_csv(prev/'study/visual_annotations.csv');labels=pd.read_csv(prev/'results/held_comparison.csv')[['clip','outcome','right_confirm_frame']];x=x.merge(ann[['clip','first_lit_s']],on='clip',how='inner',validate='many_to_one').merge(labels,on='clip',validate='many_to_one');x['ref_event']=x.first_lit_s.notna();x.loc[x.scenario=='stale_lit_patch','ref_event']=False;x['approved']=x.confirm_frame.notna()
 assert len(x)==28*18*5 and x.run.nunique()==12
 rows=[]
 for (s,m),y in x.groupby(['scenario','method'],sort=False):
  pos=y.ref_event;neg=~pos;app=y.approved
  rows.append(dict(scenario=s,method=m,reference_events=int(pos.sum()),no_event=int(neg.sum()),observed_confirmed=int((app&pos).sum()),false_confirmed=int((app&neg).sum()),unknown_or_missed=int((~app&pos).sum()),initial_unresolved=int((y.state=='initial_unresolved').sum()),registration_unknown=int((y.state=='registration_unknown').sum()),by_90=int((pos&app&(y.confirm_frame<90)).sum()),by_120=int((pos&app&(y.confirm_frame<120)).sum()),publisher_fail_approved=int(((y.outcome=='fail')&app).sum()),publisher_unstable_approved=int(((y.outcome=='unstable')&app).sum())))
 s=pd.DataFrame(rows);s.to_csv(root/'results/stress_summary.csv',index=False)
 ref=x[(x.scenario=='identity')&(x.method=='fixed_absolute')];print('identity binary agreement with prior',(ref.approved==ref.right_confirm_frame.notna()).sum(),len(ref),'max timing frame diff',((ref.confirm_frame-ref.right_confirm_frame).abs().max()))
 print(s.pivot(index='scenario',columns='method',values='observed_confirmed').to_string())
 print('false');print(s.pivot(index='scenario',columns='method',values='false_confirmed').to_string())
 print('unknown due registration or initial');print(s.assign(unknown=s.initial_unresolved+s.registration_unknown).pivot(index='scenario',columns='method',values='unknown').to_string())
 print('aggregated stress (not independent trials)')
 ss=s[~s.scenario.isin(['identity','stale_lit_patch'])].groupby('method').agg({'observed_confirmed':'sum','reference_events':'sum','false_confirmed':'sum','no_event':'sum','unknown_or_missed':'sum','initial_unresolved':'sum','registration_unknown':'sum'})
 print(ss)
 (root/'results/stress_results.json').write_text(json.dumps({'held_clips':28,'held_runs':12,'synthetic_conditions':18,'reference_events':12,'reference_no_events':16,'identity_agreement':int((ref.approved==ref.right_confirm_frame.notna()).sum()),'identity_max_timing_diff_frames':float((ref.confirm_frame-ref.right_confirm_frame).abs().max()),'comparisons':rows,'aggregate_only_repeated_conditions':ss.reset_index().to_dict('records')},indent=2)+'\n')
if __name__=='__main__':main()
