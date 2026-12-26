"""Build the offline HTML dashboard after running ../analyze.py."""
import csv,json,base64
from pathlib import Path
d=Path(__file__).resolve().parent
base='https://rumirobotics.com/research/briefs/'
repo='https://github.com/H-Brian/rumi-research/tree/main/studies/arm-transfer'
matrix=[
('Passive insertion',base+'passive-insertion/',128,3),
('Two-finger grasp',base+'contact-grasp-insertion/',128,3),
('Articulated arm','#compare',128,5),
('Known correction','#repair',48,5),
('Single-reading feedback and stress tests','#feedback',168,5),
('Initial rotation follow-up','#feedback',32,5),
('Shoulder play follow-up','#feedback',42,5)]
cells=''.join(f'<tr><th scope="row"><a href="{url}">{name}</a></th>'+f'<td>{n}</td>'*k+'<td class="empty" aria-label="Untested">—</td>'*(6-k)+'</tr>' for name,url,n,k in matrix)
options={'clean':'Clean position reading','friction35':'Friction 0.35','friction15':'Friction 0.15','delay500':'500 ms delay','delay1000':'1,000 ms delay','bias1':'+1 mm sensor bias','bias3':'+3 mm sensor bias','noise1':'1 mm sensor noise','noise3':'3 mm sensor noise','loss1':'1 mm travel loss','loss3':'3 mm travel loss','mixed':'Combined errors','yaw0':'Straight cube, varied starts','yaw15':'15° rotation, varied starts','play0':'No shoulder play','play25':'±0.25° shoulder play','play50':'±0.50° shoulder play'}
fields=''.join(f'<option value="{k}">{v}</option>' for k,v in options.items())
def num(x):
    try:return float(x) if '.' in x or 'e-' in x else int(x)
    except ValueError:return x
with (d.parent/'paired.csv').open() as f: raw=[[num(x) for x in row] for row in csv.reader(f)]
assert len(raw)==2171
s=(d/'template.html').read_text().replace('LOGO_HERE',(d/'logo.svg').read_text().replace('width="40" height="34"','width="29" height="25"'))
s=s.replace('CUBE_HERE','data:image/jpeg;base64,'+base64.b64encode((d/'cube.jpg').read_bytes()).decode()).replace('MATRIX_HERE',cells).replace('REPO_HERE',repo).replace('OPTIONS_HERE',fields)
s=s.replace('SENSITIVITY_HERE','In an exploratory rerun, lowering only the cube’s hydroelastic modulus from 2 to 0.5 MPa changed 32 of 128 outcomes. At 10 MPa the wide-opening control failed at 480 Hz, so we stopped that run before scoring. The main comparison retains 2 MPa.').replace('JS_HERE',(d/'app.js').read_text()).replace('DATA_HERE',json.dumps(raw,separators=(',',':')))
(d/'Rumi-Five-Engines.html').write_text(s)
