import concurrent.futures,time,pandas as pd
from fetch import fetch,ROOT
s=pd.read_csv(ROOT/'sample.csv')
jobs=sorted(set([('robo',v) for col in ['front_file','top_file'] for v in s[col]]+[('native',v) for v in s.data_file]))
t=time.monotonic(); fail=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as p:
    fs={p.submit(fetch,*job):job for job in jobs}
    for i,f in enumerate(concurrent.futures.as_completed(fs),1):
        try: f.result()
        except Exception as e: fail.append((fs[f],str(e)))
        if i%20==0 or i==len(jobs):print(f'{i}/{len(jobs)} done, errors {len(fail)}, elapsed {time.monotonic()-t:.1f}s',flush=True)
print(fail)
