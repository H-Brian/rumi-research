"""Analyze RGB-only estimate tracks, then join to physics reference. No held tuning."""
import argparse,json,pathlib,csv,math,statistics
import numpy as np,pandas as pd
from sim import GOAL,FPS
from vision import calibrate,tracks
ROOT=pathlib.Path('marker-lift')
METHODS=['grasp_command','open_command','fixed_snapshot','fixed_dwell','online_snapshot','online_dwell','online_dwell_release_oracle']
def candidate(rows,method,ref=None):
    first=None;first_idx=None;prev=False;revocations=0;lift_count=0;lift=False;win=[];statuses=[]
    for i,a in enumerate(rows):
        if method in ('grasp_command','open_command'):
            state='confirmed' if a[method] else 'waiting';confirm=a[method]
        else:
            key=method.split('_')[0];p=a[key]
            if p and p['z']>=.125:lift_count+=1
            else:lift_count=0
            if lift_count>=3:lift=True
            good=(p is not None and lift and a['open_command'] and abs(p['x']-GOAL[0])<=.036 and abs(p['y']-GOAL[1])<=.036 and abs(p['z']-GOAL[2])<=.020 and p['tilt']<=25)
            if method=='online_dwell_release_oracle':
                assert ref is not None;good=good and ref[i]['released']
            if good:
                win.append([p['x'],p['y'],p['z']])
                if len(win)>21:win=win[-21:]
                enough='snapshot' in method or (len(win)==21 and np.max(np.ptp(win,axis=0))<=.020)
                confirm=bool(enough);state='confirmed' if confirm else 'waiting_dwell'
            else:
                win=[];confirm=False
                state='unknown_marker_or_pose' if p is None else ('waiting_lift' if not lift else ('waiting_open_command' if not a['open_command'] else 'geometry_or_release_not_confirmed'))
        if confirm and first is None:first=a['t'];first_idx=i
        if prev and not confirm:revocations+=1
        prev=confirm;statuses.append(state)
    return dict(first=first,first_index=first_idx,final_confirmed=bool(prev),ever_confirmed=first is not None,revocations=revocations,final_status=statuses[-1],observed_lift=lift if method not in ('grasp_command','open_command') else None,unknown_frames=sum(s=='unknown_marker_or_pose' for s in statuses),states=statuses)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--split',choices=['dev','held'],required=True);args=ap.parse_args();split=args.split;root=ROOT
 nom_src=json.loads((root/'input/dev/D0-normal.json').read_text());nom=calibrate(nom_src['observations'][0]['ids']);assert nom
 results=[];poses=[];episodes=[]
 for f in sorted((root/'input'/split).glob('*.json')):
    x=json.loads(f.read_text());s=x['summary'];ref=x['reference'];o=x['observations'];tr=tracks(o,nom);assert len(ref)==len(tr)==76
    ep=s['config']+'-'+s['case'];episodes.append(s)
    for i,(v,r) in enumerate(zip(tr,ref)):
       row={'episode':ep,'config':s['config'],'case':s['case'],'t':v['t'],'tgt_id_visible':5 in [int(q) for q in v['detected']],'anchor_count':v['anchors'],'ref_x':r['x'],'ref_y':r['y'],'ref_z':r['z'],'ref_tilt':r['tilt'],'ref_stable':r['stable'],'ref_actual_release':r['released'],'ref_pad_contact':r['pad_contact'],'ref_speed':r['speed'],'ref_angspeed':r['angspeed'],'ref_lifted':r['lifted'],'ref_good':r['placement_good'],'grasp_command':r['grasp_command'],'open_command':r['open_command']}
       for k in ('online','fixed'):
        for attr in ('x','y','z','tilt','tag_err','anchor_err'): row[k+'_'+attr]=v[k][attr] if v[k] else None
       poses.append(row)
    for m in METHODS:
        q=candidate(tr,m,ref if 'oracle' in m else None);i=q['first_index']
        results.append(dict(episode=ep,config=s['config'],case=s['case'],truth=s['truth'],first_true_lift=s['first_true_lift'],first_true_stable=s['first_true_stable'],method=m,first_confirmation=q['first'],ever_confirmed=q['ever_confirmed'],final_confirmed=q['final_confirmed'],first_while_true_stable=ref[i]['stable'] if i is not None else None,first_while_actual_release=ref[i]['released'] if i is not None else None,first_while_pad_contact=ref[i]['pad_contact'] if i is not None else None,revocations=q['revocations'],final_status=q['final_status'],observed_lift=q['observed_lift'],unknown_frames=q['unknown_frames']))
 p=pd.DataFrame(results);p.to_csv(root/'results'/f'{split}_decisions.csv',index=False)
 pd.DataFrame(poses).to_csv(root/'results'/f'{split}_poses.csv',index=False)
 pd.DataFrame(episodes).to_csv(root/'results'/f'{split}_episodes.csv',index=False)
 out=[]
 for m,y in p.groupby('method',sort=False):
    pos=y.truth;neg=~pos
    out.append(dict(method=m,n=len(y),true_success=int(pos.sum()),true_non_success=int(neg.sum()),ever_true=int((pos&y.ever_confirmed).sum()),ever_false=int((neg&y.ever_confirmed).sum()),final_true=int((pos&y.final_confirmed).sum()),final_false=int((neg&y.final_confirmed).sum()),first_not_yet_stable=int(((y.first_while_true_stable==False)&y.ever_confirmed).sum()),first_not_released=int(((y.first_while_actual_release==False)&y.ever_confirmed).sum()),revoked_false=int((neg&y.ever_confirmed&~y.final_confirmed).sum()),unknown_final=int((y.final_status=='unknown_marker_or_pose').sum())))
 summary=pd.DataFrame(out);summary.to_csv(root/'results'/f'{split}_summary.csv',index=False);print(summary.to_string(index=False));print('per case:');print(p.groupby(['case','method']).agg(truth=('truth','sum'),ever=('ever_confirmed','sum'),final=('final_confirmed','sum')).to_string())
 (root/'results'/f'{split}_summary.json').write_text(json.dumps({'split':split,'n_episodes':len(episodes),'methods':out,'nominal_pose':{'rotation':nom[0].tolist(),'translation':nom[1].tolist(),'reproj_error_px':nom[2]},'configurations':sorted(set(s['config'] for s in episodes))},indent=2)+'\n')
if __name__=='__main__':main()
