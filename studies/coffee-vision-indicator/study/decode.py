"""Decode exact indexed H.264 samples, not unfilled sparse MP4 regions.
Create randomly coded images and report source frame indices and hashes.
"""
import argparse, concurrent.futures, hashlib, json, pathlib, random, re, struct, subprocess, tempfile
from PIL import Image, ImageDraw
from range_fetch import parse_index, children, find
def moov_from_file(path):
 with open(path,'rb') as f:
  p=0
  while True:
   f.seek(p); head=f.read(16)
   n,t=struct.unpack_from('>I4s',head);h=8
   if n==1:n=struct.unpack_from('>Q',head,8)[0];h=16
   if t==b'moov':
    f.seek(p);return f.read(n)
   if n<8:raise ValueError('no moov')
   p+=n
def config(moov):
 root=next(v for t,v in children(moov) if t==b'moov')
 for t,tr in children(root):
  if t!=b'trak':continue
  m=find(tr,b'mdia')
  if find(m,b'hdlr')[8:12]!=b'vide':continue
  stsd=find(find(find(m,b'minf'),b'stbl'),b'stsd')
  typ,entry=next(children(stsd[8:]));assert typ in (b'avc1',b'avc3')
  avcc=find(entry[78:],b'avcC')
  nal_len=(avcc[4]&3)+1
  ptr=6;sps=[];pps=[]
  for arr,n in [(sps,avcc[5]&31)]:
   for _ in range(n):
    size=struct.unpack_from('>H',avcc,ptr)[0];ptr+=2;arr.append(avcc[ptr:ptr+size]);ptr+=size
  n=avcc[ptr];ptr+=1
  for _ in range(n):
   size=struct.unpack_from('>H',avcc,ptr)[0];ptr+=2;pps.append(avcc[ptr:ptr+size]);ptr+=size
  return nal_len,b''.join(b'\x00\x00\x00\x01'+s for s in sps+pps)
 raise ValueError('no AVC config')
def elementary(row,indices):
 first=row["decode_from"];last=row["decode_to"]
 pos,sizes,ordered,keys,nal_len,prefix=indices[row["file"]]
 assert first in keys and last>=first
 # Validate and write every encoded sample explicitly; no reads from unfilled sparse data.
 video=bytearray(prefix)
 with open(row['file'],'rb') as f:
  for k in range(first,last+1):
   f.seek(pos[k]);p=f.read(sizes[k]);assert len(p)==sizes[k]
   q=0
   while q<len(p):
    l=int.from_bytes(p[q:q+nal_len],'big');q+=nal_len
    if l<=0 or q+l>len(p):raise ValueError(f'invalid NAL sample {k}')
    video.extend(b'\x00\x00\x00\x01'+p[q:q+l]);q+=l
   assert q==len(p)
 return bytes(video),[k for k in ordered if first<=k<=last],ordered
def run_one(row,cam,root,codes,indices):
 code=codes[str(row['episode_index'])]; d=root/'frames'/cam/code;d.mkdir(parents=True,exist_ok=True)
 for f in d.glob('*.jpg'):f.unlink()
 n=row['frames']; start=row['start_frame']; first=row['decode_from'];last=row['decode_to']
 pos,sizes,ordered,keys,nal_len,prefix=indices[row['file']]
 assert first in keys and last>=first
 video,decoded_order,ordered=elementary(row,indices)
 # H264 is decoded in presentation order; original timestamps come from MP4 sorted PTS rank.
 selected=ordered[start:start+n]; lookup={k:i for i,k in enumerate(decoded_order)}
 indexes=sorted(set(range(0,n,15))|{59,n-1})
 offsets=[lookup[selected[i]] for i in indexes]
 assert [lookup[k] for k in selected]==list(range(lookup[selected[0]],lookup[selected[0]]+n))
 # Decode all extracted samples with error-abort. Showinfo before select verifies total decode frame count.
 select='+'.join(f'eq(n,{i})' for i in offsets)
 cmd=['ffmpeg','-hide_banner','-xerror','-loglevel','info','-threads','1','-f','h264','-framerate','30','-i','pipe:0','-an','-vf',f"showinfo,select='{select}'",'-fps_mode','vfr','-q:v','2','-threads','1','-y',str(d/'%03d.jpg')]
 result=subprocess.run(cmd,input=bytes(video),capture_output=True,timeout=100)
 stderr=result.stderr.decode(errors='replace')
 if result.returncode:raise RuntimeError(f'{code}/{cam}: {stderr[-1500:]}')
 lines=[l for l in stderr.splitlines() if 'showinfo' in l and 'pts_time:' in l]
 assert len(lines)==len(decoded_order),(code,len(lines),len(decoded_order))
 images=sorted(d.glob('*.jpg'));assert len(images)==len(indexes),(code,len(images),len(indexes))
 return {'clip':code,'camera':cam,'episode_index':row['episode_index'],'run':row['run'],'frames':n,'start_frame':start,'decoded_samples':len(decoded_order),'elementary_sha256':hashlib.sha256(video).hexdigest(),'samples':[{'local_frame':i,'source_frame':start+i,'relative_s':i/30,'file':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for i,p in zip(indexes,images)]}
def sheet(row,root,crop=None):
 samples=row['samples'];w,h=(320,240) if crop is None else (360,240)
 cols=4; total=(len(samples)+cols-1)//cols
 sh=Image.new('RGB',(cols*w,total*(h+23)+28),'white');draw=ImageDraw.Draw(sh)
 draw.text((8,6),f"{row['clip']}   {row['camera']}   relative video clock (s)",fill='black')
 for n,s in enumerate(samples):
  im=Image.open(s['file'])
  if crop:im=im.crop(crop)
  im.thumbnail((w,h));x=(n%cols)*w;y=(n//cols)*(h+23)+28
  sh.paste(im,(x,y));draw.text((x+3,y+h+2),f"{s['relative_s']:.3f}s",fill='black')
 p=root/'sheets'/row['camera'];p.mkdir(parents=True,exist_ok=True);sh.save(p/(row['clip']+'.jpg'),quality=90)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',default='coffee-vision');ap.add_argument('--camera',choices=['front','wrist'],default='front');args=ap.parse_args()
 root=pathlib.Path(args.root);cam=args.camera;rows=json.loads((root/'input'/f'{cam}-clips.json').read_text())
 p=root/'input'/'mask-private.json'
 if p.exists(): codes=json.loads(p.read_text())
 else:
  ids=sorted(r['episode_index'] for r in rows);random.Random(257819).shuffle(ids);codes={str(i):f'V{n+1:02d}' for n,i in enumerate(ids)};p.write_text(json.dumps(codes,indent=2))
 indices={}
 for path in sorted(set(r['file'] for r in rows)):
  m=moov_from_file(path);indices[path]=(*parse_index(m),*config(m))
 with concurrent.futures.ThreadPoolExecutor(4) as ex:
  results=[]
  for r in ex.map(lambda row:run_one(row,cam,root,codes,indices),rows):
   results.append(r);sheet(r,root);print('decoded',r['clip'],len(r['samples']),flush=True)
 (root/'input'/f'{cam}-decoded.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':main()
