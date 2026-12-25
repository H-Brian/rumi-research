"""Frozen right/left lamp cue. No publisher labels are read here."""
import argparse, concurrent.futures, csv, hashlib, json, pathlib, subprocess
import numpy as np
from decode import config,moov_from_file,elementary
from range_fetch import parse_index
def first_on(score,baseline=True):
 if baseline and not np.all(score[:10]<=8):return None,None,'no initial OFF baseline'
 count=0
 for i,x in enumerate(score):
  if baseline and i<10:continue
  count=count+1 if x>=15 else 0
  if count==3:return i-2,i,'observed ON'
 return None,None,'not observed'
def score(row,indices,codes):
 video,decoded_order,ordered=elementary(row,indices)
 lookup={k:i for i,k in enumerate(decoded_order)}; selected=ordered[row['start_frame']:row['end_frame_exclusive']]
 ids=[lookup[k] for k in selected];assert ids==list(range(ids[0],ids[0]+row['frames']))
 filt='crop=458:98:20:30,format=rgb24'
 cmd=['ffmpeg','-hide_banner','-xerror','-loglevel','error','-threads','1','-f','h264','-framerate','30','-i','pipe:0','-an','-vf',filt,'-threads','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
 p=subprocess.run(cmd,input=video,capture_output=True,timeout=100);assert p.returncode==0,p.stderr[:300]
 raw=np.frombuffer(p.stdout,dtype=np.uint8).reshape(-1,98,458,3);assert len(raw)==len(decoded_order)
 raw=raw[ids[0]:ids[-1]+1]
 def region(x0,x1,y0,y1):
  a=raw[:,y0-30:y1-30,x0-20:x1-20,:].astype(np.float32)
  return np.mean(a[:,:,:,0]-(a[:,:,:,1]+a[:,:,:,2])/2,axis=(1,2))
 right=region(355,478,30,112);left=region(20,135,45,128)
 result=dict(clip=codes[str(row['episode_index'])],episode_index=row['episode_index'],run=row['run'],frames=row['frames'],elementary_sha256=hashlib.sha256(video).hexdigest(),right_min_first10=round(float(right[:10].min()),4),right_max_first10=round(float(right[:10].max()),4),left_max_first10=round(float(left[:10].max()),4))
 for key,seq,base in [('right',right,True),('right_no_baseline',right,False),('left',left,True),('left_no_baseline',left,False)]:
  first,confirm,state=first_on(seq,base);result.update({key+'_first_on_frame':first,key+'_confirm_frame':confirm,key+'_state':state})
 return result,[{'clip':result['clip'],'frame':i,'right_red_excess':round(float(r),4),'left_red_excess':round(float(l),4)} for i,(r,l) in enumerate(zip(right,left))]
def main():
 a=argparse.ArgumentParser();a.add_argument('--root',default='coffee-vision');args=a.parse_args();root=pathlib.Path(args.root)
 inp=root/'input';rows=json.loads((inp/'front-clips.json').read_text());codes=json.loads((inp/'mask-private.json').read_text())
 indices={}
 for f in sorted({r['file'] for r in rows}):
  m=moov_from_file(f);indices[f]=(*parse_index(m),*config(m))
 out=root/'results';out.mkdir(exist_ok=True);results=[];frames=[]
 with concurrent.futures.ThreadPoolExecutor(4) as ex:
  for r,fr in ex.map(lambda r:score(r,indices,codes),rows):
   results.append(r);frames+=fr
   print(r['clip'],r['right_confirm_frame'],flush=True)
 (out/'lamp_events.json').write_text(json.dumps(results,indent=2)+'\n')
 with (out/'frame_scores.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(frames[0]));w.writeheader();w.writerows(frames)
if __name__=='__main__':main()
