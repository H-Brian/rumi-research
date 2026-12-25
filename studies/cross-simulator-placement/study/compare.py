"""Frozen scorer and paired truth; compare to archived MuJoCo trial logs."""
import pathlib,json,argparse,csv,collections
from retreat_vision import retreat_tracks,score
ROOT=pathlib.Path('cross-simulator')
METHODS=['online_dwell','wait_05_then_dwell','visual_clearance_dwell']
def report(split):
    rows=[];pairs=[]
    for f in sorted((ROOT/'input'/split).glob('*.json')):
        a=json.loads(f.read_text());b=json.loads((pathlib.Path('marker-lift/input')/('retreat-'+split)/f.name).read_text())
        x,y=a['summary'],b['summary'];assert x['seed']==y['seed'] and x['case']==y['case'];pairs.append(dict(episode=f.stem,case=x['case'],bullet=x['truth'],mujoco=y['truth'],bullet_first_stable=x['first_true_stable'],mujoco_first_stable=y['first_true_stable']))
        replay=ROOT/'replay'/split/f.name
        sources=[('Bullet',a),('MuJoCo',b)]+([('Bullet_MuJoCo_RGB',json.loads(replay.read_text()))] if replay.exists() else [])
        for engine,obj in sources:
            tr=retreat_tracks(obj['observations']);truth=obj['summary']['truth']
            for method in METHODS:
                res=score(tr,method);i=res['first_index'];rows.append(dict(engine=engine,episode=f.stem,case=x['case'],method=method,truth=truth,final=res['final_confirmed'],ever=res['ever_confirmed'],revocations=res['revocations'],first=res['first'],first_released=obj['reference'][i]['released'] if i is not None else None,first_stable=obj['reference'][i]['stable'] if i is not None else None,unknown_frames=res['unknown_frames'],object_pose_frames=sum(a['online'] is not None for a in tr),gripper_pose_frames=sum(a['grip_marker'] is not None for a in tr)))
    def save(data,name):
        if data:
            with (ROOT/'results'/f'{split}_{name}.csv').open('w') as f:
                w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    save(rows,'decisions');save(pairs,'pairs')
    stats=[]
    for engine in ('Bullet','MuJoCo','Bullet_MuJoCo_RGB'):
        for method in METHODS:
            rr=[r for r in rows if r['engine']==engine and r['method']==method]
            if not rr:continue
            stats.append(dict(engine=engine,method=method,n=len(rr),truth_yes=sum(r['truth'] for r in rr),truth_no=sum(not r['truth'] for r in rr),final_true=sum(r['truth'] and r['final'] for r in rr),final_false=sum(not r['truth'] and r['final'] for r in rr),ever_false=sum(not r['truth'] and r['ever'] for r in rr),revoked_false=sum(not r['truth'] and r['ever'] and not r['final'] for r in rr),object_pose_frames=sum(r['object_pose_frames'] for r in rr),gripper_pose_frames=sum(r['gripper_pose_frames'] for r in rr)))
    save(stats,'summary'); print(json.dumps({'n_pairs':len(pairs),'truth_agreements':sum(p['bullet']==p['mujoco'] for p in pairs),'truth_by_case':{c:{'bullet':sum(p['bullet'] for p in pairs if p['case']==c),'mujoco':sum(p['mujoco'] for p in pairs if p['case']==c)} for c in sorted({p['case'] for p in pairs})},'stats':stats},indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--split',required=True);report(a.parse_args().split)
