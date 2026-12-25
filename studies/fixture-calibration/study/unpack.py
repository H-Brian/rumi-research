"""Rebuild scoring inputs using compact corner archives and the prior cross-simulator study unpacked."""
import pathlib,gzip,hashlib,json,sys
source=pathlib.Path(sys.argv[1]);root=pathlib.Path('fixture-calibration')
entries=json.loads((source/'manifest.json').read_text())
for ent in entries: # pack puts Bullet first for each config so physics reference is available to MuJoCo.
 f=source/ent['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==ent['sha256']
 n=0
 with gzip.open(f,'rt') as z:
  for line in z:
   a=json.loads(line);s=a['summary'];key=f"{s['config']}-{s['case']}.json";split=ent['split'];engine=ent['renderer']
   if split=='archived':
    b=json.loads((pathlib.Path('cross-simulator')/('input' if engine=='bullet' else 'replay')/'held'/key).read_text())
    assert b['summary']==s;a['reference']=b['reference'];a['original']=b['observations']
   elif engine=='mujoco':
    b=json.loads((root/'rendered'/split/'bullet'/key).read_text());assert b['summary']==s;a['reference']=b['reference']
   dest=root/'rendered'/split/engine/key;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(a,separators=(',',':')))
   n+=1
 assert n==ent['count']
