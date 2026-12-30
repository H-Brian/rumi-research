"""Rerun saved actions with unchanged Panda dynamics. Sample fresh cameras for the late check."""
from pathlib import Path
import sys,hashlib,json,random
import numpy as np
import mujoco as mj
from replay import Observer,measure,VisionRobosuiteEnvAdapter
from gap.connector.core import Connector
from collect import state
from types import SimpleNamespace

cams=['agentview','frontview']
def make(repo):
    root=repo.resolve()/'programs/mimicgen/coffee_d1'
    sys.path.insert(0,str(root/'workflow/scripts/close_lid'))
    backend=Observer(json.loads((root/'task.json').read_bytes()))
    e=backend.make_env(render=False,camera='agentview',width=512,height=512,render_gpu=0)
    e.hard_reset=False
    for name in list(e.observation_names):
        if name.endswith(('_image','_depth')):e.modify_observable(observable_name=name,attribute='enabled',modifier=False)
    return e
def replay(e,start):
    s=start['seed']
    np.random.seed(s);random.seed(s);e.reset()
    assert hashlib.sha256(e.sim.data.qpos.tobytes()).hexdigest()==start['initial_hash']
    for a in start['actions']:e.step(np.asarray(a,dtype=np.float64))
    end=state(e)
    mismatch=[x for x in end if end[x]!=start['state'][x]]
    assert not mismatch, (s,mismatch,np.max(np.abs(np.array(end['qpos'])-start['state']['qpos'])))
    assert measure(e)==start['end']
def site(e):
    return np.array(e.sim.data.site_xpos[e.robots[0].eef_site_id])
def watch(e):
    x=measure(e)
    x['xyz']=site(e).tolist()
    m=e.sim.model._model
    q=e.sim.data.qpos[:7]
    x['joint_gap']=float(min(np.min(q-m.jnt_range[:7,0]),np.min(m.jnt_range[:7,1]-q)))
    return x
def image(e,cam):
    # Sample live physics state without touching dynamics. Stock robosuite RGB and depth conventions.
    rgb,depth=e.sim.render(width=512,height=512,camera_name=cam,depth=True)
    w=VisionRobosuiteEnvAdapter(e,camera_names=cams)
    w._current_obs={cam+'_image':rgb,cam+'_depth':depth[:,:,None]}
    block=w._camera_observation(cam,cams.index(cam));block['name']=cam
    frame=Connector._build_camera_frame(None,block)
    seg=e.sim.render(width=512,height=512,camera_name=cam,segmentation=True)[::-1]
    model=e.sim.model._model
    ids=[i for i,b in enumerate(model.geom_bodyid) if model.body(b).name.startswith('gripper')]
    mask=(seg[:,:,0]==mj.mjtObj.mjOBJ_GEOM)&np.isin(seg[:,:,1],ids)
    return frame,mask
