import math
import numpy as np
MASS=.15; KP=500.; KD=15.; MAX_F=8.; G=9.81
PAD=(.008,.04,.020); CUBE=(.04,.04,.04)
DT_SAMPLE=.05; DURATION=7.5; SRC=-.16; DST=.16
def s(t,a,b):
    x=max(0.,min(1.,(t-a)/(b-a)));return x*x*(3-2*x)
def command(c,t,side):
    close=s(t,.35,1.15) if not c['open'] else 0.
    opening=s(t,5.2,5.8)
    gap=.080-(.080-.030)*close*(1-opening)
    cx=c['target']*s(t,2.9,4.)
    y=SRC+(DST-SRC)*s(t,2.9,4.)
    z=.033+(.245-.033)*s(t,1.5,2.5)
    if c['mode']=='lower': z-=(.245-.147)*s(t,4.3,5.2)
    z+=(.32-(.147 if c['mode']=='lower' else .245))*s(t,5.8,6.3)
    return np.array([cx+side*(gap/2+PAD[0]/2),y,z])
def force(c,t,side,pos,vel,hz):
    dest=command(c,t,side)
    v=(command(c,t+1/hz,side)-dest)*hz
    raw=KP*(dest-pos)+KD*(v-vel)+np.array([0,0,MASS*G])
    return np.clip(raw,-MAX_F,MAX_F)
def boxes(w):
    span=(.2-w)/2
    return [((0,0,-.01),(.6,.65,.02)),* [((sg*(w+span)/2,DST,.11),(span,.2,.02)) for sg in [-1,1]],* [((0,DST+sg*(w+span)/2,.11),(w,span,.02)) for sg in [-1,1]]]
HEADER=['id','t','x','y','z','speed','tilt_deg','left','right','lx','ly','lz','rx','ry','rz','force_max']
def run_row(i,t,pos,v,cos_up,lc,rc,l,r,force_max):
    return [i,f'{t:.3f}',*(f'{a:.6f}' for a in pos),f'{np.linalg.norm(v):.6f}',f'{math.degrees(math.acos(np.clip(cos_up,-1,1))):.4f}',int(lc),int(rc),*(f'{a:.6f}' for a in [*l,*r]),f'{force_max:.4f}']
