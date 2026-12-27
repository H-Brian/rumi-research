"""Render contact-resolved physics poses into stylized RGB; score causal fall rules."""
import argparse, json, math, statistics, time, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from collections import defaultdict
FPS=20;DT=1/FPS;HZ=120;W=320;H=240
METHODS=('old_rgb_offline','causal_speed','causal_acceleration','causal_relative')
def cam(v):
    p,x,y,fovy=([.46,-.83,.52],[.875,.485,0],[-.184,.332,.925],38) if v==0 else ([-.38,-.84,.55],[.911,-.412,0],[.177,.392,.902],39)
    p=np.array(p);x=np.array(x);x/=np.linalg.norm(x);y=np.array(y);y-=x*np.dot(x,y);y/=np.linalg.norm(y)
    return p,x,y,np.cross(x,y),120/math.tan(math.radians(fovy/2))
def project(c,point):
    p,x,y,z,f=c;d=np.array(point)-p; dep=-d@z
    return (160+f*(d@x)/dep,120-f*(d@y)/dep,dep)
def plane(c,u,w):
    p,x,y,z,f=c;d=-z+x*(u-160)/f+y*(120-w)/f
    return (p+d*(-p[1]/d[1]))[2]
def runs(mask,minimum=1,dt=DT):
    out=[];s=None
    for i,a in enumerate([*mask,False]):
        if a and s is None:s=i
        if not a and s is not None:
            if i-s>=minimum:out.append([s*dt,i*dt])
            s=None
    return out
def labels(rows,p):
    threshold=.1*p['mass']*9.81/HZ
    return runs([s['step']>=60 and s['object'][1]>.035 and s['vel'][1]<-.10 and sum(s['impulses'].values())<threshold for s in rows],3,1/HZ)
def point(p):return [p[0],p[2],p[1]] # Godot y up -> camera z up
def render(rows,p):
    # Pair-shared camera and nuisance seed; independent from labels, same for opening/retaining.
    pair=p['pair']; v=(pair//4)%2; treatment=(pair//4+pair%4)%4
    rng=np.random.default_rng(7000+pair); c=cam(v)
    frames=[]
    for i,s in enumerate(rows[::6]):
        im=Image.new('RGB',(W,H),(48,48,48));draw=ImageDraw.Draw(im)
        pos=np.array(point(s['object']));gp=np.array(point(s['gripper']))
        # Camera-plane calibration error deliberately shared across both objects.
        if treatment==1:pos[1]+=.027;gp[1]+=.027
        draw.rectangle((0,211,W,H),fill=(85,85,85))
        # Draw blue jaw blocks in projection, then cube. Fiducial is a distinct cyan marker.
        for sign in (-1,1):
            jaw=gp+np.array([0,sign*s['gap'],0])
            u,w,dep=project(c,jaw)
            draw.rectangle((u-7,w-11,u+7,w+11),fill=(28,55,165))
        u,w,dep=project(c,pos);rad=c[4]*.025/dep
        noise=.55 if treatment==1 else .15
        u+=rng.normal(0,noise);w+=rng.normal(0,noise)
        draw.rectangle((u-rad,w-rad,u+rad,w+rad),fill=(220,80,25))
        gu,gw,_=project(c,gp+np.array([0,0,.05]));gu+=rng.normal(0,noise);gw+=rng.normal(0,noise)
        draw.rectangle((gu-4,gw-4,gu+4,gw+4),fill=(20,200,245))
        # Treatments use identical scheduled time, not actual fall timing or command type.
        t=i*DT
        if treatment==2 and p['start']-.03<t<p['start']+.15:
            draw.rectangle((u-rad-2,w-rad-2,u+2,w+rad+2),fill=(103,103,103))
        if treatment==3 and p['start']-.12<t<p['start']+.20:
            draw.rectangle((u+18,w-14,u+27,w-5),fill=(220,80,25))
            if p['start']+.02<t<p['start']+.12:draw.rectangle((gu-5,gw-5,gu+5,gw+5),fill=(103,103,103))
        frames.append(np.asarray(im))
    return frames,c,treatment
def observe(frames,c):
    obj=[]; marker=[]; near=[]
    for f in frames:
        r,g,b=np.asarray(f,dtype=np.float32).transpose(2,0,1)
        yy,xx=np.where((r>95)&(r>1.45*g)&(r>1.65*b))
        good=len(xx)>=12
        if good:
            u,w=np.median(xx),np.median(yy);obj.append(plane(c,u,w))
            by,bx=np.where((b>r*1.15)&(b>g*1.06)&(r<150)&(b>25))
            near.append(bool(len(bx) and np.min((bx-u)**2+(by-w)**2)<14**2))
        else:obj.append(np.nan);near.append(False)
        yy,xx=np.where((r<80)&(g>140)&(b>200)&(b>1.1*g))
        marker.append(plane(c,np.median(xx),np.median(yy)) if len(xx)>=12 else np.nan)
    return np.array(obj),np.array(marker),np.array(near)
def predictions(z,g,near):
    vis=np.isfinite(z);old=np.full_like(z,np.nan)
    old[2:-2]=(z[4:]-z[:-4])/(4*DT);old[:2]=(z[2:4]-z[:2])/(2*DT);old[-2:]=(z[-2:]-z[-4:-2])/(2*DT)
    sp=np.full_like(z,np.nan);sp[2:]=(z[2:]-z[:-2])/(2*DT)
    v=np.full_like(z,np.nan);v[1:]=np.diff(z)/DT
    acc=np.full_like(z,np.nan);acc[2:]=(z[2:]-2*z[1:-1]+z[:-2])/(DT**2)
    rel=z-g
    rsp=np.full_like(z,np.nan);rsp[2:]=(rel[2:]-rel[:-2])/(2*DT)
    valid=np.zeros_like(vis);valid[2:]=np.isfinite(rel[2:])&np.isfinite(rel[1:-1])&np.isfinite(rel[:-2])
    return {'old_rgb_offline':vis&~near&(z>.032)&(old<-.10),
      'causal_speed':vis&(z>.032)&(sp<-.22),
      'causal_acceleration':vis&(z>.032)&(v<-.22)&(acc<-3),
      'causal_relative':valid&(z>.032)&(sp<-.22)&(rsp<-.18)}
def iou(a,b):return max(0,min(a[1],b[1])-max(a[0],b[0]))/max(1e-9,max(a[1],b[1])-min(a[0],b[0]))
def score(rows):
    out={}
    pos=[r for r in rows if r['truth']];neg=[r for r in rows if not r['truth']]
    for m in METHODS:
        hits=fa=outside=matched=extra=missing=0;delays=[]
        for r in rows:
            truth=r['truth'];pred=r['predictions'][m];ticks=np.arange(60)*DT
            pred_ticks=[t for t in ticks if any(a-1e-8<=t<b-1e-8 for a,b in pred)]
            hit_ticks=[t for t in pred_ticks if any(a-1e-8<=t<b-1e-8 for a,b in truth)]
            if truth and hit_ticks:
                hits+=1;delays.append(min(t-a for t in hit_ticks for a,b in truth if a-1e-8<=t<b-1e-8))
            if not truth and pred:fa+=1
            if truth and any(not any(a-1e-8<=t<b-1e-8 for a,b in truth) for t in pred_ticks):outside+=1
            rem=list(truth)
            for iv in pred:
                opts=[(iou(iv,t),i) for i,t in enumerate(rem)]
                if opts and max(opts)[0]>=.3:matched+=1;rem.pop(max(opts)[1])
                else:extra+=1
            missing+=len(rem)
        out[m]={'positive_episodes':len(pos),'in_flight_alerts':hits,'negative_episodes':len(neg),'false_alert_episodes':fa,'positive_episodes_with_outside_alert':outside,'episode_f1':2*hits/(len(pos)+hits+fa) if len(pos)+hits+fa else None,'median_delay_s':float(statistics.median(delays)) if delays else None,'interval_matches_iou_0_3':matched,'extra_intervals':extra,'missed_intervals':missing}
    return out
def run(path):
    rows=[]
    for line in Path(path).read_text().splitlines():
        a=json.loads(line);p=a['params'];states=a['states'];assert len(states)==360 and [s['step'] for s in states]==list(range(360))
        truth=labels(states,p);frames,c,condition=render(states,p)
        z,g,near=observe(frames,c);pred=predictions(z,g,near)
        # Confirm a strict causal prefix: truncating the future preserves all available alert decisions.
        for cut in (8,20,35,55):
            past=predictions(z[:cut],g[:cut],near[:cut])
            for m in METHODS[1:]:assert np.array_equal(past[m],pred[m][:cut])
        rows.append({'id':p['id'],'pair':p['pair'],'release_command':p['release_command'],'motion':p['condition'],'observation':condition,'truth':truth,'object_observed':float(np.isfinite(z).mean()),'marker_observed':float(np.isfinite(g).mean()),'predictions':{m:runs(pred[m],2 if m=='old_rgb_offline' else 1) for m in METHODS}})
    all_score=score(rows); r=all_score['causal_relative']; num_pos=r['positive_episodes'];num_neg=r['negative_episodes']
    gate=bool(num_pos>=20 and num_neg>=20 and r['in_flight_alerts']/num_pos>=.8 and r['false_alert_episodes']/num_neg<=.1 and r['episode_f1']>max(all_score[m]['episode_f1'] for m in ('causal_speed','causal_acceleration')))
    return {'episodes':len(rows),'commands_agree':sum(bool(r['truth'])==r['release_command'] for r in rows),'mean_object_observed':statistics.mean(r['object_observed'] for r in rows),'mean_marker_observed':statistics.mean(r['marker_observed'] for r in rows),'all':all_score,'by_motion':{str(i):score([r for r in rows if r['motion']==i]) for i in range(4)},'by_observation':{str(i):score([r for r in rows if r['observation']==i]) for i in range(4)},'gate_pass':gate,'details':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--jolt',required=True);p.add_argument('--godot',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    begin=time.perf_counter();result={'Jolt':run(a.jolt),'GodotPhysics3D':run(a.godot)}
    result['gate_both_engines']=all(result[e]['gate_pass'] for e in ('Jolt','GodotPhysics3D'))
    result['evaluation_wall_s']=time.perf_counter()-begin
    result['input_sha256']={str(Path(f).name):hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in (a.jolt,a.godot)}
    result['source_sha256']={f:hashlib.sha256((Path(__file__).parent/f).read_bytes()).hexdigest() for f in ('PROTOCOL.md','simulate.gd','evaluate.py','project.godot','godotphysics/project.godot')}
    Path(a.out).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({e:{k:v for k,v in result[e].items() if k not in ('details','by_motion','by_observation')} for e in ('Jolt','GodotPhysics3D')},indent=2));print('gate_both_engines',result['gate_both_engines'],'seconds',result['evaluation_wall_s'])
