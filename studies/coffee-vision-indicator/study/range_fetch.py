"""Sparse, pinned video byte-ranges; extract only selected clips. CPU-only."""
import argparse, hashlib, json, os, pathlib, struct, subprocess, urllib.request, concurrent.futures, threading, time
import pandas as pd
PIN='eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d'
REPO='nevertmr/so101_coffee_rollouts'
BASE=f'https://huggingface.co/datasets/{REPO}/resolve/{PIN}/'
LIMIT=50_000_000
lock=threading.Lock()
used=0
manifest=[]
def download(path,start,end,dest):
 global used
 n=end-start+1
 with lock:
  if used+n>LIMIT: raise RuntimeError('range budget exceeded')
  used+=n
 req=urllib.request.Request(BASE+path,headers={'Range':f'bytes={start}-{end}','User-Agent':'Rumi-Robotics-vision-pilot/1.0'})
 with urllib.request.urlopen(req,timeout=70) as r:
  if r.status!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {start}-{end}/'):
   raise RuntimeError(f'bad range response: {r.status}, {r.headers.get("Content-Range")}')
  b=r.read(n+1)
  if len(b)!=n: raise RuntimeError(f'bad bytes {len(b)} vs {n}')
 with lock:
  with dest.open('r+b') as f: f.seek(start); f.write(b)
  manifest.append({'source_path':path,'range_start':start,'range_end':end,'bytes':n,'sha256':hashlib.sha256(b).hexdigest()})
 print('range',path.split('/')[-3:],start,end,flush=True)
 return b
def atoms(b,offset=0):
 i=0
 while i+8<=len(b):
  n,t=struct.unpack_from('>I4s',b,i); h=8
  if n==1:
   n=struct.unpack_from('>Q',b,i+8)[0];h=16
  if n==0: n=len(b)-i
  if n<h: raise ValueError((i,n,t))
  yield (offset+i,n,t,h)
  i+=n
def load_index(path,size,dest):
 with dest.open('wb') as f: f.truncate(size)
 a=download(path,0,min(65535,size-1),dest)
 print('atoms',[(p,n,t.decode(errors='replace')) for p,n,t,h in atoms(a)],flush=True)
 # Find the entire moov atom, at start or after mdat. Parse only headers, never assume a particular atom order.
 pos=0
 while pos<size:
  if pos+16<=len(a): header=a[pos:pos+16]
  else: header=download(path,pos,min(pos+15,size-1),dest)
  n,t=struct.unpack_from('>I4s',header); h=8
  if n==1: n=struct.unpack_from('>Q',header,8)[0];h=16
  if n==0: n=size-pos
  if n<h or pos+n>size: raise RuntimeError(f'bad atom {pos} {n} {t}')
  if t==b'moov':
   if pos+n<=len(a): moov=a[pos:pos+n]
   else:
    moov=download(path,pos,pos+n-1,dest)
    # Sparse MP4 still needs initial video bytes for FFmpeg stream probing.
    if pos+n < size:download(path,pos+n,min(pos+n+65535,size-1),dest)
   return moov
  pos+=n
 raise RuntimeError('no moov')
def children(b):
 for p,n,t,h in atoms(b):
  if p+n<=len(b): yield t,b[p+h:p+n]
def find(b,k):
 return next(v for t,v in children(b) if t==k)
def parse_index(moov):
 root=next(v for t,v in children(moov) if t==b'moov')
 track=None
 for t,tr in children(root):
  if t!=b'trak':continue
  m=find(tr,b'mdia')
  if find(m,b'hdlr')[8:12]==b'vide':track=m;break
 if track is None:raise RuntimeError('no video track')
 mdhd=find(track,b'mdhd'); timescale=struct.unpack_from('>I',mdhd,20 if mdhd[0]==1 else 12)[0]
 tbl=find(find(track,b'minf'),b'stbl')
 stsz=find(tbl,b'stsz'); sample_size,count=struct.unpack_from('>II',stsz,4)
 sizes=[sample_size]*count if sample_size else list(struct.unpack_from(f'>{count}I',stsz,12))
 stsc=find(tbl,b'stsc'); ns=struct.unpack_from('>I',stsc,4)[0]; runs=[struct.unpack_from('>III',stsc,8+12*i) for i in range(ns)]
 tables=dict(children(tbl)); offset_type=b'co64' if b'co64' in tables else b'stco'; co=tables[offset_type]; nc=struct.unpack_from('>I',co,4)[0]; offsets=struct.unpack_from('>'+str(nc)+('Q' if offset_type==b'co64' else 'I'),co,8)
 pos=[]; si=0; ri=0
 for ci,off in enumerate(offsets,1):
  while ri+1<len(runs) and runs[ri+1][0]<=ci:ri+=1
  for _ in range(runs[ri][1]):
   pos.append(off);off+=sizes[si];si+=1
 assert si==count
 stts=tables[b'stts']; nt=struct.unpack_from('>I',stts,4)[0]; deltas=[]
 for i in range(nt):
  n,d=struct.unpack_from('>II',stts,8+8*i); deltas.extend([d]*n)
 assert len(deltas)==count
 dts=[];ts=0
 for d in deltas:dts.append(ts);ts+=d
 cto=[0]*count
 if b'ctts' in tables:
  ct=tables[b'ctts'];n=struct.unpack_from('>I',ct,4)[0];cto=[]
  for i in range(n):
   num,off=struct.unpack_from('>Ii' if ct[0] else '>II',ct,8+8*i);cto.extend([off]*num)
  assert len(cto)==count
 pts=[d+c for d,c in zip(dts,cto)]
 # For edit-list shifted timestamps, use sorted presentation order, but require exactly 30 Hz spacing.
 ordered=sorted(range(count),key=lambda i:pts[i])
 assert all(abs((pts[b]-pts[a])*30-timescale)<1 for a,b in zip(ordered,ordered[1:])), (timescale, count)
 if b'stss' in tables:
  st=tables[b'stss']; n=struct.unpack_from('>I',st,4)[0]; keys=[k-1 for k in struct.unpack_from(f'>{n}I',st,8)]
 else: keys=list(range(count))
 print('samples',count,'timescale',timescale,'keyframes',len(keys),'first',pts[ordered[0]],'end',pts[ordered[-1]],flush=True)
 return pos,sizes,ordered,keys
def main():
 global manifest
 ap=argparse.ArgumentParser();ap.add_argument('--root',default='coffee-vision');ap.add_argument('--previous',default='coffee-audit');ap.add_argument('--camera',choices=['front','wrist'],default='front');ap.add_argument('--runs',default='all');args=ap.parse_args()
 root=pathlib.Path(args.root); inp=root/'input'; prev=pathlib.Path(args.previous); cam=args.camera
 x=pd.read_csv(prev/'study/results/episodes.csv',usecols=['episode_index','run','step_index','frames']).query('step_index==6')
 if args.runs!='all':x=x[x.run.isin([f'coffee_new{i:02d}' for i in map(int,args.runs.split(','))])]
 cols=[f'videos/observation.images.{cam}/{k}' for k in ['file_index','from_timestamp','to_timestamp']]
 p=pd.read_parquet(prev/'input/episodes.parquet',columns=['episode_index','length']+cols)
 x=x.merge(p,on='episode_index'); assert all(x.frames==x.length)
 tree_url=f'https://huggingface.co/api/datasets/{REPO}/tree/{PIN}/videos?recursive=true&expand=false'
 with urllib.request.urlopen(tree_url,timeout=40) as r: tree=json.load(r)
 sizes_by_path={e['path']:e['size'] for e in tree if e['type']=='file'}
 result=[]
 for fi,rows in x.groupby(cols[0]):
  path=f'videos/observation.images.{cam}/chunk-000/file-{fi:03d}.mp4'; dst=inp/f'{cam}-{fi:03d}.mp4'
  moov=load_index(path,sizes_by_path[path],dst)
  pos,sizes,ordered,keys=parse_index(moov)
  # Get preceding IDR and all decode samples through end of episode; one extra GOP handles decoder reordering/seeking.
  from bisect import bisect_right
  intervals=[]
  for _,r in rows.iterrows():
   start=round(r[cols[1]]*30);end=round(r[cols[2]]*30); assert end-start==r.frames and end<=len(ordered)
   ss=ordered[start:end]; first=keys[bisect_right(keys,min(ss))-1]; last= min(len(pos)-1, max(ss)+4)
   # Extra preceding/following GOP boundaries are not needed beyond decoder sample dependency, but include until next key.
   last=min(len(pos)-1,keys[bisect_right(keys,max(ss))] if bisect_right(keys,max(ss))<len(keys) else len(pos)-1)
   a=min(pos[k] for k in range(first,last+1)); b=max(pos[k]+sizes[k]-1 for k in range(first,last+1))
   intervals.append((a,b));result.append({'episode_index':int(r.episode_index),'run':r.run,'file':str(dst),'start_frame':start,'end_frame_exclusive':end,'start_timestamp':float(r[cols[1]]),'frames':int(r.frames),'decode_from':first,'decode_to':last,'byte_start':a,'byte_end':b})
  merged=[]
  for a,b in sorted(intervals):
   if merged and a<=merged[-1][1]+1:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
   else:merged.append((a,b))
  print('planned bytes',cam,fi,sum(b-a+1 for a,b in merged),flush=True)
  if sum(b-a+1 for a,b in merged)+used>LIMIT:raise RuntimeError('planned retrieval exceeds cap')
  with concurrent.futures.ThreadPoolExecutor(5) as ex:
   list(ex.map(lambda ab:download(path,*ab,dst),merged))
 (inp/f'{cam}-clips.json').write_text(json.dumps(result,indent=2))
 (inp/f'{cam}-range-manifest.json').write_text(json.dumps({'repo':REPO,'revision':PIN,'bytes':used,'files':manifest},indent=2))
 print('total requested bytes',used,flush=True)
if __name__=='__main__':main()
