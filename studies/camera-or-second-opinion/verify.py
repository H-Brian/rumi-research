"""Standard-library audit of all confusion counts, paired changes, and advance rules."""
import csv,hashlib,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(name):
    with (ROOT/name).open() as f:return list(csv.DictReader(f))
def digest(name):
    return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
def run():
    assert digest('PLAN.md')==(ROOT/'PLAN.sha256').read_text().split()[0]
    score=json.loads((ROOT/'results.json').read_text())
    rows=read('logistic.csv')
    assert len(rows)==140 and len({x['episode'] for x in rows})==140
    integrity=read('integrity.csv')
    assert {x['episode'] for x in rows}=={x['episode'] for x in integrity}
    for key in ('front_sha256','top_sha256','pair_sha256','front_small','top_small'):
        assert len({x[key] for x in integrity})==140
    tasks=sorted({a['task_id'] for a in rows})
    policies=sorted({a['policy'] for a in rows})
    assert len(tasks)==2 and len(policies)==7
    for k in ['256','500']:
        src=read(f'review{k}.csv')
        records={(v['episode'],v['view']):v for v in src}
        assert len(records)==len(src)==(282 if k=='256' else 114)
        for q in tasks:
            for role in ['neutral','skeptic']:
                assert float(records['gray',q][role+'_margin'])==score[k]['gray'][q][role]
        for split,num in [('fresh',2),('reference',3)]:
            if split=='reference' and k=='500':continue
            group=[x for x in rows if x['split']==split]
            for q in tasks:
                for policy in policies:
                    for y in ['0','1']:
                        assert sum(x['task_id']==q and x['policy']==policy and x['y']==y for x in group)==num
            table=[]
            for x in group:
                f,t,b=[float(x[v+'_prob']) for v in ('front','top','pair')]
                assert all(0<=z<=1 for z in (f,t,b))
                pred={'front':f>=.5,'overhead_only':t>=.5,'both_must_pass':min(f,t)>=.5,'front_060':f>=.6,'two_cameras':b>=.5}
                for v in ('front','top'):
                    rec=records[x['episode'],v]
                    assert rec['task']==x['task_id']
                    for role in ('neutral','skeptic'):
                        val=float(rec[role+'_margin'])
                        assert math.isfinite(val)
                        name=role+'_'+v
                        pred['reader_'+name]=val>0
                        pred[name]=val>0 and f>=.5
                table.append((x,int(x['y']),pred))
            block=score[k][split]
            for cell in ['all']+tasks+policies:
                sub=[(y,p) for x,y,p in table if cell in ('all',x['task_id'],x['policy'])]
                assert set(pred)==set(block[cell])
                for method,z in block[cell].items():
                    hit=sum(q[method] and y for y,q in sub)
                    miss=sum(y for y,q in sub)-hit
                    false=sum(q[method] for y,q in sub)-hit
                    save=sum(q[method]==y and q['front']!=y for y,q in sub)
                    lose=sum(q[method]!=y and q['front']==y for y,q in sub)
                    assert z==dict(n=len(sub),failures=len(sub)-hit-miss,successes=hit+miss,
                        correct=len(sub)-false-miss,wrong_approvals=false,misses=miss,
                        fixed_vs_front=save,broke_vs_front=lose,approvals=hit+false), (cell,method)
            for key,z in block['paired'].items():
                a,b=key.split(' vs ')
                pairs=[(q[a]==y,q[b]==y) for x,y,q in table]
                assert z==dict(first_only=pairs.count((True,False)),second_only=pairs.count((False,True)),
                    both_right=pairs.count((True,True)),both_wrong=pairs.count((False,False)))
            if split=='fresh':
                base=block['all']['front']
                assert block['floor']==(base['wrong_approvals']<3)
                for method,z in block['all'].items():
                    if method.startswith('reader_'):continue
                    passed=z['wrong_approvals']+3<=base['wrong_approvals'] and z['misses']<=base['misses']+1
                    passed=passed and all(block[q][method]['correct']>=block[q]['front']['correct'] for q in tasks)
                    assert passed==(method in block['advance'])
                assert block['camera_preference']==('two_cameras' in block['advance'] and
                    block['all']['two_cameras']['correct']-block['all']['neutral_front']['correct']>=3)
            print(k,split,len(group),'attempts,',len(pred),'rules,',len(block['paired']),'paired comparisons verified')
    print('All counts and decision checks passed.')
if __name__=='__main__':run()
