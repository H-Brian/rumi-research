"""Frozen inputs and once-per-trial lateral feedback, millimetres and seconds."""
import csv,itertools,math,random
from pathlib import Path
INPUT='id suite scenario hz width yaw shift mu offset lower opened fixed feedback sample bias noise loss'.split()
OUTPUT='id sensed applied lift carry near done preX preY preZ preTilt endX endY endZ endTilt'.split()
def feedback(x_mm,bias,noise,loss):
    sensed=x_mm+bias+noise
    applied=math.copysign(max(0,min(4,abs(sensed))-loss),sensed)
    return sensed,applied
def cases():
    rows=[]
    def add(*v):rows.append([len(rows),*v])
    for hz in [240,480]:
        for name,w,mu,op in [('wide',60,.8,0),('open',60,.8,1),('blocked',38,.8,0),('slip',60,0,0)]:
            add('control',name,hz,w,0,0,mu,0,1,op,0,0,3.9,0,0,0)
    for p in itertools.product([240,480],[44,60],[0,15],[0,4],[.35,.8],[0,3],[0,1]):
        add('main','grid',*p,0,0,0,3.9,0,0,0)
    for hz,y,s,mu,c in itertools.product([240,480],[0,15],[0,4],[.35,.8],[1,2,3]):
        add('fixed','script',hz,44,y,s,mu,3,1,0,c,0,3.9,0,0,0)
    # matched no-correction and feedback arms for each row, with shared jitter
    for name,mu,age,bias,sd,loss in [
        ('clean',.8,0,0,0,0),('friction35',.35,0,0,0,0),('friction15',.15,0,0,0,0),
        ('delay500',.8,.5,0,0,0),('delay1000',.8,1,0,0,0),
        ('bias1',.8,0,1,0,0),('bias3',.8,0,3,0,0),
        ('noise1',.8,0,0,1,0),('noise3',.8,0,0,3,0),
        ('loss1',.8,0,0,0,1),('loss3',.8,0,0,0,3),
        ('mixed',.35,.5,1,1,1)]:
        rng=random.Random(260126)
        for off in [-4,-3,-1,0,1,3,4]:
            noise=round(sd*rng.gauss(0,1),6)
            for use in [0,1]:
                add('stress',name,240,44,0,0,mu,off,1,0,0,use,round(3.9-age,2),bias,noise,loss)
    return rows
if __name__=='__main__':
    with Path(__file__).with_name('cases.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(INPUT);w.writerows(cases())
