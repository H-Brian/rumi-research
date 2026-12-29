"""H-Brian, 2026-12-29. Independent follow-on station for the CyberStudio pinch task.
Inputs are local copies of the unmodified mesh/reference and exported terminal states.
A single transfer maps X,Y to -X,-Y about the nominal recorded target, without recentering.
"""
import argparse,csv,hashlib,json,math,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
import mujoco as mj
from mujoco import rollout

here=Path(__file__).resolve().parent
folder=here.parent/'inputs'/'pinch'
def init(inputs):
    global V,origin,objxml,meshxml,floorxy
    inputs=Path(inputs)
    raw=(inputs/'model.xml').read_bytes()
    ref=(inputs/'reference.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='aef6c93506afa1ac3fcb4712159d205518723e7c341832a20b13d0471c3d5dc8'
    assert hashlib.sha256(ref).hexdigest()=='a04a66e40043e91777595cb197bcc2dfa735b15a9b495caf5882734652da79e6'
    origin=np.r_[json.loads(ref)['object'][-1][:2],.69694]
    floorxy=origin[:2]-[3.24569,1.13201]
    root=ET.fromstring(raw)
    mesh=root.find('.//mesh[@name="object_mesh"]')
    V=np.fromstring(mesh.get('vertex'),sep=' ').reshape(-1,3)
    assert V.shape==(98,3) and np.allclose(np.ptp(V,axis=0),[.058,.058,.024])
    meshxml=ET.tostring(mesh,encoding='unicode')
    obj=root.find('.//body[@name="object"]')
    obj.set('pos','0 0 0')
    obj.set('quat','1 0 0 0')
    objxml=ET.tostring(obj,encoding='unicode')

def transforms(quats):
    return Rotation.from_quat(np.roll(quats,-1,axis=-1)).as_matrix()

def transfer(r):
    def get(keys):return np.array([float(r[k]) for k in keys.split()])
    pos=(get('px py pz')-origin)*[-1,-1,1]
    w,x,y,z=get('qw qx qy qz')
    q=np.array([-z,-y,x,w])
    v=get('vx vy vz')*[-1,-1,1]
    omega=get('wx wy wz')
    return np.r_[pos,q,v,omega]

def eligible(s):
    coords=s[:3]+V@transforms(s[3:7]).T
    if abs(coords[:,2].min())>.001:return 'off_surface'
    if coords[:,0].min()<=-.1:return 'behind_blade'
    if coords[:,0].max()>=.08:return 'at_or_beyond_slot'
    if np.abs(coords[:,1]).max()>.12:return 'outside_lane'
    return 'ready'

def control_states():
    examples={}
    for name,angles in [('flat',[0,0,0]),('flipped',[180,0,0]),('upright',[90,0,0]),
                        ('across',[0,90,0]),('tilt15',[0,15,0]),('no_push',[0,0,0])]:
        rot=Rotation.from_euler('xyz',angles,degrees=True)
        z=-rot.apply(V)[:,2].min()
        examples[name]=np.r_[0,0,z,np.roll(rot.as_quat(),1),np.zeros(6)]
    return examples

@lru_cache(maxsize=12)
def fixture(height,cap,h,stop=True):
    bottom=height/1000
    barrier='<geom name="stop" type="box" pos=".230 0 .046" size=".005 .12 .046"/>' if stop else ''
    sensors=''.join(f'<contact geom1="object" geom2="{g}" data="found force dist" reduce="mindist" num="1"/>' for g in (['blade','roof','table','stop'] if stop else ['blade','roof','table']))
    text=f"""<mujoco>
    <compiler angle="radian"/>
    <option timestep="{h}" integrator="implicitfast" cone="elliptic" impratio="10" iterations="50" ls_iterations="30" tolerance="1e-10"/>
    <default><geom solref=".005 1" solimp=".95 .99 .001" condim="4" friction=".8 .005 .0001"/></default>
    <asset>{meshxml}</asset>
    <worldbody>
    <geom name="table" type="box" pos="{floorxy[0]} {floorxy[1]} -.02" size=".6 .6 .02"/>
    <geom name="roof" type="box" pos=".095 0 {(.092+bottom)/2}" size=".015 .12 {(.092-bottom)/2}"/>
    {barrier}
    {objxml}
    <body name="carriage" pos="-.105 0 .01">
       <joint type="slide" axis="1 0 0" name="rail"/>
       <geom type="box" name="blade" size=".005 .08 .008" mass=".1"/>
    </body></worldbody>
    <actuator><position name="spring" joint="rail" kp="400" kv="12" forcelimited="true" forcerange="{-cap} {cap}"/></actuator>
    <sensor>{sensors}<actuatorfrc actuator="spring"/></sensor>
    </mujoco>"""
    m=mj.MjModel.from_xml_string(text)
    d=mj.MjData(m)
    assert m.nq==8 and m.nv==7 and m.nsensordata==(21 if stop else 16)
    assert np.isclose(m.body('object').mass[0],.05)
    t=np.arange(round(4.55/h))*h
    ctrl=np.interp(t,[0,.1,2.6,2.8,4.05,4.55],[0,0,.25,.25,0,0])[:,None].copy()
    return m,d,ctrl

def run(s,height,cap=2.,h=.001,idle=False,save=False,stop=True):
    m,d,command=fixture(height,cap,h,stop)
    if idle:command=np.zeros_like(command)
    # FULLPHYSICS contains time, object and carriage positions, then their velocities.
    state=np.r_[0.,s[:7],0.,s[7:],0.]
    full,sensors=rollout.rollout(m,d,initial_state=state,control=command)
    full=full[0];sn=sensors[0]
    assert np.all(np.isfinite(full)) and np.allclose(full[:,0],h*np.arange(1,len(full)+1),atol=1e-8)
    assert np.max(abs(sn[:,-1]))<=cap+1e-8
    # The contact sensors describe the step that led to this state.
    stride=round(.005/h)
    history=np.vstack((state,full))
    obs=history[::stride]
    assert len(obs)==911 and np.allclose(obs[:,0],np.arange(911)*.005)
    rot=transforms(obs[:,4:8])
    P=obs[:,None,1:4]+V@rot.transpose(0,2,1)
    extmin=P.min(axis=1);extmax=P.max(axis=1)
    tail=extmin[:,0];tip=extmax[:,0];floor=extmin[:,2]
    speed=np.linalg.norm(obs[:,9:12],axis=1)
    handover=obs[:,0]>=4.30-1e-7
    assert sum(handover)==51
    rests=(abs(floor)<=.001)&(speed<=.02)
    clear=tail>.112
    pushed=bool((sn[:,0]>0).any())
    hit=bool((sn[:,5]>0).any())
    side=np.max(abs(P[:,:,1]),axis=1)
    outside=bool((side>.12).any())
    over=bool(((extmax[:,2]>.092)&(tip>=.08)&(tail<=.11)).any())
    penetration=-min(0.,sn[:,4:-1:5].min())
    bad=penetration>.001 or floor.min() < -.001
    settled=bool(rests[handover].all())
    crossed=bool(clear[handover].all())
    if bad:why='penetration'
    elif outside or over:why='outside_lane'
    elif not pushed:why='missed'
    elif not crossed:why='stopped_at_slot' if hit else 'short'
    elif not settled:why='unsettled'
    else:why='passed'
    def first(mask,t):return round(float(t[np.argmax(mask)]),6) if mask.any() else ''
    out=dict(result=why,passed=int(why=='passed'),pushed=int(pushed),roof_contact=int(hit),crossed=int(crossed),settled=int(settled),
             final_trailing_mm=round(float(tail[-1]*1000),5),min_tail_hold_mm=round(float(tail[handover].min()*1000),5),
             max_hold_mm_s=round(float(speed[handover].max()*1000),5),peak_overlap_mm=round(float(penetration*1000),6),
             max_drive_N=round(float(abs(sn[:,-1]).max()),6),max_side_mm=round(float(side.max()*1000),5),
             first_push_s=first(sn[:,0]>0,history[:-1,0]),first_roof_s=first(sn[:,5]>0,history[:-1,0]),
             first_clear_s=first(clear,obs[:,0]))
    if save:
        block=sn.reshape(len(obs)-1,stride,sn.shape[1])
        return out,dict(t=obs[:,0].copy(),centers=obs[:,1:4].copy(),rot=rot,blade=obs[:,8]-.1,
                        tail=tail,speed=speed,roof=np.r_[0,block[:,:,5].max(1)>0],drive=np.r_[0,block[:,-1,-1]],
                        push=np.r_[0,block[:,:,0].max(1)>0])
    return out

def check(folder,stop=True):
    init(folder)
    result=[]
    for height in [32,70]:
        for name,s in control_states().items():
            assert eligible(s)=='ready'
            out=run(s,height,idle=name=='no_push',stop=stop)
            print(name,height,out['result'],out['final_trailing_mm'],out['peak_overlap_mm'])
            result.append(dict(name=name,height_mm=height,**out))
    return result

def write(p,rows):
    with Path(p).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader();w.writerows(rows)

if __name__=='__main__':
    results=check(folder)
    write(here/'controls.csv',results)
    for r in results:
        if r['name'] in ('flat','flipped') or (r['height_mm']==70 and r['name'] in ('upright','across')):
            assert r['passed'],r
        if r['name']=='no_push':assert not r['passed']
    write(here/'controls_open.csv',check(folder,stop=False))
