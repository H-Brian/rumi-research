"""Create the paired error chart using only the released score tables."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def rows(path):
    with (ROOT/path).open() as f:return list(csv.DictReader(f))
a=[r for r in rows('logistic.csv') if r['split']=='fresh']
a.sort(key=lambda r:(r['task_id'],r['policy'],int(r['episode'])))
d={(r['episode'],r['view']):r for r in rows('review256.csv')}
specs=[('front','Front camera'),('two_cameras','Front + overhead classifier'),
       ('neutral_front','AI rechecks front'),('skeptic_front','Skeptical AI rechecks front'),
       ('neutral_top','AI checks overhead'),('skeptic_top','Skeptical AI checks overhead')]
def decision(r,k):
    if k=='two_cameras':return float(r['pair_prob'])>=.5
    if float(r['front_prob'])<.5:return False
    if k=='front':return True
    mode,view=k.split('_')
    return float(d[r['episode'],view][mode+'_margin'])>0
ink='#142e39'
sub='#48616b'
parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 570" width="1140" height="570" role="img">',
       '<title>Errors on 56 SO-101 recordings, split by human outcome</title>',
       '<desc>Left counts failed attempts marked successful. Right counts successful attempts rejected. Each column tracks the same attempt across rules.</desc>',
       '<rect width="1140" height="570" fill="#ffffff"/>',
       '<g font-family="DejaVu Sans, Arial, sans-serif">']
def text(x,y,s,size,color=ink,weight=400,anchor='start'):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{s}</text>')
text(36,43,'RUMI ROBOTICS     /     SO-101     /     56 HELD-OUT ATTEMPTS',15,'#23645f',700)
text(36,92,'Which attempts did each check get wrong?',34,ink,700)
text(36,126,'Each column of dots follows one attempt. A colored dot marks a mistake.',20,sub)
text(36,184,'Decision rule',19,ink,700)
text(352,184,'Failed but approved',19,'#a53a14',700)
text(747,184,'Succeeded but rejected',19,'#2955a1',700)
results=json.loads((ROOT/'results.json').read_text())['256']['fresh']['all'] if (ROOT/'results.json').exists() else None
for i,(name,title) in enumerate(specs):
    y=222+i*49
    if i in (0,2,4):parts.append(f'<rect x="22" y="{y-22}" width="1096" height="46" rx="4" fill="#f3f6f7"/>')
    text(36,y+7,title,18,ink,700 if not i else 400)
    for label,x0,color,key in [(0,357,'#bc461c','wrong_approvals'),(1,752,'#305cb3','misses')]:
        errors=[decision(r,name)!=label for r in a if int(r['y'])==label]
        assert len(errors)==28
        if results is not None:assert sum(errors)==results[name][key]
        for j,error in enumerate(errors):
            xpos=x0+j*10+(9 if j>=14 else 0)
            radius,c=(4.5,color) if error else (2.6,'#b6c6ca')
            parts.append(f'<circle cx="{xpos}" cy="{y}" r="{radius}" fill="{c}"/>')
        text(x0+350,y+7,str(sum(errors))+'/28',18,color,700,'end')
text(36,524,'Each group of 28 contains 14 basket attempts, then 14 ring attempts.',16,sub)
text(36,550,'Source · ArmnetBench v0.1 recordings  /  Final images only  /  AI reviewer · SmolVLM-256M-Instruct',15,sub)
parts.extend(['</g>','</svg>'])
(ROOT/'errors.svg').write_text('\n'.join(parts)+'\n')
