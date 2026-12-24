"""Decode independently packaged clips; verify episode lengths and sensor alignment."""
from pathlib import Path
import subprocess, concurrent.futures, time, numpy as np, pandas as pd, json, hashlib
from fetch import ROOT
s=pd.read_csv(ROOT/'sample.csv')
F=32; W=3*F*F
def decode(file):
    p=ROOT/'cache/robo'/file
    if not p.exists(): raise FileNotFoundError(str(p))
    # Explicitly ignore audio. No source videos included in deliverable.
    cmd=['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(p),'-map','0:v:0','-an','-sn','-vf',f'scale={F}:{F}:flags=area','-filter_threads','1','-vsync','0','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=60)
    if len(proc.stdout)%W:raise ValueError('nonintegral frame count')
    frames=np.frombuffer(proc.stdout,np.uint8).reshape(-1,W)
    rate=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=r_frame_rate,avg_frame_rate','-of','json',str(p)],timeout=15))['streams'][0]
    # Recorded files claim 20 Hz. Enforce nominal rate and report actual average.
    if rate['r_frame_rate']!='20/1' or rate['avg_frame_rate']!='20/1':raise ValueError(f'rate {rate}')
    return frames
def extract(r):
    t=time.monotonic()
    eid=int(r.episode_index)
    try:
        a=decode(r.front_file);b=decode(r.top_file)
        if not len(a)==len(b)==int(r.length):raise ValueError(f'length: native {r.length}, front {len(a)}, top {len(b)}')
        n=len(a)
        if n<=40:raise ValueError('less than 2 s')
        # 5 Hz starts at first frame and never sees future frames. Separately use
        # the last three evenly spaced samples for the endpoint persistence check.
        seq=np.arange(0,n,4); final=np.array([n-9,n-5,n-1]); ids=np.unique(np.r_[seq,final,40,n-1])
        x=np.concatenate([a[ids],b[ids]],axis=1)
        data=pd.read_parquet(ROOT/'cache/native'/r.data_file,columns=['episode_index','frame_index','observation.state'])
        d=data[data.episode_index==eid].sort_values('frame_index')
        if not np.array_equal(d.frame_index.to_numpy(),np.arange(n)):raise ValueError('native frame indices mismatch')
        state=np.stack(d['observation.state'].to_numpy())
        if state.shape!=(n,6) or not np.isfinite(state).all():raise ValueError(f'bad states {state.shape}')
        p=ROOT/'cache/features'/f'{eid}.npz';p.parent.mkdir(exist_ok=True)
        np.savez_compressed(p,indices=ids,vision=x,state=state[ids],seq=seq,final=final)
        h0=hashlib.sha256(x[np.searchsorted(ids,0)].tobytes()).hexdigest()
        h1=hashlib.sha256(x[np.searchsorted(ids,n-1)].tobytes()).hexdigest()
        return dict(episode_index=eid,status='ok',frames=n,initial_sha=h0,final_sha=h1,error='',seconds=time.monotonic()-t)
    except Exception as e:return dict(episode_index=eid,status='excluded',frames=None,initial_sha='',final_sha='',error=str(e),seconds=time.monotonic()-t)
if __name__=='__main__':
    t=time.monotonic(); results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as p:
        fs=[p.submit(extract,r) for r in s.itertuples(index=False)]
        for f in concurrent.futures.as_completed(fs):
            results.append(f.result())
            if len(results)%10==0 or len(results)==len(fs):print(len(results),sum(x['status']=='ok' for x in results),time.monotonic()-t,flush=True)
    d=pd.DataFrame(results).sort_values('episode_index')
    d.to_csv(ROOT/'decode_manifest.csv',index=False)
    print(d.status.value_counts().to_string())
    print(d[d.status!='ok'][['episode_index','error']].to_string(index=False))
