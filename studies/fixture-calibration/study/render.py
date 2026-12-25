"""Repeat exact native Bullet state paths as raw pixels with original / expanded reference markers."""
import argparse, pathlib, json, time, concurrent.futures, os
os.environ.setdefault('MUJOCO_GL','egl');os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1');os.environ.setdefault('LP_NUM_THREADS','1')
import sim,mujoco,numpy as np,pybullet as p
from PIL import Image
from vision import observe
from fixture import CAMERAS,ORIGINAL,EXTRA
from retreat_sim import tagged_scene,TAG_G
from physics import body,box,marker,marker_parts,place_parts,capture,Q
ROOT=pathlib.Path('fixture-calibration')
def snap(frame,x):return observe(frame,x['t'],x['grasp_command'],x['open_command'])
def save_example(frame,key,engine,variant,t):
 if key in ('G0-normal','F0-normal','F1-normal') and abs(t-5.0)<1e-6:
  Image.fromarray(frame).save(ROOT/'samples'/f'{key}-{engine}-{variant}.png')
def bullet_render(a,c,baseline):
 client=p.connect(p.DIRECT)
 try:
  floor=body([0,0,-.05],[box((0,0,0),(1,1,.05),(.32,.36,.39,1))],(1,1,.05))
  pad=body([.17,.03,.004],[box((0,0,0),(.07,.07,.004),(.22,.56,.76,1))],(.07,.07,.004))
  for k,v in ORIGINAL.items():place_parts(marker_parts(marker(k,v,.064)),[0,0,0],Q)
  def cube(tid):return body([0,0,.03],[box((0,0,0),(.03,.03,.03),(.78,.28,.2,1))],(.03,.03,.03),.07,.9),marker_parts(marker(tid,(0,-sim.TAG_OFFSET,0),sim.TAG))
  obj,objtag=cube(5);other,othertag=cube(6)
  grip=body([0,0,.22],[box((0,0,.066),(.06,.036,.012),(.26,.30,.35,1))])
  griptag=marker_parts(marker(7,(0,-.038,.066),TAG_G))
  fingers=[body([0,0,0],[box((0,0,0),(.009,.032,.044),(.22,.25,.28,1))]) for _ in range(2)]
  screen=body([0,-2,.2],[box((0,0,0),(.09,.01,.075),(.28,.36,.43,1))])
  extra=[]
  for k,v in EXTRA.items():extra.extend(marker_parts(marker(k,v,.064)))
  name,cam,roll,gain,cast,dynamic=c;key=f'{name}-{a["summary"]["case"]}'
  out=[];old=[]
  for x in a['reference']:
   gp=np.array(x['grip']);pos=[x['x'],x['y'],x['z']];t=x['t']
   for i,f in enumerate(fingers):p.resetBasePositionAndOrientation(f,gp+[(2*i-1)*(.075 if x['open_command'] else .045),0,.025],Q)
   for i,j,k in [(obj,pos,x['quat']),(other,x['otherpos'],x['otherquat']),(grip,gp,Q),(screen,x['screen'],Q)]:
    p.resetBasePositionAndOrientation(i,j,k)
   place_parts(objtag,pos,x['quat']);place_parts(othertag,x['otherpos'],x['otherquat']);place_parts(griptag,gp,Q)
   if baseline:
    place_parts(extra,[10,0,0],Q)
    frame=capture(cam,roll,gain,cast,dynamic,t);old.append(snap(frame,x));save_example(frame,key,'bullet','original',t)
   place_parts(extra,[0,0,0],Q)
   frame=capture(cam,roll,gain,cast,dynamic,t);out.append(snap(frame,x));save_example(frame,key,'bullet','expanded',t)
  return out,old
 finally:p.disconnect(client)
def mujoco_render(a,c,baseline):
 _,_,_,xml=tagged_scene(c,a['summary']['seed'])
 extra=''.join(sim.marker(i,v,.064,f'fixture{i}_') for i,v in EXTRA.items())
 m=mujoco.MjModel.from_xml_string(xml.replace('</worldbody>',extra+'</worldbody>'));d=mujoco.MjData(m)
 def ident(ty,n):return sim.nameid(m,ty,n)
 fL=ident(mujoco.mjtObj.mjOBJ_GEOM,'fingerL');fR=ident(mujoco.mjtObj.mjOBJ_GEOM,'fingerR');camera=ident(mujoco.mjtObj.mjOBJ_CAMERA,'side');main=ident(mujoco.mjtObj.mjOBJ_LIGHT,'main')
 joints=[m.jnt_qposadr[ident(mujoco.mjtObj.mjOBJ_JOINT,n)] for n in ('intendedjoint','decoyjoint')]
 extra_ids=[i for i in range(m.ngeom) if mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,i).startswith('fixture')]
 original=m.geom_pos[extra_ids].copy()
 name,cam,roll,gain,cast,dynamic=c;key=f'{name}-{a["summary"]["case"]}'
 out=[];old=[]
 with mujoco.Renderer(m,height=sim.H,width=sim.W) as renderer:
  for x in a['reference']:
   for j,pos,quat in zip(joints,([x['x'],x['y'],x['z']],x['otherpos']),(x['quat'],x['otherquat'])):
    d.qpos[j:j+7]=list(pos)+[quat[3],*quat[:3]]
   d.mocap_pos[0]=x['grip'];d.mocap_pos[1]=x['screen'];opened=x['open_command'];t=x['t']
   m.geom_pos[fL,0]=-.075 if opened else -.045;m.geom_pos[fR,0]=.075 if opened else .045
   if dynamic=='cam_shift' and t>=3:
    new=np.array(cam)+[.065,.035,.04];m.cam_pos[camera]=new;m.cam_quat[camera]=sim.camquat(sim.xyaxes(new,roll+7))
   if dynamic=='red_step' and t>=3:m.light_diffuse[main]=[1.2,.35,.3]
   if dynamic=='dim_step' and t>=3:m.light_diffuse[main]=[.18,.19,.2];m.light_ambient[main]=[.05,.05,.05]
   def render():
    mujoco.mj_forward(m,d);renderer.update_scene(d,camera='side');return renderer.render()
   if baseline:
    m.geom_pos[extra_ids]=original+[10,0,0];frame=render();old.append(snap(frame,x));save_example(frame,key,'mujoco','original',t)
   m.geom_pos[extra_ids]=original;frame=render();out.append(snap(frame,x));save_example(frame,key,'mujoco','expanded',t)
 return out,old
def task(args):
 split,path,renderer=args;start=time.monotonic();a=json.loads(path.read_text());c=CAMERAS[a['summary']['config']]
 key=path.stem;dest=ROOT/'rendered'/split/renderer;dest.mkdir(parents=True,exist_ok=True)
 if (dest/path.name).exists():return split,renderer,key,'cached'
 fn=bullet_render if renderer=='bullet' else mujoco_render
 expanded,baseline=fn(a,c,split!='archived')
 if split=='archived':
  original_path=pathlib.Path('cross-simulator')/('input' if renderer=='bullet' else 'replay')/'held'/path.name
  v=json.loads(original_path.read_text());assert v['reference']==a['reference'];baseline=v['observations']
 assert len(baseline)==len(expanded)==len(a['reference'])==76
 result=dict(summary=a['summary'],reference=a['reference'],original=baseline,expanded=expanded)
 (dest/path.name).write_text(json.dumps(result,separators=(',',':')))
 return split,renderer,key,round(time.monotonic()-start,2)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--split',choices=['archived','fresh'],required=True);ap.add_argument('--renderer',choices=['bullet','mujoco','both'],default='both');ap.add_argument('--workers',type=int,default=6);ap.add_argument('--limit',type=int);args=ap.parse_args()
 files=sorted((pathlib.Path('cross-simulator/input/held') if args.split=='archived' else ROOT/'input/fresh').glob('*.json'))
 if args.limit:files=files[:args.limit]
 renderers=['bullet','mujoco'] if args.renderer=='both' else [args.renderer]
 tasks=[(args.split,f,r) for f in files for r in renderers]
 with concurrent.futures.ProcessPoolExecutor(args.workers) as ex:
  for result in ex.map(task,tasks):print(*result,flush=True)
