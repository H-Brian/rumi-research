"""CPU PyBullet SCARA. Units on output are millimetres, degrees and m/s."""
import pybullet as p
import math
from math import sqrt, acos, atan2, cos, pi
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import protocol
import csv

JOINTS = list(range(6))
KP = (800, 500, 60, 3000, 900, 900)
DAMPING = (18, 9, 1, 60, 15, 15)
LIMITS = (35, 25, 5, 40, 8, 8)
BASE = (-.36, 0, .35)


def urdf():
    def link(name, parent, kind, xyz, axis, m, size, com, inertia=0):
        # Approximate rotor inertia by adding an isotropic component to the link.
        def moment(a, b): return inertia + m*(size[a]**2 + size[b]**2)/12
        return f"""
<link name="{name}"><inertial><origin xyz="{com}"/><mass value="{m}"/>
 <inertia ixx="{moment(1,2)}" iyy="{moment(0,2)}" izz="{moment(0,1)}" ixy="0" ixz="0" iyz="0"/>
 </inertial><collision><origin xyz="{com}"/>
 <geometry><box size="{' '.join(map(str,size))}"/></geometry></collision>
</link>
<joint name="{name}" type="{kind}"><parent link="{parent}"/><child link="{name}"/>
 <origin xyz="{xyz}"/><axis xyz="{axis}"/>
 <limit lower="-6" upper="6" effort="100" velocity="50"/>
</joint>"""

    xml = '''<robot name="SCARA">
<link name="root"><inertial><mass value="0"/><inertia ixx="0" iyy="0" izz="0" ixy="0" ixz="0" iyz="0"/></inertial></link>'''
    xml += link('shoulder','root','revolute','0 0 0','0 0 1',.5,(.28,.036,.03),'.14 0 0',.05)
    xml += link('elbow','shoulder','revolute','.28 0 0','0 0 1',.4,(.28,.036,.03),'.14 0 0',.03)
    xml += link('wrist','elbow','revolute','.28 0 0','0 0 1',.1,(.02,.02,.02),'0 0 0',.005)
    xml += link('slide','wrist','prismatic','0 0 0','0 0 1',.3,(.1,.02,.012),'0 0 .048')
    for s in (-1,1):
        xml += link('pad'+str(s),'slide','prismatic',f'{s*.034} 0 0',f'{-s} 0 0',.08,(.01,.03,.028),'0 0 0')
    return xml + '</robot>'


def ramp(t, start, end):
    v = min(1, max(0, (t-start)/(end-start)))
    return .5-.5*cos(pi*v)


def target(t, offset, lower, opened, correction):
    r = ramp(t, 2, 3.8)
    x = .36+offset*.001*r - correction*.001*ramp(t,3.95,4.65)
    y = -.16+.32*r
    b = acos((x*x+y*y)/(.28**2*2)-1)
    q = atan2(y,x)-b/2
    z = .0205+.19*ramp(t,.7,1.8)-lower*.074*(ramp(t,4,4.9)-ramp(t,5.6,6.4))
    grip = 0 if opened else .015*(ramp(t,.1,.55)-ramp(t,5.2,5.5))
    return q,b,-q-b,z-.35,grip,grip


def setup(hz,width,yaw,shift,mu):
    p.resetSimulation()
    p.setPhysicsEngineParameter(numSolverIterations=100, fixedTimeStep=1/hz, enableFileCaching=0)
    p.setGravity(0,0,-9.81)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'arm.urdf'
        path.write_text(urdf())
        arm = p.loadURDF(str(path),BASE,useFixedBase=True,flags=p.URDF_USE_INERTIA_FROM_FILE)
    assert [p.getJointInfo(arm,i)[1] for i in JOINTS] == [b'shoulder',b'elbow',b'wrist',b'slide',b'pad-1',b'pad1']
    p.setJointMotorControlArray(arm,JOINTS,p.VELOCITY_CONTROL,forces=[0.]*6)
    def material(obj, i=-1):
        p.changeDynamics(obj,i,lateralFriction=sqrt(mu),linearDamping=0,angularDamping=0,
                         restitution=0,activationState=p.ACTIVATION_STATE_DISABLE_SLEEPING)
    for i in JOINTS: material(arm,i)
    def box(pos,half,m=0,rot=0):
        shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=half)
        obj = p.createMultiBody(m,shape,basePosition=pos,
                                baseOrientation=p.getQuaternionFromEuler([0,0,rot]))
        material(obj)
        return obj
    box((0,0,-.01),(1,1,.01))
    a = width/2000
    for s in (-1,1):
        box((s*(a+.11)/2,.16,.11),((.11-a)/2,.11,.01))
        box((0,.16+s*(a+.11)/2,.11),(a,(.11-a)/2,.01))
    cube = box((shift/1000,-.16,.0201),(.02,)*3,.05,math.radians(yaw))
    for i,v in enumerate(target(0,0,0,False,0)):
        p.resetJointState(arm,i,v)
    for i,s in [(4,-1),(5,1)]:
        assert math.dist(p.getLinkState(arm,i)[0],(.034*s,-.16,.0205)) < 1e-6
    return arm,cube


def step(arm, command):
    state = p.getJointStates(arm, JOINTS)
    forces = [min(cap,max(-cap,k*(goal-st[0]))) - d*st[1]
              for st,goal,k,d,cap in zip(state,command,KP,DAMPING,LIMITS)]
    forces[3] += .3*9.81
    p.setJointMotorControlArray(arm, JOINTS, p.TORQUE_CONTROL, forces=forces)
    p.stepSimulation()


def measure(arm,cube):
    (x,y,z),quat = p.getBasePositionAndOrientation(cube)
    tilt = math.degrees(acos(min(1,max(-1,p.getMatrixFromQuaternion(quat)[8]))))
    speed = math.hypot(*p.getBaseVelocity(cube)[0])
    touch = any(c[3] in (4,5) for c in p.getContactPoints(arm,cube))
    return 1000*x,1000*(y-.16),1000*z,tilt,speed,touch


def score(log):
    assert len(log)==150 and all(math.isfinite(v) for row in log for v in row)
    lift=all(row[2]>170 for row in log[36:40])
    carry=lift and all(z>170 and x*x+y*y<900 for x,y,z,*_ in log[77:80])
    near=carry and all(z<140 and x*x+y*y<900 and tilt<10 for x,y,z,tilt,*_ in log[101:104])
    done=carry and all(z<65 and x*x+y*y<900 and v<.02 and not touch for x,y,z,_,v,touch in log[-6:])
    return [int(i) for i in (lift,carry,near,done)]+[round(i,3) for row in (log[103],log[-1]) for i in row[:4]]



def trial(row):
    index,suite,scenario,*params = row
    hz,width,yaw,shift,mu,offset,lower,opened,fixed,use,sample,bias,noise,loss = map(float, params)
    hz = int(hz)
    arm,cube = setup(hz,width,yaw,shift,mu)
    log = []
    correction, sensed = fixed, None
    report_step = round(hz*sample)
    for i in range(int(7.5*hz)):
        step(arm,target(i/hz,offset,lower,opened,correction))
        if i+1 == report_step:
            measured_x = p.getBasePositionAndOrientation(cube)[0][0]*1000
            sensed,choice = protocol.feedback(measured_x,bias,noise,loss)
            if use: correction = choice
        if (i+1)%(hz//20)==0:
            log.append(measure(arm,cube))
    result = score(log)
    assert sensed is not None and math.isfinite(sensed)
    if suite == 'control':
        expected = {'wide':[1,1,1],'blocked':[1,1,0],'slip':[0,0,0],'open':[0,0,0]}
        assert [result[0],result[1],result[3]] == expected[scenario], (row,result)
    return [index,round(sensed,6),round(correction,6),*result]


def connect():
    p.connect(p.DIRECT)


def main():
    rows = list(csv.reader(Path(__file__).resolve().parents[1].joinpath('cases.csv').open()))
    assert rows.pop(0) == protocol.INPUT
    assert len(rows) == 352 and all(r[1]=='control' for r in rows[:8])
    connect()
    controls = [trial(row) for row in rows[:8]]
    p.disconnect()
    print('Eight controls passed.',flush=True)
    if len(sys.argv) < 2: return
    with open(sys.argv[1], 'w', newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(protocol.OUTPUT)
        w.writerows(controls)
        with ProcessPoolExecutor(max_workers=2,mp_context=get_context('spawn'),initializer=connect) as pool:
            for result in pool.map(trial,rows[8:]):
                w.writerow(result)
                f.flush()


if __name__=='__main__':
    main()
