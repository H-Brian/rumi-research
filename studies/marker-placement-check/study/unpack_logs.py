"""Unpack compact raw RGB corner observations and simulator reference logs for scoring."""
import argparse,json,pathlib,gzip,hashlib
p=argparse.ArgumentParser();p.add_argument('logs',type=pathlib.Path);p.add_argument('--root',type=pathlib.Path,default=pathlib.Path('marker-lift'));a=p.parse_args()
for row in json.loads((a.logs/'manifest.json').read_text()):
    b=(a.logs/row['name']).read_bytes();assert hashlib.sha256(b).hexdigest()==row['sha256'];raw=gzip.decompress(b);assert hashlib.sha256(raw).hexdigest()==row['raw_sha256']
    out=a.root/'input'/row['split'];out.mkdir(parents=True,exist_ok=True)
    lines=raw.splitlines();assert len(lines)==row['episodes']
    for line in lines:
        q=json.loads(line);s=q['summary'];dst=out/(s['config']+'-'+s['case']+'.json');dst.write_bytes(line)
