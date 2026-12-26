"""Exploratory checks chosen after seeing yaw differences in the first results."""
import csv,math,itertools
from pathlib import Path
import protocol

def rows():
    r=protocol.cases()[:8]
    for hz,yaw,shift,mu,use in itertools.product([240,480],[0,15],[0,4],[.35,.8],[0,1]):
        r.append([len(r),'angle','yaw',hz,44,yaw,shift,mu,3,1,0,0,use,3.9,0,0,0])
    for play,off,use in itertools.product(['play0','play25','play50'],[-4,-3,-1,0,1,3,4],[0,1]):
        r.append([len(r),'play',play,240,44,0,0,.8,off,1,0,0,use,3.9,0,0,0])
    return r
def transmit(q,prev,name):
    h=math.radians({'play25':.25,'play50':.5}.get(name,0.))
    return max(q-h,min(q+h,prev))
if __name__=='__main__':
    with Path(__file__).with_name('extra.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(protocol.INPUT);w.writerows(rows())
