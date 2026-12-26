"""CPU discrete SCARA trial using Drake's hydroelastic cube and SAP."""
from pydrake.all import (AddCompliantHydroelasticProperties,AddContactMaterial,
    AddMultibodyPlantSceneGraph,AddRigidHydroelasticProperties,Box,ContactModel,
    CoulombFriction,DiagramBuilder,DiscreteContactApproximation,FixedOffsetFrame,
    PrismaticJoint,ProximityProperties,RevoluteJoint,RigidTransform as X,
    RotationMatrix,Simulator,SpatialInertia,UnitInertia)
import math,sys,csv,numpy as np
from pathlib import Path
from multiprocessing import get_context
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import protocol
def calc(row):
    i,group,scenario,hz,width,yaw,shift,mu,offset,lower,opened,fixed,use,sample,bias,noise,loss=row
    dt=1/hz
    b=DiagramBuilder()
    p,scene=AddMultibodyPlantSceneGraph(b,time_step=dt)
    p.set_discrete_contact_approximation(DiscreteContactApproximation.kSap)
    p.set_contact_model(ContactModel.kHydroelasticWithFallback)
    W=p.world_body()
    def geom(body,pos,size,name,soft=False):
        mat=ProximityProperties()
        AddContactMaterial(properties=mat,dissipation=8.,friction=CoulombFriction(mu,mu))
        if soft:AddCompliantHydroelasticProperties(.01,2e6,mat)
        else:AddRigidHydroelasticProperties(.02,mat)
        return p.RegisterCollisionGeometry(body,X(pos),Box(*size),name,mat)
    geom(W,[0,0,-.01],[2,2,.02],'floor')
    a=width/2000
    for s in (-1,1):
        geom(W,[s*(a+.11)/2,.16,.11],[.11-a,.22,.02],'plate-x'+str(s))
        geom(W,[0,.16+s*(a+.11)/2,.11],[2*a,.11-a,.02],'plate-y'+str(s))
    def body(name,m,size,com,soft=False):
        inertia=SpatialInertia(m,com,UnitInertia.SolidBox(*size).ShiftFromCenterOfMass(com))
        rb=p.AddRigidBody(name,inertia)
        return rb,geom(rb,com,size,name,soft)
    joints=[]
    def joint(name,m,size,com,parent,origin,damp,rotor=0,axis=None):
        rb,g=body(name,m,size,com)
        mount=p.AddFrame(FixedOffsetFrame(name+'_mount',parent.body_frame(),X(origin)))
        if axis is None:q=p.AddJoint(RevoluteJoint(name,mount,rb.body_frame(),[0,0,1],damp))
        else:q=p.AddJoint(PrismaticJoint(name,mount,rb.body_frame(),axis,damping=damp))
        ac=p.AddJointActuator(name,q)
        ac.set_default_rotor_inertia(rotor)
        joints.append(q)
        return rb,g
    zero=[0.,0.,0.]
    base,_=joint('base',.5,[.28,.036,.03],[.14,0,0],W,[-.36,0,.35],18,.05)
    elbow,_=joint('elbow',.4,[.28,.036,.03],[.14,0,0],base,[.28,0,0],9,.03)
    wrist,_=joint('yaw',.1,[.02,.02,.02],zero,elbow,[.28,0,0],1,.005)
    z,_=joint('z',.3,[.10,.02,.012],[0,0,.048],wrist,zero,60,axis=[0,0,1])
    tips=[joint('tip'+str(s),.08,[.01,.03,.028],zero,z,[s*.034,0,0],15,axis=[-s,0,0])[1] for s in (-1,1)]
    cube,cgid=body('cube',.05,[.04]*3,zero,True)
    p.Finalize()
    graph=b.Build()
    sim=Simulator(graph)
    ctx=p.GetMyMutableContextFromRoot(sim.get_mutable_context())
    ix=[j.position_start() for j in joints]
    def ramp(t,start,end):
        return .5-.5*math.cos(math.pi*min(1,max(0,(t-start)/(end-start))))
    applied=fixed
    def command(t):
        r=ramp(t,2,3.8)
        x=.36+offset*.001*r-applied*.001*ramp(t,3.95,4.65)
        y=-.16+.32*r
        bend=math.acos((x*x+y*y)/(.28**2*2)-1)
        q=math.atan2(y,x)-bend/2
        z=.0205+.19*ramp(t,.7,1.8)-lower*.074*(ramp(t,4,4.9)-ramp(t,5.6,6.4))
        g=0 if opened else .015*(ramp(t,.1,.55)-ramp(t,5.2,5.5))
        return np.array([q,bend,-q-bend,z-.35,g,g])
    pos=p.GetPositions(ctx).copy()
    pos[ix]=command(0)
    p.SetPositions(ctx,pos)
    p.SetFreeBodyPose(ctx,cube,X(RotationMatrix.MakeZRotation(math.radians(yaw)),[shift/1000,-.16,.0201]))
    K=np.array([800,500,60,3000,900,900])
    limits=np.array([35,25,5,40,8,8])
    ff=np.array([0,0,0,.3*9.81,0,0])
    port=p.get_actuation_input_port()
    port.FixValue(ctx,np.zeros(6))
    sim.Initialize()
    log=[]
    for k in range(int(7.5*hz)):
        u=K*(command(k*dt)-p.GetPositions(ctx)[ix])+ff
        port.FixValue(ctx,np.minimum(limits,np.maximum(-limits,u)))
        sim.AdvanceTo((k+1)*dt)
        if (k+1)%(hz//20)==0:
            pose=p.EvalBodyPoseInWorld(ctx,cube)
            x,y,z=pose.translation()
            if k+1==round(sample*hz):
                sensed,move=protocol.feedback(1000*x,bias,noise,loss)
                if use:applied=move
            tilt=math.degrees(math.acos(np.clip(pose.rotation().matrix()[2,2],-1,1)))
            v=np.linalg.norm(p.EvalBodySpatialVelocityInWorld(ctx,cube).translational())
            cr=p.get_contact_results_output_port().Eval(ctx)
            touch=False
            for j in range(cr.num_hydroelastic_contacts()):
                surf=cr.hydroelastic_contact_info(j).contact_surface()
                if cgid in (surf.id_M(),surf.id_N()) and any(g in (surf.id_M(),surf.id_N()) for g in tips):touch=True
            log.append((1000*x,1000*(y-.16),1000*z,tilt,v,touch))
    assert len(log)==150 and np.isfinite(log).all()
    lift=all(row[2]>170 for row in log[36:40])
    carry=lift and all(z>170 and x*x+y*y<900 for x,y,z,*_ in log[77:80])
    near=carry and all(z<140 and x*x+y*y<900 and tilt<10 for x,y,z,tilt,*_ in log[101:104])
    done=carry and all(z<65 and x*x+y*y<900 and v<.02 and not touch for x,y,z,_,v,touch in log[-6:])
    return [i,round(sensed,6),round(applied,6)]+[int(j) for j in (lift,carry,near,done)]+[round(j,3) for row in (log[103],log[-1]) for j in row[:4]]
if __name__=='__main__':
    rows=protocol.cases()
    with open(sys.argv[1],'w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(protocol.OUTPUT)
        for r in rows[:8]:
            q=calc(r)
            print(q,flush=True)
            w.writerow(q)
            assert [q[k] for k in (3,4,6)]==[[1,1,1],[0,0,0],[1,1,0],[0,0,0]][r[0]%4]
        if '--controls' not in sys.argv:
            with get_context('spawn').Pool(3) as pool:
                for out in pool.imap(calc,rows[8:]):
                    w.writerow(out);f.flush()
