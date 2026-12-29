"""Re-evaluate prior endpoints verbatim, then vary disk thickness with mass held fixed."""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from xml.etree import ElementTree as ET
from prepare import home,read,write
sys.path.insert(0,str(home.parent/'sprint'))
import gate as g
def init():
    global current,base,rawmesh,rawobject
    g.init(g.folder)
    base=g.V.copy()
    rawmesh,rawobject=g.meshxml,g.objxml
    current=None
    g.fixture.cache_clear()
def configure(mm):
    global current
    if current==mm:return
    g.fixture.cache_clear()
    current=mm
    g.V=base.copy()
    g.V[:,2]*=mm/24
    if mm==24:
        g.meshxml=rawmesh;g.objxml=rawobject
    else:
        root=ET.fromstring(rawmesh)
        root.set('scale',f'1 1 {mm/24}')
        g.meshxml=ET.tostring(root,encoding='unicode')
        obj=ET.fromstring(rawobject)
        inertia=obj.find('inertial')
        diag=np.fromstring(inertia.get('diaginertia'),sep=' ')
        # The original inertial frame aligns its first axis with the disk normal.
        diag[1:]+=.05*((mm*.001)**2-.024**2)/12
        inertia.set('diaginertia',' '.join(map(str,diag)))
        g.objxml=ET.tostring(obj,encoding='unicode')
    model,d,cmd=g.fixture(32,2,.001)
    gi=model.geom('object').id
    m=model.mesh('object_mesh').id
    i=model.mesh_vertadr[m]
    mv=model.mesh_vert[i:i+model.mesh_vertnum[m]]
    coords=mv@g.transforms(model.geom_quat[gi]).T+model.geom_pos[gi]
    assert np.allclose(np.ptp(coords,axis=0),[.058,.058,.001*mm],rtol=1e-6,atol=1e-8)
def state(r):
    return np.array([float(r[k]) for k in 'x y z qw qx qy qz vx vy vz wx wy wz'.split()])
def run(row,height,dt=.001,save=False):
    configure(float(row['thickness_mm']))
    p=state(row)
    assert g.eligible(p)=='ready'
    return g.run(p,height,h=dt,save=save)
def process(row):
    return [dict(uid=row['uid'],height_mm=height,step_ms=dt*1000,**run(row,height,dt)) for dt in (.001,.0005) for height in [32,70]]
def main():
    init()
    controls=[]
    configure(24.)
    for h in (.001,.0005):
        for name,p in g.control_states().items():
            for height in (32,70):
                out=g.run(p,height,h=h,idle=name=='no_push')
                controls.append(dict(name=name,step_ms=h*1000,height_mm=height,**out))
                want=name in ('flat','flipped','tilt15') or (name in ('upright','across') and height==70)
                if name!="tilt15":assert out["passed"]==int(want),(name,height,out)
                elif not out["passed"]:print("Flagged optional tilted case",name,height,h,out["peak_overlap_mm"],flush=True)
    write(home/'mj_controls.csv',controls)
    cases=read(home/'cases.csv')
    with ProcessPoolExecutor(max_workers=3,initializer=init) as pool:
        results=[o for each in pool.map(process,cases,chunksize=6) for o in each]
    old={}
    for step,stem in [(1,'primary'),(.5,'half_step')]:
        for prefix in ('','holdout_'):
            for row in read(home.parent/'sprint'/(prefix+stem+'.csv')):
                if row['start_status']=='ready':
                    old[step,int(row['uid']),int(row['height_mm'])]=row
    checked=0
    for r in results:
        if int(r['uid'])>=1000:continue
        a=old[r['step_ms'],int(r['uid']),r['height_mm']]
        assert all(str(v)==a[k] for k,v in r.items() if k!='step_ms'),(a,r)
        checked+=1
    print(len(results),'evaluations,',checked,'prior dynamic checks identical')
    assert checked==804 and len(results)==1524
    write(home/'mj_results.csv',results)
if __name__=='__main__':main()
