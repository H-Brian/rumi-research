"""Verify every public input, downloading only absent files into cache/."""
import hashlib, json, time, urllib.parse, urllib.request, concurrent.futures, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def get(x):
    model=x['kind'] in ('256','500')
    root=ROOT/'cache'/x['kind']
    path=root/x['path']
    assert path.resolve().is_relative_to(root.resolve())
    path.parent.mkdir(parents=True,exist_ok=True)
    u='https://huggingface.co/'+('' if model else 'datasets/')+x['repository']+'/resolve/'+x['revision']+'/'+urllib.parse.quote(x['path'])
    def verify(p):
        assert p.stat().st_size==x['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'], x['path']
    if path.exists():
        verify(path)
        return
    tmp=path.with_suffix(path.suffix+'.partial')
    for attempt in range(4):
        try:
            with urllib.request.urlopen(u,timeout=300) as r, tmp.open('wb') as out:
                while b:=r.read(1024*1024):out.write(b)
            verify(tmp)
            tmp.replace(path)
            return
        except Exception:
            if attempt==3:raise
            time.sleep(3*(attempt+1))
def check(file):
    items=json.loads((ROOT/file).read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=8 if file=='data.json' else 3) as pool:
        list(pool.map(get,items))
    print('verified',file,len(items),'files',sum(x['bytes'] for x in items),'bytes')
if __name__=='__main__':
    for name in sys.argv[1:] or ['data.json','models.json']:check(name)
