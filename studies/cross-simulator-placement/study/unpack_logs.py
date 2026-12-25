import gzip,json,sys,pathlib,hashlib
root=pathlib.Path(sys.argv[1])
for entry in json.loads((root/'manifest.json').read_text()):
 f=root/entry['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==entry['sha256']
 split=f.name.split('-')[0];n=0
 with gzip.open(f,'rt') as fh:
  for line in fh:
   a=json.loads(line);s=a['summary'];name=s['config']+'-'+s['case']+'.json';replayed=a.pop('replayed_observations')
   for folder,obj in [('input',a),('replay',{**a,'observations':replayed})]:
    dest=pathlib.Path('cross-simulator')/folder/split;dest.mkdir(parents=True,exist_ok=True)
    (dest/name).write_text(json.dumps(obj,separators=(',',':')))
   n+=1
 assert n==entry['n']
