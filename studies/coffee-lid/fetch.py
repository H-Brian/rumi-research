"""Optional dependency setup. Downloads the five named GitHub archives only on explicit invocation."""
from pathlib import Path
import hashlib,subprocess,tarfile
root=Path(__file__).resolve().parent
hashes={name:sha for sha,name in [line.split() for line in (root/'archives.sha256').read_text().splitlines()]}
(root/'src').mkdir(exist_ok=True)
(root/'work').mkdir(exist_ok=True)
for row in (root/'sources.txt').read_text().splitlines():
    project,repo,ref=row.split()
    archive=f'work/{project}.tgz'
    dest=root/archive
    if not dest.exists():
        url=f'https://codeload.github.com/{repo}/tar.gz/{ref}'
        print('Fetching',repo,ref,flush=True)
        tmp=dest.with_suffix('.partial')
        subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','2','--proto','=https',url,'-o',str(tmp)],check=True)
        tmp.replace(dest)
    h=hashlib.sha256()
    with dest.open('rb') as inp:
        for buf in iter(lambda:inp.read(1024*1024),b''):h.update(buf)
    if h.hexdigest()!=hashes[archive]:raise RuntimeError(f'Unexpected archive for {project}. Check for a repacked tarball before using this source.')
    target=root/'src'/project
    if target.exists():raise FileExistsError(f'Refusing to overwrite {target}')
    with tarfile.open(dest,'r:gz') as z:
        prefix=z.getnames()[0].split('/')[0]
        if not prefix.endswith(ref) or not all(p.split('/')[0]==prefix for p in z.getnames()):raise ValueError(prefix)
        z.extractall(root/'src',filter='data')
        (root/'src'/prefix).rename(target)
