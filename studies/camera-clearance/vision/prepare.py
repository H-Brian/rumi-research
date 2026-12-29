"""Transfer from the frozen prior outputs. No engine outcome is used to create new cases."""
import csv
from pathlib import Path
from itertools import product
import numpy as np
home=Path(__file__).resolve().parent
def read(p):
    with p.open() as src:return list(csv.DictReader(src))
def write(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def build():
    import sys
    sys.path.insert(0,str(home.parent/'sprint'))
    import gate as g
    g.init(g.folder)
    rows=[]
    def add(uid,source,thick,p):
        keys='x y z qw qx qy qz vx vy vz wx wy wz'.split()
        rows.append(dict(uid=uid,source=source,thickness_mm=thick,**dict(zip(keys,p))))
    for code in ('','holdout_'):
        for row in read(home.parent/'sprint'/(code+'states.csv')):
            s=g.transfer(row)
            if g.eligible(s)!='ready':continue
            assert int(row['clear'])==1
            add(int(row['uid']),'previous',24.,s)
    assert len(rows)==201
    th=[24.,28.,29.,30.,30.5,31.,31.5,32.,32.5,33.,34.,36.]
    for i,(h,x,y) in enumerate(product(th,[-40,0,40],[-60,-30,0,30,60])):
        add(1000+i,'clearance',h,[x*.001,y*.001,h*.0005,1,0,0,0,0,0,0,0,0,0])
    assert len(rows)==381
    write(home/'cases.csv',rows)
if __name__=='__main__':build()
