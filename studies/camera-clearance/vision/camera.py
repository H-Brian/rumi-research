"""Pinhole RGB image generator and three image-only height tests.
Pixel coordinates start at the top left. The pixel center of row j is j + 0.5.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import hashlib,io
from xml.etree import ElementTree as ET
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from PIL import Image,ImageDraw,ImageFilter
from prepare import home,read,write
@lru_cache(None)
def mesh(thickness):
    xml=(home.parent/'inputs'/'pinch'/'model.xml').read_bytes()
    assert hashlib.sha256(xml).hexdigest()=='aef6c93506afa1ac3fcb4712159d205518723e7c341832a20b13d0471c3d5dc8'
    v=np.fromstring(ET.fromstring(xml).find('.//mesh[@name="object_mesh"]').get('vertex'),sep=' ').reshape(-1,3)*1000
    v[:,2]*=thickness/24
    hull=ConvexHull(v)
    return v,hull.simplices,hull.equations[:,:3]
def body(row):
    v,tri,norm=mesh(float(row['thickness_mm']))
    R=Rotation.from_quat([float(row[k]) for k in ('qx','qy','qz','qw')]).as_matrix()
    C=1000*np.array([float(row[k]) for k in ('x','y','z')])
    return v@R.T+C,tri,norm@R.T
def focal(w):return w/(2*np.tan(np.pi/6))
def project(pts,w,pitch):
    a=np.deg2rad(pitch)
    x,y,z=np.asarray(pts,float).T
    y=y+500
    z=z-30
    D=y*np.cos(a)+z*np.sin(a)
    return np.column_stack([w/2+focal(w)*x/D,w*9/32-focal(w)*(z*np.cos(a)-y*np.sin(a))/D])
def render(row,w=320,pitch=0.,fault='none'):
    # Artist-defined reflectance, fixed lighting and front faces. No video inputs.
    h=w*9//16;ss=2
    image=Image.new('RGB',(ss*w,ss*h),(43,54,68))
    draw=ImageDraw.Draw(image)
    def points(p):return [tuple(x) for x in np.floor(ss*project(p,w,pitch)).astype(int).tolist()]
    def poly(p,color):draw.polygon(points(p),fill=color)
    def box(x0,x1,y0,y1,z0,z1,rgb):
        def tint(f):return tuple(int(c*f) for c in rgb)
        if x0>0:poly([(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)],tint(.80))
        if x1<0:poly([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],tint(.80))
        for z in ([z1] if z1<30 else [z0] if z0>30 else []):
            poly([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],tint(1.25 if z<30 else .6))
        poly([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],rgb)
    poly([(-700,-470,0),(700,-470,0),(700,600,0),(-700,600,0)],(98,104,113))
    for x in range(-400,401,50):
        draw.line(points([(x,-360,0),(x,500,0)]),fill=(87,92,99),width=1)
    for y in range(-350,501,50):
        draw.line(points([(-800,y,0),(800,y,0)]),fill=(87,92,99),width=1)
    box(-110,-100,-80,80,2,18,(155,162,178))
    box(225,235,-120,120,0,92,(117,124,139))
    box(80,110,-120,120,32,92,(130,140,151))
    # Paint only the visible faces of a convex object. The observed disk is in the staging bay.
    p,faces,norms=body(row)
    screen=points(p)
    eye=np.array([0.,-500.,30.])
    vis=np.einsum('ij,ij->i',eye-p[faces[:,0]],norms)>0
    albedo=np.array([245,129,37] if fault!='gray' else [155,155,155])
    light=np.array([-.35,-.75,.56])
    for face,n in zip(faces[vis],norms[vis]):
        color=tuple((albedo*(.69+.31*max(0,n@light))).astype(int).tolist())
        draw.polygon([screen[i] for i in face],fill=color)
    for x in (-144,144):
        box(x-10,x+10,-132,-128,0,44,(39,43,55))
        if fault=='marker' and x>0:continue
        t=np.linspace(0,2*np.pi,33)
        poly(np.c_[x+6*np.cos(t),np.full(len(t),-132.2),30+6*np.sin(t)],(12,222,232))
    image=image.resize((w,h),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(.55))
    rng=np.random.default_rng(1234567+int(row['uid'])*10000+w+int(pitch*10))
    a=np.asarray(image)
    noisy=np.clip(a.astype(np.int16)+np.rint(rng.normal(0,3,a.shape)).astype(np.int16),0,255).astype(np.uint8)
    f=io.BytesIO()
    Image.fromarray(noisy).save(f,format='JPEG',quality=80,subsampling=2)
    return f.getvalue()
def measure(jpeg):
    """Only receives a JPEG. Never reads a pose, pitch angle, ID or simulation result."""
    a=np.asarray(Image.open(io.BytesIO(jpeg)).convert('RGB'),dtype=np.int16)
    h,w=a.shape[:2];r,g,b=a.transpose(2,0,1)
    orange=(r>=105)&(r-g>=49)&(g-b>=18)
    rows=np.where(orange.sum(1)>=4)[0]
    cyan=(g>115)&(b>115)&(g-r>=50)&(b-r>=50)
    y1=np.where(cyan[:,:w//3])[0];y2=np.where(cyan[:,w-w//3:])[0]
    line=None if min(len(y1),len(y2))<8 else .5*(y1.mean()+y2.mean())+.5
    top=None if len(rows)<4 else float(rows.min()+.5)
    size=None if top is None else float((rows.max()-rows.min()+1)*500/focal(w))
    def choose(a):return 'Try' if a else 'Skip'
    return dict(line=None if line is None else float(line),original=h/2,edge=top,ruler_mm=size,
                choice='Unknown' if top is None or line is None else choose(top>=line),
                fixed='Unknown' if top is None else choose(top>=h/2),
                ruler='Unknown' if size is None else choose(size<=30))
def generate(r):
    out=[]
    top=body(r)[0][:,2].max()
    settings=[(w,p,'none') for w in (320,640) for p in (0.,-.5,.5)]
    settings.extend([(320,0.,fault) for fault in ['gray','marker']])
    for w,p,f in settings:
        frame=render(r,w,p,f)
        m=measure(frame)
        out.append(dict(uid=r['uid'],source=r['source'],width=w,pitch=p,fault=f,top_mm=top,
                        ideal='Try' if top<=30+1e-8 else 'Skip',sha256=hashlib.sha256(frame).hexdigest(),**m))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=[o for group in pool.map(generate,read(home/'cases.csv'),chunksize=2) for o in group]
    write(home/'observations.csv',rows)
    print('Scored',len(rows),'frames')
