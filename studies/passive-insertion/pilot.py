import csv, itertools, json, math, pathlib, sys
import numpy as np
ROOT=pathlib.Path(__file__).parent
cases=[dict(id=i,width=w,yaw=a,offset=o) for i,(w,a,o) in enumerate(itertools.product([.038,.042,.048,.060],[0,10,25,45],[0,.002,.004,.006]))]
(ROOT/'cases.json').write_text(json.dumps(cases))
def boxes(w):
    span=(.2-w)/2
    return [((s*(w+span)/2,0,.11),(span,.2,.02)) for s in [-1,1]]+[((0,s*(w+span)/2,.11),(w,span,.02)) for s in [-1,1]]
def bullet(c,hz):
    import pybullet as p
    client=p.connect(p.DIRECT)
    p.setGravity(0,0,-9.81); p.setTimeStep(1/hz)
    def box(pos,size,mass=0,orn=(0,0,0,1)):
        col=p.createCollisionShape(p.GEOM_BOX,halfExtents=[v/2 for v in size]); b=p.createMultiBody(mass,col,-1,pos,orn)
        p.changeDynamics(b,-1,lateralFriction=.5,restitution=0,linearDamping=0,angularDamping=0)
        return b
    box((0,0,-.01),(.4,.4,.02))
    for pos,size in boxes(c['width']):box(pos,size)
    b=box((c['offset'],0,.2),(.04,.04,.04),.05,p.getQuaternionFromEuler([0,0,math.radians(c['yaw'])]))
    out=[]
    for k in range(2*hz+1):
        if k%(hz//20)==0:
            pos,_=p.getBasePositionAndOrientation(b); v,_=p.getBaseVelocity(b);out.append((k/hz,*pos,math.sqrt(sum(x*x for x in v))))
        if k<2*hz:p.stepSimulation()
    p.disconnect(client)
    return out
def mujoco(c,hz):
    import mujoco as m
    def geom(pos,size):return f'<geom type="box" pos="{" ".join(map(str,pos))}" size="{" ".join(str(x/2) for x in size)}" friction=".5 .005 .0001"/>'
    yaw=math.radians(c['yaw'])
    xml=f'<mujoco><option timestep="{1/hz}" gravity="0 0 -9.81"/><worldbody>'+geom((0,0,-.01),(.4,.4,.02))+''.join(geom(p,s) for p,s in boxes(c['width']))+f'<body pos="{c["offset"]} 0 .2" quat="{math.cos(yaw/2)} 0 0 {math.sin(yaw/2)}"><freejoint/><geom type="box" size=".02 .02 .02" mass=".05" friction=".5 .005 .0001"/></body></worldbody></mujoco>'
    model=m.MjModel.from_xml_string(xml);d=m.MjData(model);m.mj_forward(model,d)
    out=[]
    for k in range(2*hz+1):
        if k%(hz//20)==0:out.append((k/hz,*d.qpos[:3],float(np.linalg.norm(d.qvel[:3]))))
        if k<2*hz:m.mj_step(model,d)
    return out
if __name__=='__main__':
    for name,fn in [('Bullet',bullet),('MuJoCo',mujoco)]:
        for hz in [240,480]:
            with (ROOT/'results'/f'{name}-{hz}.csv').open('w') as f:
                w=csv.writer(f);w.writerow(['id','t','x','y','z','speed'])
                for c in cases:
                    w.writerows((c['id'],*row) for row in fn(c,hz))
            print(name,hz,'done',flush=True)
