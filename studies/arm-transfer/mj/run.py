from pathlib import Path
import mujoco as mj, numpy as np, csv, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import protocol
from math import acos,atan2,cos,pi

def trial(hz,width,yaw,shift,mu,offset,lower,opened,fixed,feedback,sample,bias,noise,loss):
    sensed,applied = 0.,fixed
    a=width/2000
    plate=''
    for s in (-1,1):
        plate+=f'<geom pos="{s*(a+.11)/2} .16 .11" size="{(.11-a)/2} .11 .01"/><geom pos="0 {.16+s*(a+.11)/2} .11" size="{a} {(.11-a)/2} .01"/>'
    pads=''.join(f'''<body pos="{s*.034} 0 0"><joint name="p{s}" type="slide" axis="{-s} 0 0" damping="15"/>
    <geom size=".005 .015 .014" mass=".08"/></body>''' for s in (-1,1))
    motors=''.join(f'<position joint="{j}" kp="{k}" forcerange="-{f} {f}"/>' for j,k,f in zip(['base','elbow','yaw','z','p-1','p1'],[800,500,60,3000,900,900],[35,25,5,40,8,8]))
    xml=f'''<mujoco><compiler angle="degree"/><option timestep="{1/hz}" integrator="implicitfast" cone="elliptic" impratio="10"/>
    <default><geom type="box" friction="{mu} .0001 .00001" solref=".009 1"/></default>
    <worldbody><geom type="plane" size="1 1 .01"/>{plate}
    <body pos="-.36 0 .35"><joint name="base" damping="18" armature=".05"/>
    <geom size=".14 .018 .015" pos=".14 0 0" mass=".5"/>
    <body pos=".28 0 0"><joint name="elbow" damping="9" armature=".03"/>
    <geom size=".14 .018 .015" pos=".14 0 0" mass=".4"/>
    <body pos=".28 0 0"><joint name="yaw" damping="1" armature=".005"/>
    <geom size=".01 .01 .01" mass=".1"/>
    <body gravcomp="1"><joint name="z" type="slide" damping="60"/>
    <geom size=".05 .01 .006" pos="0 0 .048" mass=".3"/>{pads}</body></body></body></body>
    <body pos="{shift/1000} -.16 .0201" euler="0 0 {yaw}"><freejoint/><geom name="cube" size=".02 .02 .02" mass=".05"/></body>
    </worldbody><actuator>{motors}</actuator></mujoco>'''
    m=mj.MjModel.from_xml_string(xml)
    d=mj.MjData(m)
    def ramp(t,start,end):
        v=min(1,max(0,(t-start)/(end-start)))
        return .5-.5*cos(pi*v)
    def target(t):
        r=ramp(t,2,3.8)
        x=.36+offset*.001*r-applied*.001*ramp(t,3.95,4.65)
        y=-.16+.32*r
        b=acos((x*x+y*y)/(.28**2*2)-1)
        q=atan2(y,x)-b/2
        z=.0205+.19*ramp(t,.7,1.8)-lower*.074*(ramp(t,4,4.9)-ramp(t,5.6,6.4))
        grip=0 if opened else .015*(ramp(t,.1,.55)-ramp(t,5.2,5.5))
        return q,b,-q-b,z-.35,grip,grip
    d.qpos[:6]=target(0)
    log=[]
    for i in range(int(7.5*hz)):
        d.ctrl[:]=target(i/hz)
        mj.mj_step(m,d)
        if (i+1)%(hz//20)==0:
            mj.mj_forward(m,d)
            x,y,z=d.qpos[6:9]
            if i+1==round(sample*hz):
                sensed,move=protocol.feedback(1000*x,bias,noise,loss)
                if feedback:
                    applied=move
            tilt=np.degrees(np.arccos(np.clip(d.xmat[-1,8],-1,1)))
            touch=any(m.ngeom-1 in c.geom and any(g in (m.ngeom-2,m.ngeom-3) for g in c.geom) for c in d.contact)
            log.append((1000*x,1000*(y-.16),1000*z,tilt,np.linalg.norm(d.qvel[6:9]),touch))
    assert abs(d.time-7.5)<1e-7 and np.isfinite(log).all()
    lift=all(row[2]>170 for row in log[36:40])
    carry=lift and all(z>170 and x*x+y*y<900 for x,y,z,*_ in log[77:80])
    near=carry and all(z<140 and x*x+y*y<900 and tilt<10 for x,y,z,tilt,*_ in log[101:104])
    done=carry and all(z<65 and x*x+y*y<900 and v<.02 and not touch for x,y,z,_,v,touch in log[-6:])
    return [round(sensed,6),round(applied,6)]+[int(i) for i in (lift,carry,near,done)]+[round(i,3) for row in (log[103],log[-1]) for i in row[:4]]

if __name__=='__main__':
    with open(sys.argv[1],'w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(protocol.OUTPUT)
        for i,suite,label,*p in protocol.cases():
            if i==8 and '--controls' in sys.argv:break
            row=trial(*p)
            if suite=='control':
                assert [row[k] for k in [2,3,5]]=={'wide':[1,1,1],'blocked':[1,1,0],'slip':[0,0,0],'open':[0,0,0]}[label]
            w.writerow([i,*row])
