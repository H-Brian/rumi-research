"""Decode all frames, ensure 20 fps and agreement with native frame counts."""
import subprocess as sp, json, time, concurrent.futures, hashlib
import numpy as np
import pandas as pd
from select_sample import CACHE,ROOT,cohort
from get_inputs import check
OUT=CACHE/'endpoints'
def run(cmd):
    result=sp.run(cmd,check=True,stdout=sp.PIPE,stderr=sp.PIPE,timeout=120)
    if result.stderr:raise ValueError(result.stderr[:500])
    return result.stdout
def read(path,n):
    p=str(CACHE/'robo'/path)
    s=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,avg_frame_rate,r_frame_rate','-of','json',p]))['streams'][0]
    assert s['r_frame_rate']==s['avg_frame_rate']=='20/1'
    def video(f):
        raw=run(['ffmpeg','-nostdin','-v','error','-threads','1','-i',p,'-map','0:v:0','-an','-sn',
            '-vf',f,'-filter_threads','1','-vsync','0','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
        return np.frombuffer(raw,np.uint8)
    small=video('scale=32:32:flags=area').reshape(-1,32,32,3)
    assert len(small)==n
    large=video(f'select=eq(n\\,{n-1})').reshape(s['height'],s['width'],3)
    return small[-1],large
def extract(row):
    t=time.perf_counter()
    data={}; result={'episode':row.episode,'frames':row.length}
    for v in ['front','top']:
        s,m=read(getattr(row,v),row.length)
        data[v]=m
        data[v+'_32']=s
        result[v+'_sha256']=hashlib.sha256(m.tobytes()).hexdigest()
        result[v+'_small']=hashlib.sha256(s.tobytes()).hexdigest()
    result['pair_sha256']=hashlib.sha256(data['front_32'].tobytes()+data['top_32'].tobytes()).hexdigest()
    np.savez(OUT/f'{row.episode}.npz',**data)
    return result,time.perf_counter()-t
if __name__=='__main__':
    check('data.json')
    s=cohort()
    OUT.mkdir(exist_ok=True)
    start=time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        results,times=zip(*pool.map(extract,s.itertuples(index=False)))
    d=pd.DataFrame(results)
    for c in d.columns[2:]:
        print(c,'duplicates',int(d[c].duplicated().sum()))
        assert d[c].is_unique
    assert not set(d.front_sha256)&set(d.top_sha256)
    d.to_csv(ROOT/'integrity.csv',index=False)
    print('episodes',len(d),'decoded frames',2*d.frames.sum(),'elapsed',round(time.perf_counter()-start,3),
        'median concurrent pair time (s)',round(float(np.median(times)),4))
