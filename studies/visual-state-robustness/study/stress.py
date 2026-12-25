"""Counterfactual 2D image stress, not independent physical runs."""
import argparse, concurrent.futures, csv, json, math, pathlib, subprocess, sys
import numpy as np
from scipy.signal import fftconvolve
from scipy.ndimage import map_coordinates
from PIL import Image
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/'coffee-vision/study'))
from decode import elementary,moov_from_file,config
from range_fetch import parse_index
# name, dx/dy in original pixels, roll degrees, scale, exposure, channel gain, gamma, dynamic change
SCENARIOS=[
('identity',0,0,0,1,1,(1,1,1),1,None),
('dim_055',0,0,0,1,.55,(1,1,1),1,None),
('bright_160',0,0,0,1,1.6,(1,1,1),1,None),
('gamma_160',0,0,0,1,1,(1,1,1),1.6,None),
('warm',0,0,0,1,1,(1.3,.9,.8),1,None),
('cool',0,0,0,1,1,(.75,1.1,1.3),1,None),
('shift_right40',40,0,0,1,1,(1,1,1),1,None),
('shift_left40',-40,0,0,1,1,(1,1,1),1,None),
('shift_down40',0,40,0,1,1,(1,1,1),1,None),
('shift_right80',80,0,0,1,1,(1,1,1),1,None),
('roll_plus8',0,0,8,1,1,(1,1,1),1,None),
('roll_minus8',0,0,-8,1,1,(1,1,1),1,None),
('scale085',0,0,0,.85,1,(1,1,1),1,None),
('scale115',0,0,0,1.15,1,(1,1,1),1,None),
('combined',40,20,5,1,.70,(1,1,1),1,None),
('red_cast_step',0,0,0,1,1,(1,1,1),1,'red'),
('dim_step',0,0,0,1,1,(1,1,1),1,'dim'),
('stale_lit_patch',0,0,0,1,1,(1,1,1),1,'stale'),
]
W,H=320,240
CENTER=np.array([W/2,H/2])
def geometry(s):
 _,dx,dy,ang,scale,*_=s;theta=math.radians(ang);a=scale*np.array([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]])
 b=CENTER+np.array([dx/2,dy/2])-a@CENTER
 return a,b
def photometric(x,s,frames=None):
 _,_,_,_,_,gain,channels,gamma,dynamic=s
 v=x.astype(np.float32)
 if gamma!=1:v=255*(v/255)**gamma
 v*=np.array(channels,dtype=np.float32)*gain
 if frames is not None:
  if dynamic=='red':v[frames>=66]*=np.array([1.55,.85,.85],dtype=np.float32)
  if dynamic=='dim':v[frames>=66]*=.55
 return np.clip(v,0,255)
def gray(im):
 return (im[:,:,0]*.299+im[:,:,1]*.587+im[:,:,2]*.114).astype(np.float32)
def register(first,template):
 im=gray(first);t=gray(template);t=t-t.mean();h,w=t.shape;n=h*w
 cor=fftconvolve(im,t[::-1,::-1],mode='valid');one=np.ones((h,w),np.float32)
 su=fftconvolve(im,one,mode='valid');ss=fftconvolve(im**2,one,mode='valid')
 den=np.sqrt(np.maximum(ss-su**2/n,1)*np.sum(t*t));score=cor/den
 y,x=np.unravel_index(np.argmax(score),score.shape)
 return np.array([x-55,y-15]),float(score[y,x])
def grid(x0,x1,y0,y1):
 xx,yy=np.meshgrid(np.arange(x0,x1,2),np.arange(y0,y1,2))
 return np.stack([xx.ravel(),yy.ravel()],axis=1)
TARGET=grid(178,239,15,56); NEIGHBOR=grid(239,270,15,56)
def map_coords(points,a,b):
 xy=np.rint((points-b)@np.linalg.inv(a).T).astype(int);good=(xy[:,0]>=0)&(xy[:,0]<W)&(xy[:,1]>=0)&(xy[:,1]<H)
 return np.clip(xy[:,0],0,W-1),np.clip(xy[:,1],0,H-1),good
def vals(fr,points,a,b,s,stale):
 x,y,good=map_coords(points,a,b)
 raw=fr[:,y,x,:].copy()
 raw[:,~good,:]=0
 if s[-1]=='stale':
  is_target=(x>=175)&(x<240)&(y>=13)&(y<57)&good
  raw[:,is_target,:]=stale[y[is_target],x[is_target],:]
 return photometric(raw,s,np.arange(len(fr)))
def warped_first(im,a,b,s,stale):
 xx,yy=np.meshgrid(np.arange(W),np.arange(H));pts=np.stack([xx.ravel(),yy.ravel()],axis=1)
 x,y,good=map_coords(pts,a,b);raw=im[y,x,:].copy();raw[~good]=0
 if s[-1]=='stale':
  sel=(x>=175)&(x<240)&(y>=13)&(y<57)&good;raw[sel]=stale[y[sel],x[sel],:]
 return photometric(raw,s).reshape(H,W,3)
def red(v):return v[:,:,0]-(v[:,:,1]+v[:,:,2])/2
def metric(v):return red(v).mean(axis=1)
def chroma(v):return (red(v)/(v.sum(axis=2)+1)).mean(axis=1)
def trigger(score,contrast=False,valid=True):
 if not valid:return None,'registration_unknown'
 if contrast:
  if np.max(score[:10])>.015:return None,'initial_unresolved'
  q=score-np.mean(score[:10]);th=.055
 else:
  if np.max(score[:10])>8:return None,'initial_unresolved'
  q=score;th=15
 c=0
 for i in range(10,len(q)):
  c=c+1 if q[i]>=th else 0
  if c==3:return i,'confirmed'
 return None,'not_confirmed'
def attempt(row,indices,codes,tmpl,stale):
 video,order,ordered=elementary(row,indices);lookup={k:i for i,k in enumerate(order)};sel=ordered[row['start_frame']:row['end_frame_exclusive']]
 ids=[lookup[k] for k in sel];assert ids==list(range(ids[0],ids[0]+len(sel)))
 cmd=['ffmpeg','-hide_banner','-xerror','-loglevel','error','-threads','1','-f','h264','-framerate','30','-i','pipe:0','-an','-vf','scale=320:240:flags=area,format=rgb24','-threads','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
 p=subprocess.run(cmd,input=video,capture_output=True,timeout=90);assert p.returncode==0,p.stderr[:300];fr=np.frombuffer(p.stdout,dtype=np.uint8).reshape(-1,H,W,3)[ids[0]:ids[-1]+1];assert len(fr)==row['frames']
 output=[]
 for s in SCENARIOS:
  a,b=geometry(s); first=warped_first(fr[0],a,b,s,stale);shift,confidence=register(first,tmpl);valid=confidence>=.65
  fixed=vals(fr,TARGET,a,b,s,stale);reg=vals(fr,TARGET+shift,a,b,s,stale);neighbor=vals(fr,NEIGHBOR+shift,a,b,s,stale)
  ideal=vals(fr,TARGET@a.T+b,a,b,s,stale);ideal_neighbor=vals(fr,NEIGHBOR@a.T+b,a,b,s,stale)
  methods=[('fixed_absolute',metric(fixed),False,True),('registered_absolute',metric(reg),False,valid),('registered_contrast',chroma(reg)-chroma(neighbor),True,valid),('oracle_absolute',metric(ideal),False,True),('oracle_contrast',chroma(ideal)-chroma(ideal_neighbor),True,True)]
  for name,score,contrast,ok in methods:
   conf,state=trigger(score,contrast,ok)
   output.append(dict(clip=codes[str(row['episode_index'])],episode_index=row['episode_index'],run=row['run'],scenario=s[0],method=name,confirm_frame=conf,state=state,estimated_dx_px=int(2*shift[0]),estimated_dy_px=int(2*shift[1]),ncc=round(confidence,5),initial_max=round(float(max(score[:10])),5)))
 return output
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',default='visual-robustness');ap.add_argument('--previous',default='coffee-vision');ap.add_argument('--development-only',action='store_true');args=ap.parse_args();root=pathlib.Path(args.root);prev=pathlib.Path(args.previous);inp=prev/'input'
 rows=json.loads((inp/'front-clips.json').read_text());codes=json.loads((inp/'mask-private.json').read_text());idx={}
 if args.development_only:rows=[r for r in rows if int(r['run'][-2:])<=3]
 for f in sorted({r['file'] for r in rows}):
  m=moov_from_file(f);idx[f]=(*parse_index(m),*config(m))
 tmpl=np.array(Image.open(prev/'frames/front/V22/001.jpg').resize((W,H),Image.Resampling.BOX))[15:80,55:250,:]
 stale=np.array(Image.open(prev/'frames/front/V22/007.jpg').resize((W,H),Image.Resampling.BOX))
 data=[]
 with concurrent.futures.ThreadPoolExecutor(2) as ex:
  for result in ex.map(lambda r:attempt(r,idx,codes,tmpl,stale),rows):
   data+=result;print('scored',result[0]['clip'],flush=True)
 p=root/'results'/('development.csv' if args.development_only else 'stress_events.csv')
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
if __name__=='__main__':main()
