"""Fetch small pinned raw run event logs; no recorded images or raw tarballs."""
import argparse, hashlib, json, pathlib, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from fetch import PIN,REPO

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,default=pathlib.Path('input'));a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def get(i):
  name=f'coffee_new{i:02d}';path=f'runs/{name}/run_meta.json';url=f'https://huggingface.co/datasets/{REPO}/resolve/{PIN}/{path}';dest=a.out/f'{name}_meta.json'
  if not dest.exists():
   for n in range(3):
    try:
     with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Nightbench-offline-pilot/1.0'}),timeout=30) as r:b=r.read(50_001)
     if len(b)>50_000:raise ValueError('per-run cap')
     json.loads(b);dest.write_bytes(b);break
    except Exception:
     if n==2:raise
     time.sleep(1)
  b=dest.read_bytes();return name,dict(source_path=path,url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
 with ThreadPoolExecutor(max_workers=4) as pool:m=dict(pool.map(get,range(1,16)))
 assert sum(v['bytes'] for v in m.values())<750_000
 (a.out/'logs_manifest.json').write_text(json.dumps({'revision':PIN,'repo':REPO,'files':m},indent=2)+'\n');print('bytes',sum(v['bytes'] for v in m.values()))
if __name__=='__main__':main()
