"""Fetch only the pinned small tabular data from the public source, no media."""
import argparse, hashlib, json, pathlib, urllib.request, time
PIN='eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d'
REPO='nevertmr/so101_coffee_rollouts'
SOURCES={'labels.csv':'episode_labels.csv','data.parquet':'data/chunk-000/file-000.parquet','episodes.parquet':'meta/episodes/chunk-000/file-000.parquet','info.json':'meta/info.json','tasks.parquet':'meta/tasks.parquet'}
def main():
 a=argparse.ArgumentParser();a.add_argument('--out',type=pathlib.Path,default=pathlib.Path('input'));args=a.parse_args();args.out.mkdir(parents=True,exist_ok=True)
 manifest={'repo':REPO,'revision':PIN,'files':{}}
 budget=10_000_000
 for name,p in SOURCES.items():
  url=f'https://huggingface.co/datasets/{REPO}/resolve/{PIN}/{p}'
  dest=args.out/name
  if not dest.exists():
   for i in range(3):
    try:
     req=urllib.request.Request(url,headers={'User-Agent':'Nightbench-offline-pilot/1.0'}); r=urllib.request.urlopen(req,timeout=50); b=r.read(budget+1)
     if len(b)>budget:raise ValueError('download budget exceeded')
     dest.write_bytes(b);break
    except Exception as e:
     if i==2:raise
     print('retry',name,type(e).__name__,flush=True);time.sleep(1)
  b=dest.read_bytes();budget-=len(b)
  if budget<0:raise ValueError('budget exceeded')
  manifest['files'][name]={'source_path':p,'url':url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
  print(name,len(b),manifest['files'][name]['sha256'],flush=True)
 (args.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
if __name__=='__main__': main()
