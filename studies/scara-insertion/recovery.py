"""Exploratory follow-up. Ideal knowledge of signed command bias."""
from pathlib import Path
import csv,itertools
source=Path('run.py').read_text()
assert source.count('offset*.001*r')==1
exec(source.replace('offset*.001*r','offset*.001*r - correction*.001*ramp(t,3.95,4.65)').split('if __name__')[0])
with open('recovery.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('hz width yaw shift mu offset correction lift carry near done preX preY preZ preTilt endX endY endZ endTilt'.split())
    for p in itertools.product([240,480],[44],[0,15],[0,4],[.35,.8],[3],[0,1,2,3]):
        correction=p[-1]
        w.writerow([*p,*trial(*p[:-1],1)])
