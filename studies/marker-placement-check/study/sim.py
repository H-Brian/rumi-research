"""Native MuJoCo scene and scripted grasp proxy; RGB and reference logged separately."""
import os
os.environ.setdefault('MUJOCO_GL','egl');os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1')
import numpy as np, cv2, mujoco, math, json
from pathlib import Path
cv2.setNumThreads(1)
W,H=480,360;FPS=10;DT=.002;HORIZON=7.5;CUBE=.03;TAG=.048;TAG_OFFSET=CUBE+.0015
GOAL=np.array([.17,.03,.008+CUBE]); LIFT=.12
DICT=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
# world marker centers on three independent static supports, front normal -Y.
ANCHORS={20:(-.275,.17,.145),21:(.00,.23,.245),22:(.29,.17,.15)}
CASES=['normal','recovery','wrong_object','short_lift','hover','near_miss','high_drop','stuck_grasp','late_disturbance','occluded']
# 2 dev, ten held. Positional camera changes here are *native rendered viewpoints*.
CONFIGS=[
 ('D0',(0,-.76,.46),0,1.,(1,1,1),None),
 ('D1',(.09,-.78,.49),5,.75,(1,.9,.8),None),
 ('H0',(0,-.76,.46),0,1.,(1,1,1),None),
 ('H1',(.12,-.75,.47),7,.85,(1,1,1),None),
 ('H2',(-.12,-.76,.5),-8,1.1,(1,1,1),None),
 ('H3',(.06,-.89,.51),4,.65,(1,1,1),None),
 ('H4',(-.08,-.68,.40),-4,.90,(1,.75,.6),None),
 ('H5',(.04,-.75,.55),12,.9,(.65,.85,1),None),
 ('H6',(0,-.78,.44),0,1.,(1,1,1),'cam_shift'),
 ('H7',(.08,-.8,.46),-5,.9,(1,1,1),'red_step'),
 ('H8',(-.09,-.8,.52),6,1.25,(1,.9,.8),'dim_step'),
 ('H9',(.17,-.78,.42),-10,.72,(.85,1,1),'cam_shift'),
]
def fstr(a):return ' '.join(f'{v:.8g}' for v in a)
def marker(tid,pos,size,pre):
    # White margin around marker, six by six cells, front black-cell plane constant.
    x,y,z=pos;cell=size/6;bits=cv2.aruco.generateImageMarker(DICT,tid,6)
    out=[f'<geom name="{pre}white" type="box" pos="{fstr((x,y+.0005,z))}" size="{size*.58} .0005 {size*.58}" rgba=".95 .95 .95 1" contype="0" conaffinity="0" mass="0"/>']
    for r in range(6):
        for c in range(6):
            if bits[r,c]==0:
                cc=(x+(c-2.5)*cell,y-.00025,z+(2.5-r)*cell)
                out.append(f'<geom name="{pre}b{r}_{c}" type="box" pos="{fstr(cc)}" size="{cell/2+.000015} .00025 {cell/2+.000015}" rgba=".012 .012 .012 1" contype="0" conaffinity="0" mass="0"/>')
    return ''.join(out)
def xyaxes(pos,roll):
    origin=np.array(pos);look=np.array([0.,.035,.10]);back=origin-look;back/=np.linalg.norm(back)
    right=np.cross([0,0,1],back);right/=np.linalg.norm(right);up=np.cross(back,right)
    r=math.radians(roll);return np.r_[right*np.cos(r)+up*np.sin(r),up*np.cos(r)-right*np.sin(r)]
def scene(config,seed):
    name,cam,roll,gain,cast,dynamic=config
    rng=np.random.default_rng(seed);start=np.array([-.15+rng.uniform(-.018,.018),-.055+rng.uniform(-.02,.02),CUBE]);decoy=np.array([-.15+rng.uniform(-.015,.015),.105+rng.uniform(-.012,.012),CUBE])
    anc=''.join(marker(k,np.array(v),.064,f'a{k}_') for k,v in ANCHORS.items())
    def body(b,tid,p,color):
        return f'<body name="{b}" pos="{fstr(p)}"><freejoint name="{b}joint"/><geom name="{b}cube" type="box" size=".03 .03 .03" mass=".07" rgba="{color}" friction=".9 .008 .0001"/>{marker(tid,(0,-TAG_OFFSET,0),TAG,b+"_")}</body>'
    color=np.array(cast)*gain
    xml=f"""<mujoco model="marker-pilot">
    <compiler angle="radian"/><option timestep="{DT}" integrator="implicitfast" gravity="0 0 -9.81"/>
    <visual><global offwidth="{W}" offheight="{H}"/><quality shadowsize="0"/><headlight ambient=".18 .18 .18" diffuse=".45 .45 .45" specular="0 0 0"/><map znear=".01"/></visual>
    <default><geom solref=".009 1" solimp=".95 .99 .001"/></default>
    <worldbody>
    <light name="main" pos="0 -.45 .75" dir="0 .3 -1" directional="true" diffuse="{fstr(np.clip(color,.05,1.5))}" ambient=".24 .24 .24" specular="0 0 0" castshadow="false"/>
    <camera name="side" pos="{fstr(cam)}" xyaxes="{fstr(xyaxes(cam,roll))}" fovy="42"/>
    <geom name="floor" type="plane" size="1 1 .1" rgba=".32 .36 .39 1" friction="1 .01 .0001"/>
    <geom name="pad" type="box" pos=".17 .03 .004" size=".07 .07 .004" mass="0" rgba=".22 .56 .76 1" friction="1 .01 .0001"/>
    {anc}
    {body('intended',5,start,'.78 .28 .2 1')}
    {body('decoy',6,decoy,'.78 .28 .2 1')}
    <body name="grip" mocap="true" pos="-.15 -.055 .22">
      <geom name="griptop" type="box" pos="0 0 .066" size=".06 .036 .012" rgba=".26 .30 .35 1" contype="0" conaffinity="0"/>
      <geom name="fingerL" type="box" pos="-.045 0 .025" size=".009 .032 .044" rgba=".22 .25 .28 1" contype="0" conaffinity="0"/>
      <geom name="fingerR" type="box" pos=".045 0 .025" size=".009 .032 .044" rgba=".22 .25 .28 1" contype="0" conaffinity="0"/>
    </body>
    <body name="occluder" mocap="true" pos="0 -2 .2"><geom name="screen" type="box" size=".09 .01 .075" rgba=".28 .36 .43 1" contype="0" conaffinity="0"/></body>
    </worldbody>
    <equality><weld name="hold_intended" body1="grip" body2="intended" relpose="0 0 0 1 0 0 0" active="false" solref=".012 1"/><weld name="hold_decoy" body1="grip" body2="decoy" relpose="0 0 0 1 0 0 0" active="false" solref=".012 1"/></equality></mujoco>"""
    m=mujoco.MjModel.from_xml_string(xml);return m,start,decoy,xml
def smooth(a,b,t):
    u=np.clip(t,0,1);u=u*u*(3-2*u);return a+(b-a)*u
def path(case,t,start,decoy):
    orig=decoy if case=='wrong_object' else start
    attached=1.85 if case=='recovery' else .9
    end=3.7;hover=end if case!='hover' else HORIZON+1
    high=np.array([*orig[:2],.19]);target=np.array([.17,.03,.040])
    if case=='near_miss':target[0]+=.069
    if case=='short_lift':high[2]=.075
    if case=='high_drop':target[2]=.17;target[1]+=.075
    if case=='hover':target[2]=.080
    if case=='stuck_grasp':target[2]=.040 # visually at rest height but constraint retained
    goalhigh=target.copy();goalhigh[2]=high[2] if case!='high_drop' else .21
    # Commands and actual attachment deliberately separated for stuck-grasp.
    if t<.60:p=smooth(orig+[0,0,.17],orig,t/.60)
    elif t<attached:
        # recovery: commanded first attempted grasp; lift empty then return.
        if case=='recovery' and .9<=t<1.4:p=smooth(orig,orig+[0,0,.10],(t-.9)/.5)
        elif case=='recovery' and 1.4<=t<1.85:p=smooth(orig+[0,0,.10],orig,(t-1.4)/.45)
        else:p=orig
    elif t<attached+.62:p=smooth(orig,high,(t-attached)/.62)
    elif t<3.03:p=smooth(high,goalhigh,(t-(attached+.62))/(3.03-(attached+.62)))
    elif t<3.57:p=smooth(goalhigh,target,(t-3.03)/.54)
    elif t<hover or case=='stuck_grasp':p=target
    else:p=smooth(target,target+[0,0,.21],(t-end)/.65)
    command_grasp=t>=.9
    open_command=t>=end and case!='hover'
    hold=t>=attached and (t<hover or case=='stuck_grasp')
    return p,command_grasp,open_command,hold
def nameid(m,ty,name):return mujoco.mj_name2id(m,ty,name)
def run(config,case,seed,render=True,save_sample=None,observer=None):
    m,start,decoy,xml=scene(config,seed);d=mujoco.MjData(m);mujoco.mj_forward(m,d)
    bid=nameid(m,mujoco.mjtObj.mjOBJ_BODY,'intended');did=nameid(m,mujoco.mjtObj.mjOBJ_BODY,'decoy')
    eid=nameid(m,mujoco.mjtObj.mjOBJ_EQUALITY,'hold_decoy' if case=='wrong_object' else 'hold_intended')
    intended_eq=nameid(m,mujoco.mjtObj.mjOBJ_EQUALITY,'hold_intended')
    pad=nameid(m,mujoco.mjtObj.mjOBJ_GEOM,'pad');obj=nameid(m,mujoco.mjtObj.mjOBJ_GEOM,'intendedcube')
    camera=nameid(m,mujoco.mjtObj.mjOBJ_CAMERA,'side');main=nameid(m,mujoco.mjtObj.mjOBJ_LIGHT,'main')
    fL=nameid(m,mujoco.mjtObj.mjOBJ_GEOM,'fingerL');fR=nameid(m,mujoco.mjtObj.mjOBJ_GEOM,'fingerR')
    from PIL import Image
    r=mujoco.Renderer(m,height=H,width=W) if render else None
    ref=[];visual=[];lift_clock=stable_clock=0.;lifted=False;first_lift=None;first_stable=None
    nstep=round(HORIZON/DT); stride=round(1/FPS/DT);t0=0.
    name,cam,roll,gain,cast,dynamic=config
    for step in range(nstep+1):
        t=step*DT;p,grasp,opened,holding=path(case,t,start,decoy)
        d.mocap_pos[0]=p;d.eq_active[eid]=holding
        m.geom_pos[fL,0]=-.075 if opened else -.045;m.geom_pos[fR,0]=.075 if opened else .045
        # A front object may temporarily obstruct view. For deliberately occluded case, keep occlusion through horizon.
        if case=='occluded' and t>=3.6:
            cp=np.array(cam)+(np.array([.065,.035,.04]) if dynamic=='cam_shift' and t>=3.0 else 0)
            # Place an opaque screen on the camera-to-goal ray. Known scene geometry used only to engineer occlusion, never in marker estimator.
            q=cp+(-.31-cp[1])/(GOAL[1]-cp[1])*(GOAL-cp)
            d.mocap_pos[1]=q
        else:d.mocap_pos[1]=[0,-2,.2]
        if case=='late_disturbance' and 6.05<=t<6.22:d.xfrc_applied[bid,:3]=[1.2,.12,0]
        else:d.xfrc_applied[bid,:]=0
        if step==0:mujoco.mj_forward(m,d)
        else:mujoco.mj_step(m,d)
        # Refresh Cartesian positions/contact after the step; native state and contacts, no image labels.
        mujoco.mj_forward(m,d)
        pos=d.xpos[bid].copy();mat=d.xmat[bid].reshape(3,3);angle=float(np.degrees(np.arccos(np.clip(mat[2,2],-1,1))))
        vel=np.zeros(6);mujoco.mj_objectVelocity(m,d,mujoco.mjtObj.mjOBJ_BODY,bid,vel,0)
        speed=np.linalg.norm(vel[3:]);angspeed=np.linalg.norm(vel[:3])
        contact=any({c.geom1,c.geom2}=={pad,obj} for c in d.contact)
        released=not bool(d.eq_active[intended_eq])
        lift_clock=lift_clock+DT if pos[2]>=LIFT else 0
        if not lifted and lift_clock>=.2-1e-8:lifted=True;first_lift=t
        good=lifted and released and contact and np.all(np.abs(pos[:2]-GOAL[:2])<=.04) and abs(pos[2]-GOAL[2])<=.012 and angle<=15 and speed<=.025 and angspeed<=.3
        stable_clock=stable_clock+DT if good else 0
        stable=stable_clock>=2-1e-8
        if stable and first_stable is None:first_stable=t
        if step%stride==0:
            ref.append(dict(t=round(t,3),x=pos[0],y=pos[1],z=pos[2],tilt=angle,speed=float(speed),angspeed=float(angspeed),pad_contact=bool(contact),released=released,lifted=lifted,placement_good=bool(good),stable=bool(stable),grasp_command=grasp,open_command=opened))
            if render:
                if dynamic=='cam_shift' and t>=3.0:
                    new=np.array(cam)+[.065,.035,.04];m.cam_pos[camera]=new;m.cam_quat[camera]=camquat(xyaxes(new,roll+7))
                if dynamic=='red_step' and t>=3.0:m.light_diffuse[main]=[1.2,.35,.3]
                if dynamic=='dim_step' and t>=3.0:m.light_diffuse[main]=[.18,.19,.2];m.light_ambient[main]=[.05,.05,.05]
                mujoco.mj_forward(m,d);r.update_scene(d,camera='side');frame=r.render()
                visual.append(observer(frame,t,grasp,opened) if observer else frame.copy())
                if save_sample and step in (0,500,1250,1850,2500,3500,3750):
                    save_sample.mkdir(parents=True,exist_ok=True);Image.fromarray(frame).save(save_sample/f'{name}-{case}-{t:.1f}.png')
    if r:r.close()
    return ref,visual,dict(config=name,case=case,seed=seed,truth=bool(stable),first_true_lift=first_lift,first_true_stable=first_stable,final_position=pos.tolist(),final_tilt=angle,final_released=released,final_contact=bool(contact))
def camquat(xy):
    x=xy[:3];y=xy[3:];mat=np.stack([x,y,np.cross(x,y)],axis=1)
    q=np.empty(4);mujoco.mju_mat2Quat(q,mat.ravel());return q
