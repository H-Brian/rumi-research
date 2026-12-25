"""Download pinned small metadata and 50 parquet files; video download is optional separate script."""
import json,urllib.request,concurrent.futures,pathlib,hashlib
ROOT=pathlib.Path(__file__).parent;out=ROOT/'exylos';out.mkdir(exist_ok=True)
BASE='https://huggingface.co/datasets/ExylosAi/pick_and_place_sample/resolve/c28315b295edc0cc2a61bf1b39b72eed4a88a849/'
def get(name):
 p=out/name
 if not p.exists():
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(urllib.request.urlopen(BASE+name,timeout=45).read())
 return name,hashlib.sha256(p.read_bytes()).hexdigest()
for f in ['annotations.json','info.json','README.md','episodes.jsonl']:get(f)
a=json.loads((out/'annotations.json').read_text())['episodes']
with concurrent.futures.ThreadPoolExecutor(8) as pool:
 actual=dict(pool.map(get,['data/chunk-000/'+x['episode_id']+'.parquet' for x in a]))
expected=json.loads((ROOT/'results/external_state.json').read_text())['manifest']
assert actual==expected,'Dataset bytes differ from pinned study.'
print('50 parquet inputs verified')
