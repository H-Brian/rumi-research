import argparse,csv,json,math,pathlib
from common import *
P=pathlib.Path(__file__).parent
def bullet(c,hz):
    import pybullet as b
    cid=b.connect(b.DIRECT); b.setGravity(0,0,-G);b.setTimeStep(1/hz)
    def make(pos,size,mass=0,fr=.5,orn=(0,0,0,1),pad=False):
        col=b.createCollisionShape(b.GEOM_BOX,halfExtents=np.array(size)/2); bid=b.createMultiBody(mass,col,-1,pos,orn)
        b.changeDynamics(bid,-1,lateralFriction=fr,restitution=0,linearDamping=0,angularDamping=0,activationState=b.ACTIVATION_STATE_DISABLE_SLEEPING)
        if pad:b.changeDynamics(bid,-1,localInertiaDiagonal=[0,0,0])
        return bid
    for pos,size in boxes(c['width']):make(pos,size)
    obj=make((c['start'],SRC,.02),CUBE,.05,c['mu'],b.getQuaternionFromEuler([0,0,math.radians(c['yaw'])]))
    pads=[make(command(c,0,side),PAD,MASS,c['mu'],pad=True) for side in [-1,1]]
    out=[];maxq=0.
    def state(o):
        p,q=b.getBasePositionAndOrientation(o);v,_=b.getBaseVelocity(o)
        return np.array(p),np.array(q),np.array(v)
    for k in range(round(DURATION*hz)+1):
        t=k/hz; ps=[state(o) for o in pads];fs=[force(c,t,side,p,v,hz) for side,(p,q,v) in zip([-1,1],ps)]
        maxq=max(maxq,*[np.linalg.norm(q[:3]) for _,q,_ in ps])
        if k%(hz//20)==0:
            p,q,v=state(obj);mat=b.getMatrixFromQuaternion(q);contacts=[any(x[9]>1e-7 for x in b.getContactPoints(obj,pad)) for pad in pads]
            out.append(run_row(c['id'],t,p,v,mat[8],*contacts,ps[0][0],ps[1][0],max(np.max(np.abs(f)) for f in fs)))
        if k<round(DURATION*hz):
            for o,f,(p,q,v) in zip(pads,fs,ps):
                b.applyExternalForce(o,-1,f,p,b.WORLD_FRAME)
            b.stepSimulation()
    b.disconnect(cid)
    assert maxq<1e-5,('rotation lock failed',maxq)
    return out
def mujoco(c,hz):
    import mujoco as m
    def geom(pos,size,fr=.5,mass=None,name=None):
        return f'<geom '+(f'name="{name}" ' if name else '')+f'type="box" pos="{" ".join(map(str,pos))}" size="{" ".join(str(x/2) for x in size)}" friction="{fr} 0 0" condim="3" '+(f'mass="{mass}"' if mass is not None else '')+'/>'
    yaw=math.radians(c['yaw'])
    xml=f'<mujoco><option timestep="{1/hz}" gravity="0 0 -{G}"/><worldbody>'+''.join(geom(p,s) for p,s in boxes(c['width']))+f'<body name="cube" pos="{c["start"]} {SRC} .02" quat="{math.cos(yaw/2)} 0 0 {math.sin(yaw/2)}"><freejoint/>'+geom((0,0,0),CUBE,c['mu'],.05,'obj')+'</body>'
    for side,n in [(-1,'left'),(1,'right')]:
        pos=command(c,0,side)
        xml+=f'<body name="{n}" pos="{" ".join(map(str,pos))}"><joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 1 0"/><joint type="slide" axis="0 0 1"/>'+geom((0,0,0),PAD,c['mu'],MASS,n+'pad')+'</body>'
    model=m.MjModel.from_xml_string(xml+'</worldbody></mujoco>');d=m.MjData(model);m.mj_forward(model,d)
    oid=model.body('cube').id; pads=[model.body(n).id for n in ['left','right']]; objgeom=model.geom('obj').id; geoms=[model.geom(n+'pad').id for n in ['left','right']]
    out=[]
    for k in range(round(DURATION*hz)+1):
        t=k/hz;m.mj_forward(model,d)
        ps=[d.xpos[o].copy() for o in pads];vs=[d.qvel[6+3*j:9+3*j].copy() for j in range(2)]
        fs=[force(c,t,side,p,v,hz) for side,p,v in zip([-1,1],ps,vs)]
        if k%(hz//20)==0:
            cons=set()
            for j in range(d.ncon):
                con=d.contact[j]
                if con.dist<=0 and objgeom in [con.geom1,con.geom2]:
                    cons.add(con.geom2 if con.geom1==objgeom else con.geom1)
            out.append(run_row(c['id'],t,d.xpos[oid],d.qvel[:3],d.xmat[oid][8],*[g in cons for g in geoms],*ps,max(np.max(np.abs(f)) for f in fs)))
        if k<round(DURATION*hz):
            for o,f in zip(pads,fs):d.xfrc_applied[o,:3]=f
            m.mj_step(model,d)
    return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--engine',choices=['Bullet','MuJoCo'],required=True);a.add_argument('--hz',type=int,required=True);a.add_argument('--dev',action='store_true');args=a.parse_args()
    cases=json.loads((P/('dev_cases.json' if args.dev else 'cases.json')).read_text())
    fn=bullet if args.engine=='Bullet' else mujoco
    path=P/('dev' if args.dev else 'results')/f'{args.engine}-{args.hz}.csv'
    with path.open('w') as f:
        w=csv.writer(f);w.writerow(HEADER)
        for c in cases:w.writerows(fn(c,args.hz))
    print(path,len(cases),'cases',flush=True)
