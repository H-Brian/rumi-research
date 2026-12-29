"""Optional downloader for four public, pinned inputs. No signing in or uploads."""
from pathlib import Path
from urllib.request import urlopen
from hashlib import sha256

base='https://raw.githubusercontent.com/'
pinch=base+'CyberOrigin2077/CyberStudio/a2e99a60cf0aef9705c2c4a3762cd70fcf099c88/CyberAgent/cyberstudio/play/levels/pinch/'
inputs={
    'pinch':(pinch,{
        'level.json':'358e2c4bc8ed991dac767f61cb110761b0ca34a54e7508f398e90b02591b0467',
        'model.xml':'aef6c93506afa1ac3fcb4712159d205518723e7c341832a20b13d0471c3d5dc8',
        'reference.json':'a04a66e40043e91777595cb197bcc2dfa735b15a9b495caf5882734652da79e6',
        'entries/random-search.json':'c2797de9502056f786145be24fff68fd57437ea4b36921953099b8a66b2a2a03'}),
}
if __name__=='__main__':
    for folder,(prefix,files) in inputs.items():
        for name,checksum in files.items():
            dest=Path(__file__).resolve().parent.parent/'inputs'/folder/name
            if dest.exists():
                data=dest.read_bytes()
            else:
                with urlopen(prefix+name,timeout=60) as response:
                    data=response.read(9_000_000)
            if sha256(data).hexdigest()!=checksum:
                raise ValueError('Unexpected data for '+str(dest))
            if not dest.exists():
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as out:out.write(data)
            print('Checked',dest,len(data))
