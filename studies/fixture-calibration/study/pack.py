"""Compact archived corner data; fresh state + original/expanded corners; dependency previous study logs."""
import pathlib,json,gzip,hashlib
root=pathlib.Path('fixture-calibration');out=root/'publish/studies/fixture-calibration/logs';out.mkdir(parents=True,exist_ok=True)
manifest=[]
for split in ('fresh','archived'):
 files=sorted((root/'rendered'/split/'bullet').glob('*.json'));assert len(files)==(40 if split=='fresh' else 100)
 for config in sorted({f.stem.split('-')[0] for f in files}):
  group=[f for f in files if f.stem.startswith(config+'-')]
  # Partition by renderer so each blob remains small; only store fresh physics reference once.
  for engine in ('bullet','mujoco'):
   g=out/f'{split}-{config}-{engine}.jsonl.gz'
   with g.open('wb') as raw:
    with gzip.GzipFile(fileobj=raw,mode='wb',mtime=0) as z:
     for p in group:
      a=json.loads(p.read_text());b=json.loads((root/'rendered'/split/engine/p.name).read_text())
      assert a['summary']==b['summary'] and a['reference']==b['reference']
      row=dict(summary=b['summary'],expanded=b['expanded'])
      if split=='fresh':
       row['original']=b['original']
       if engine=='bullet':row['reference']=a['reference']
      z.write((json.dumps(row,separators=(',',':'))+'\n').encode())
   manifest.append(dict(path=g.name,count=len(group),sha256=hashlib.sha256(g.read_bytes()).hexdigest(),bytes=g.stat().st_size,split=split,renderer=engine))
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('archives',len(manifest),'bytes',sum(f['bytes'] for f in manifest))
