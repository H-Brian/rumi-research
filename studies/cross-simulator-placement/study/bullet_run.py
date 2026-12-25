"""Paired cross-engine test. Pixel scorer remains the original MuJoCo study's scorer."""
import pathlib, json, time, argparse, concurrent.futures
import numpy as np
import cv2
import pybullet as p
import sim
from retreat_sim import CONFIGS,TAG_G
from vision import observe
from PIL import Image
ROOT=pathlib.Path('cross-simulator')
Q=(0,0,0,1)
def box(pos,half,color):
    return (pos,half,color)
def marker(tid,pos,size):
    x,y,z=pos;s=size/6;bits=cv2.aruco.generateImageMarker(sim.DICT,tid,6)
    ans=[box((x,y+.0005,z),(size*.58,.0005,size*.58),(.95,.95,.95,1))]
    for r,c in np.argwhere(bits==0):
        ans.append(box((x+(c-2.5)*s,y-.00025,z+(2.5-r)*s),(s/2+.000015,.00025,s/2+.000015),(.012,.012,.012,1)))
    return ans
def body(pos,parts,collision=None,mass=0,friction=1):
    if len(parts)==1:
        a,h,r=parts[0];v=p.createVisualShape(p.GEOM_BOX,halfExtents=h,rgbaColor=r,visualFramePosition=a)
    else:
        v=p.createVisualShapeArray(shapeTypes=[p.GEOM_BOX]*len(parts),halfExtents=[x[1] for x in parts],visualFramePositions=[x[0] for x in parts],rgbaColors=[x[2] for x in parts],visualFrameOrientations=[Q]*len(parts))
    c=-1 if collision is None else p.createCollisionShape(p.GEOM_BOX,halfExtents=collision)
    i=p.createMultiBody(baseMass=mass,baseCollisionShapeIndex=c,baseVisualShapeIndex=v,basePosition=pos)
    if collision is not None:p.changeDynamics(i,-1,lateralFriction=friction,spinningFriction=.008,rollingFriction=.0001,restitution=0,linearDamping=0,angularDamping=0)
    return i
def marker_parts(parts):
    return [body([0,-2,.2],parts[i:i+10]) for i in range(0,len(parts),10)]
def place_parts(parts,pos,quat):
    for i in parts:p.resetBasePositionAndOrientation(i,pos,quat)
def capture(cam,roll,gain,cast,dynamic,t):
    if dynamic=='cam_shift' and t>=3:cam=np.array(cam)+[.065,.035,.04];roll+=7
    ambient=.42; diffuse=.58*gain
    if dynamic=='red_step' and t>=3:cast=(1,.30,.25);diffuse=.8
    if dynamic=='dim_step' and t>=3:ambient=.12;diffuse=.20
    view=p.computeViewMatrix(list(cam),[0,.035,.10],sim.xyaxes(cam,roll)[3:].tolist())
    proj=p.computeProjectionMatrixFOV(42,sim.W/sim.H,.01,5)
    a=p.getCameraImage(sim.W,sim.H,view,proj,renderer=p.ER_TINY_RENDERER,lightDirection=[0,-.3,1],lightColor=list(cast),lightAmbientCoeff=ambient,lightDiffuseCoeff=diffuse,lightSpecularCoeff=0,shadow=0)
    return np.asarray(a[2],dtype=np.uint8).reshape(sim.H,sim.W,4)[:,:,:3].copy()
def run(config,case,seed,save=False):
    client=p.connect(p.DIRECT)
    try:
        p.setGravity(0,0,-9.81);p.setTimeStep(sim.DT);p.setPhysicsEngineParameter(numSolverIterations=50,deterministicOverlappingPairs=1)
        rng=np.random.default_rng(seed);start=np.array([-.15+rng.uniform(-.018,.018),-.055+rng.uniform(-.02,.02),sim.CUBE]);decoy=np.array([-.15+rng.uniform(-.015,.015),.105+rng.uniform(-.012,.012),sim.CUBE])
        floor=body([0,0,-.05],[box((0,0,0),(1,1,.05),(.32,.36,.39,1))],(1,1,.05))
        pad=body([.17,.03,.004],[box((0,0,0),(.07,.07,.004),(.22,.56,.76,1))],(.07,.07,.004))
        for k,v in sim.ANCHORS.items():place_parts(marker_parts(marker(k,v,.064)),[0,0,0],Q)
        def cube(pos,tid):return body(pos,[box((0,0,0),(.03,.03,.03),(.78,.28,.2,1))],(.03,.03,.03),.07,.9),marker_parts(marker(tid,(0,-sim.TAG_OFFSET,0),sim.TAG))
        obj,objtag=cube(start,5); other,othertag=cube(decoy,6)
        grip=body([-.15,-.055,.22],[box((0,0,.066),(.06,.036,.012),(.26,.30,.35,1))])
        griptag=marker_parts(marker(7,(0,-.038,.066),TAG_G))
        fingers=[body([0,0,0],[box((0,0,0),(.009,.032,.044),(.22,.25,.28,1))]) for _ in range(2)]
        screen=body([0,-2,.2],[box((0,0,0),(.09,.01,.075),(.28,.36,.43,1))])
        target=other if case=='wrong_object' else obj
        name,cam,roll,gain,cast,dynamic=config
        ref=[];obs=[];lifted=False;lift_clock=stable_clock=0;first_lift=first_stable=None;constraint=None
        n=round(sim.HORIZON/sim.DT);stride=round(1/sim.FPS/sim.DT)
        for step in range(n+1):
            t=step*sim.DT;gp,grasp,opened,hold=sim.path(case,t,start,decoy)
            p.resetBasePositionAndOrientation(grip,gp,Q)
            if hold and constraint is None:
                constraint=p.createConstraint(grip,-1,target,-1,p.JOINT_FIXED,[0,0,0],[0,0,0],[0,0,0]);p.changeConstraint(constraint,maxForce=500)
            if not hold and constraint is not None:p.removeConstraint(constraint);constraint=None
            if case=='late_disturbance' and 6.05<=t<6.22:
                p.applyExternalForce(obj,-1,[1.2,.12,0],p.getBasePositionAndOrientation(obj)[0],p.WORLD_FRAME)
            if step:p.stepSimulation()
            pos,quat=p.getBasePositionAndOrientation(obj);pos=np.array(pos)
            lv,av=p.getBaseVelocity(obj);speed=float(np.linalg.norm(lv));angspeed=float(np.linalg.norm(av))
            angle=float(np.degrees(np.arccos(np.clip(p.getMatrixFromQuaternion(quat)[8],-1,1))))
            contact=bool(p.getContactPoints(bodyA=obj,bodyB=pad));released=constraint is None or target!=obj
            lift_clock=lift_clock+sim.DT if pos[2]>=sim.LIFT else 0
            if not lifted and lift_clock>=.2-1e-8:lifted=True;first_lift=t
            good=lifted and released and contact and np.all(np.abs(pos[:2]-sim.GOAL[:2])<=.04) and abs(pos[2]-sim.GOAL[2])<=.012 and angle<=15 and speed<=.025 and angspeed<=.3
            stable_clock=stable_clock+sim.DT if good else 0;stable=stable_clock>=2-1e-8
            if stable and first_stable is None:first_stable=t
            if step%stride==0:
                for i,f in enumerate(fingers):p.resetBasePositionAndOrientation(f,gp+[(2*i-1)*(.075 if opened else .045),0,.025],Q)
                cp=np.array(cam)+(np.array([.065,.035,.04]) if dynamic=='cam_shift' and t>=3 else 0)
                screenpos=cp+(-.31-cp[1])/(sim.GOAL[1]-cp[1])*(sim.GOAL-cp) if case=='occluded' and t>=3.6 else [0,-2,.2]
                p.resetBasePositionAndOrientation(screen,screenpos,Q)
                otherpos,otherquat=p.getBasePositionAndOrientation(other)
                place_parts(objtag,pos,quat);place_parts(othertag,otherpos,otherquat);place_parts(griptag,gp,Q)
                frame=capture(cam,roll,gain,cast,dynamic,t)
                ref.append(dict(t=round(t,3),x=pos[0],y=pos[1],z=pos[2],tilt=angle,speed=speed,angspeed=angspeed,pad_contact=contact,released=released,lifted=lifted,placement_good=bool(good),stable=bool(stable),grasp_command=grasp,open_command=opened,quat=list(quat),otherpos=list(otherpos),otherquat=list(otherquat),grip=gp.tolist(),screen=list(screenpos)))
                obs.append(observe(frame,t,grasp,opened))
                if save and step in (0,500,1250,1850,2500,3500,3750):
                    dst=ROOT/'samples';dst.mkdir(exist_ok=True);Image.fromarray(frame).save(dst/f'{name}-{case}-{t:.1f}.png')
        return dict(summary=dict(config=name,case=case,seed=seed,truth=bool(stable),first_true_lift=first_lift,first_true_stable=first_stable,final_position=pos.tolist(),final_tilt=angle,final_released=released,final_contact=contact),reference=ref,observations=obs)
    finally:p.disconnect(client)
def task(args):
    c,case,seed,split=args;tt=time.time();a=run(c,case,seed,save=split=='dev' and case in ('normal','stuck_grasp','occluded'))
    out=ROOT/'input'/split;out.mkdir(parents=True,exist_ok=True);(out/f'{c[0]}-{case}.json').write_text(json.dumps(a,separators=(',',':')))
    return a['summary'],round(time.time()-tt,2)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--split',choices=['dev','held'],required=True);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--case',default=None);ap.add_argument('--limit',type=int);args=ap.parse_args()
    cs=CONFIGS[:2] if args.split=='dev' else CONFIGS[2:]
    tasks=[(c,case,20261300+i,args.split) for i,c in enumerate(cs,start=0 if args.split=='dev' else 20) for case in sim.CASES if args.case is None or case==args.case]
    if args.limit:tasks=tasks[:args.limit]
    with concurrent.futures.ProcessPoolExecutor(args.workers) as ex:
        for s,t in ex.map(task,tasks):print(s['config'],s['case'],s['truth'],s['first_true_stable'],t,flush=True)
if __name__=='__main__':main()
