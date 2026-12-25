"""Evaluate adaptive second marker experiment, using distinct fresh scenes."""
import argparse,json,pathlib
import numpy as np,pandas as pd
from retreat_vision import retreat_tracks,score
ROOT=pathlib.Path('marker-lift');METHODS=['online_dwell','wait_05_then_dwell','visual_clearance_dwell']
def main():
 p=argparse.ArgumentParser();p.add_argument('--split',choices=['dev','held'],required=True);args=p.parse_args()
 split=args.split;prefix='retreat_'+split
 rows=[];poses=[];episodes=[]
 for f in sorted((ROOT/'input'/('retreat-'+split)).glob('*.json')):
    x=json.loads(f.read_text());sm=x['summary'];ref=x['reference'];tr=retreat_tracks(x['observations']);assert len(ref)==len(tr)==76
    ep=sm['config']+'-'+sm['case'];episodes.append(sm)
    for a,r in zip(tr,ref):
        row=dict(episode=ep,config=sm['config'],case=sm['case'],t=a['t'],ref_x=r['x'],ref_y=r['y'],ref_z=r['z'],ref_released=r['released'],ref_stable=r['stable'],ref_pad_contact=r['pad_contact'],ref_lifted=r['lifted'],ref_good=r['placement_good'],grasp_command=r['grasp_command'],open_command=r['open_command'],estimated_clearance_z=a['clearance_z'])
        for k in ('x','y','z','tilt','tag_err','anchor_err'):row['object_'+k]=a['online'][k] if a['online'] else None
        for i,k in enumerate(('x','y','z')):row['gripper_marker_'+k]=a['grip_marker'][i] if a['grip_marker'] is not None else None
        poses.append(row)
    for m in METHODS:
        a=score(tr,m);i=a['first_index']
        rows.append(dict(episode=ep,config=sm['config'],case=sm['case'],truth=sm['truth'],first_true_lift=sm['first_true_lift'],first_true_stable=sm['first_true_stable'],method=m,first_confirmation=a['first'],ever_confirmed=a['ever_confirmed'],final_confirmed=a['final_confirmed'],first_while_true_stable=ref[i]['stable'] if i is not None else None,first_while_actual_release=ref[i]['released'] if i is not None else None,first_while_pad_contact=ref[i]['pad_contact'] if i is not None else None,revocations=a['revocations'],final_status=a['final_status'],observed_lift=a['observed_lift'],unknown_frames=a['unknown_frames']))
 p=pd.DataFrame(rows);p.to_csv(ROOT/'results'/f'{prefix}_decisions.csv',index=False);pd.DataFrame(poses).to_csv(ROOT/'results'/f'{prefix}_poses.csv',index=False);pd.DataFrame(episodes).to_csv(ROOT/'results'/f'{prefix}_episodes.csv',index=False)
 stats=[]
 for m,y in p.groupby('method',sort=False):
    pos=y.truth;neg=~pos
    delays=y.loc[pos&y.ever_confirmed,'first_confirmation']-y.loc[pos&y.ever_confirmed,'first_true_stable']
    stats.append(dict(method=m,n=len(y),true_success=int(pos.sum()),true_non_success=int(neg.sum()),ever_true=int((pos&y.ever_confirmed).sum()),ever_false=int((neg&y.ever_confirmed).sum()),final_true=int((pos&y.final_confirmed).sum()),final_false=int((neg&y.final_confirmed).sum()),first_not_yet_stable=int(((y.first_while_true_stable==False)&y.ever_confirmed).sum()),first_not_released=int(((y.first_while_actual_release==False)&y.ever_confirmed).sum()),revoked_false=int((neg&y.ever_confirmed&~y.final_confirmed).sum()),unknown_final=int((y.final_status=='unknown_marker_or_pose').sum()),median_delay_success_s=float(delays.median()) if len(delays) else None))
 z=pd.DataFrame(stats);z.to_csv(ROOT/'results'/f'{prefix}_summary.csv',index=False);print(z.to_string(index=False));print(p.groupby(['case','method']).agg(truth=('truth','sum'),ever=('ever_confirmed','sum'),final=('final_confirmed','sum')).to_string())
 (ROOT/'results'/f'{prefix}_summary.json').write_text(json.dumps({'split':split,'n_episodes':len(episodes),'methods':stats,'configurations':sorted(set(s['config'] for s in episodes))},indent=2)+'\n')
if __name__=='__main__':main()
