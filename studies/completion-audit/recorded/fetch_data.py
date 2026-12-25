"""Fetch only the three pinned archives (~81 MB) and check digests."""
import argparse,hashlib,pathlib,urllib.request
from audit import REV,FILES
p=argparse.ArgumentParser();p.add_argument('directory',type=pathlib.Path);a=p.parse_args();a.directory.mkdir(parents=True,exist_ok=True)
for name,expected in FILES.items():
 path=a.directory/(name+'.zip')
 if not path.exists():
  uri=f'https://huggingface.co/datasets/haosulab/ManiSkill_Demonstrations/resolve/{REV}/demos/{name}.zip'
  tmp=path.with_suffix('.download')
  print('Fetching',name,flush=True)
  urllib.request.urlretrieve(uri,tmp);tmp.rename(path)
 if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise SystemExit(f'Digest mismatch: {path}')
 print('Verified',path)
