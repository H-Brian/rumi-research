"""Read pinned files, verify Hub LFS sha256 where supplied."""
import hashlib, json, pathlib, urllib.request, time
ROOT=pathlib.Path(__file__).resolve().parent
REPOS={k:json.loads((ROOT/f'{k}_metadata.json').read_text()) for k in ['native','robo']}
def fetch(kind,name):
    m=REPOS[kind]; info=next(x for x in m['siblings'] if x['rfilename']==name)
    path=ROOT/'cache'/kind/name
    path.parent.mkdir(parents=True,exist_ok=True)
    sha=(info.get('lfs') or {}).get('sha256')
    def verify(p):
        if info.get('size') is not None and p.stat().st_size!=info['size']: raise ValueError(f'bad size {p}')
        if sha and hashlib.sha256(p.read_bytes()).hexdigest()!=sha: raise ValueError(f'bad sha256 {p}')
        return p
    if path.exists(): return verify(path)
    url=f"https://huggingface.co/datasets/{m['id']}/resolve/{m['sha']}/{urllib.parse.quote(name,safe='/')}"
    for i in range(3):
        try:
            with urllib.request.urlopen(url,timeout=40) as r:
                tmp=path.with_suffix(path.suffix+'.partial')
                with tmp.open('wb') as f:
                    while (b:=r.read(1024*1024)): f.write(b)
            verify(tmp);tmp.rename(path);return path
        except Exception as e:
            if i==2: raise
            time.sleep(i+1)
if __name__=='__main__':
    import concurrent.futures
    requests=[('native','meta/episodes/chunk-000/file-000.parquet'),('native','meta/info.json'),('native','meta/tasks.parquet'),('robo','so101/train-00000-of-00001.parquet')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for p in pool.map(lambda x: fetch(*x),requests): print(p,p.stat().st_size)
