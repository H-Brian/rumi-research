"""Simulation only. This path is specific to the Panda and Coffee cameras."""
import numpy as np
from scipy.spatial.transform import Rotation as R
from scene import site,watch

def clamp(x):return min(max(x,0.),1.)
def smooth(x):
    t=clamp(x)
    return t*t*(3-2*t)
def orientation(e):
    return e.sim.data.site_xmat[e.robots[0].eef_site_id].reshape(3,3).copy()
def vector_cap(x,limit):
    return x*min(1.,limit/(np.linalg.norm(x)+1e-12))
def run_path(e,branch):
    pos=site(e);rot=orientation(e)
    for i in range(1,121):
        a=np.zeros(7)
        if branch=='move':
            u=smooth((i-11)/80)
            target=pos*(1-u)+np.array([.04,0,1.86])*u
            target[2]=pos[2]+.115*smooth(i/18)+(1.86-pos[2]-.115)*smooth((i-13)/77)
            roll=R.from_euler('y',-np.pi/2*smooth((i-23)/65)).as_matrix()
            attitude=roll@rot
            a[:3]=vector_cap((target-site(e))/.05,.97)
            a[3:6]=vector_cap(R.from_matrix(attitude@orientation(e).T).as_rotvec()/.5,.7)
        e.step(a)
        yield i,a,watch(e)
