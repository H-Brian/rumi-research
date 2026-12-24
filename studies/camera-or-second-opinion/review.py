"""Paired independent and skeptical checks on identical images. No labels to the VLM."""
import csv,sys,time,hashlib
import numpy as np
import pandas as pd
from reader import Reader, PROMPTS, QUESTIONS
from select_sample import ROOT,CACHE,cohort

def t():
    return np.array([time.perf_counter(),time.process_time()])
def review(k, resume=False):
    d=pd.read_csv(ROOT/'integrity.csv').set_index('episode')
    s=cohort().sort_values(['split','hash'])
    assert len(d)==140 and set(d.index)==set(s.episode)
    if k=='500':s=s[s.split=='fresh']
    start=t()
    m=Reader(k)
    print('loaded',k,t()-start,flush=True)
    path=ROOT/('review'+k+'.csv')
    times=ROOT/('time'+k+'.csv')
    done=set()
    if resume and path.exists():
        done={(row['episode'],row['view']) for row in csv.DictReader(path.open())}
    with path.open('a' if done else 'w') as pf, times.open('a' if done else 'w') as tf:
        p=csv.writer(pf,lineterminator='\n')
        w=csv.writer(tf,lineterminator='\n')
        if not done:
            p.writerow(['episode','view','task','tokens','neutral_margin','skeptic_margin'])
            w.writerow(['episode','view','encode_s','encode_cpu_s','neutral_s','neutral_cpu_s','skeptic_s','skeptic_cpu_s'])
        def emit(e,v,q,x):
            if (str(e),v) in done:return
            a=t()
            z=m.image(x)
            b=t()
            neutral=m.read(z,q,'neutral')
            c=t()
            skeptic=m.read(z,q,'skeptic')
            end=t()
            w.writerow([e,v,*np.round(np.r_[b-a,c-b,end-c],7)])
            tf.flush()
            p.writerow([e,v,q,m.ids[q,'neutral'].size,neutral,skeptic])
            pf.flush()
        for q in QUESTIONS:emit('gray',q,q,np.full((512,512,3),128,np.uint8))
        for i,r in enumerate(s[['episode','task_id']].itertuples(index=False),1):
            with np.load(CACHE/'endpoints'/f'{r.episode}.npz') as f:
                for view in ['front','top']:
                    x=f[view]
                    assert hashlib.sha256(x.tobytes()).hexdigest()==d.loc[r.episode,view+'_sha256']
                    emit(r.episode,view,r.task_id,x)
            if i%5==0 or i==len(s):print(k,i,'of',len(s),'wall,cpu',np.round(t()-start,2),flush=True)
if __name__=='__main__':review(sys.argv[1],'--resume' in sys.argv)
