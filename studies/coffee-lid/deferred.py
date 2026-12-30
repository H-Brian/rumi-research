"""CPU-only deferred RGB-D rendering for the pinned Coffee workflow.

Capture each camera's MuJoCo visual scene at the usual sensor sample, but
only rasterize frames on an explicit camera request from the graph. Preserve
the frame IDs in the stock ARISE image history. No images are synthesized.
"""
from collections import OrderedDict
import threading,hashlib
import numpy as np
import mujoco as mj
from robosuite.utils.binding_utils import MjSim
from robosuite import macros
from gap.connector.core import Connector
from gap.envs.robosuite_env import RobosuiteEnvAdapter as Base
from arise.backends.robosuite.common.vision_env import VisionRobosuiteEnvAdapter as Vision
from arise.backends.robosuite.common.perturbed_env import PerturbedVisionEnv as Perturbed

scenes=OrderedDict()
seq=0
reads=[]
rendered=0
active=threading.local()
def begin(mode):
    global seq,rendered
    scenes.clear();reads.clear()
    seq=rendered=0

def stats():return dict(scene_samples=seq,rasterized=rendered,reads=reads.copy())

def capture(sim,width=None,height=None,*,camera_name=None,depth=False,mode='offscreen',device_id=-1,segmentation=False):
    global seq
    assert camera_name and depth and not segmentation and width==height==512
    rc=sim._render_context_offscreen
    if width>rc.con.offWidth or height>rc.con.offHeight:
        rc.update_offscreen_size(max(width,rc.model.vis.global_.offwidth),max(height,rc.model.vis.global_.offheight))
    rc.cam.fixedcamid=sim.model.camera_name2id(camera_name)
    rc.cam.type=mj.mjtCamera.mjCAMERA_FIXED
    scn=mj.MjvScene(sim.model._model,maxgeom=1000)
    mj.mjv_updateScene(sim.model._model,sim.data._data,rc.vopt,rc.pert,rc.cam,mj.mjtCatBit.mjCAT_ALL,scn)
    seq+=1
    scenes[seq]=[scn,camera_name,None]
    if len(scenes)>18:scenes.popitem(last=False)
    # Compact frame references internal to the simulator and its lag queue.
    return np.full((1,1,3),seq,dtype=np.int64),np.full((1,1),seq,dtype=np.int64)

def source(fn):
    def pull(w):
        global rendered
        d=fn(w)
        if not getattr(active,'camera',False):raise RuntimeError('frame requested outside observation')
        data={}
        for cam in w.camera_names:
            k=int(d[cam+'_image'][0,0,0])
            v=scenes[k]
            assert v[1]==cam and int(np.ravel(d[cam+'_depth'])[0])==k
            if v[2] is None:
                r=w.env.sim._render_context_offscreen
                r.gl_ctx.make_current()
                mj.mjr_render(mj.MjrRect(0,0,512,512),v[0],r.con)
                v[2]=r.read_pixels(512,512,depth=True)
                rendered+=1
                reads.append((w._sim_step_count,cam,k,hashlib.sha256(v[2][0].tobytes()+v[2][1].tobytes()).hexdigest()))
            rgb,depth=v[2]
            data[cam+'_image']=rgb
            data[cam+'_depth']=depth[:,:,None]
        return data
    return pull

def get(fn):
    def read(w):
        if not getattr(active,'camera',False):
            return Base.get_observation(w)
        return fn(w)
    return read

def install():
    assert macros.IMAGE_CONVENTION=='opengl'
    orig=Connector.get_observation
    def call(c):
        active.camera=True
        try:return orig(c)
        finally:active.camera=False
    Connector.get_observation=call
    MjSim.render=capture
    for cls in (Vision,Perturbed):
        cls._image_source=source(cls._image_source)
        cls.get_observation=get(cls.get_observation)
