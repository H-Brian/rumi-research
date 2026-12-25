"""Bounded exact MP4 ranges from SoTac. Select predeclared red-cup episodes."""
import sys,pathlib,json,concurrent.futures,hashlib,urllib.request
import pandas as pd
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/'coffee-vision/study'))
import range_fetch as rf
from bisect import bisect_right
PIN='7d1afea96bfa96290d339690c5440e67baa700fc';rf.PIN=PIN;rf.REPO='Jingyi-Z/sotac';rf.BASE=f'https://huggingface.co/datasets/{rf.REPO}/resolve/{PIN}/';rf.LIMIT=65_000_000
IDS=[93,94,95,96,97,98,99,100,101,102,105,106]
def main():
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--camera',choices=['top','wrist'],default='top');a.add_argument('--root',default='visual-robustness');args=a.parse_args();root=pathlib.Path(args.root);inp=root/'input';cam=args.camera
 tree=json.loads((inp/'sotac-tree.json').read_text());by={x['path']:x['size'] for x in tree if x['type']=='file'}
 x=pd.read_parquet(inp/'sotac-file-000.parquet');x=x[x.episode_index.isin(IDS)]
 cols=[f'videos/observation.images.{cam}/{k}' for k in ['file_index','from_timestamp','to_timestamp']]
 results=[]
 for fi,rows in x.groupby(cols[0]):
  path=f'videos/observation.images.{cam}/chunk-000/file-{fi:03d}.mp4';dst=inp/f'sotac-{cam}-{fi:03d}.mp4'
  moov=rf.load_index(path,by[path],dst);pos,sizes,ordered,keys=rf.parse_index(moov)
  intervals=[]
  for _,r in rows.iterrows():
   start=round(r[cols[1]]*30);end=round(r[cols[2]]*30);assert end-start==r.length and end<=len(ordered),(r.episode_index,start,end,r.length)
   ss=ordered[start:end];first=keys[bisect_right(keys,min(ss))-1];last=min(len(pos)-1,keys[bisect_right(keys,max(ss))] if bisect_right(keys,max(ss))<len(keys) else len(pos)-1)
   startbyte=min(pos[k] for k in range(first,last+1));endbyte=max(pos[k]+sizes[k]-1 for k in range(first,last+1));intervals.append((startbyte,endbyte))
   results.append(dict(episode_index=int(r.episode_index),file=str(dst),start_frame=start,end_frame_exclusive=end,frames=int(r.length),decode_from=first,decode_to=last,byte_start=startbyte,byte_end=endbyte))
  merged=[]
  for a,b in sorted(intervals):
   if merged and a<=merged[-1][1]+1:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
   else:merged.append((a,b))
  print('planned',cam,fi,sum(b-a+1 for a,b in merged),flush=True)
  if sum(b-a+1 for a,b in merged)+rf.used>rf.LIMIT:raise RuntimeError('download cap')
  with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(lambda ab:rf.download(path,*ab,dst),merged))
 (inp/f'sotac-{cam}-clips.json').write_text(json.dumps(results,indent=2))
 (inp/f'sotac-{cam}-manifest.json').write_text(json.dumps(dict(repo=rf.REPO,revision=PIN,bytes=rf.used,files=rf.manifest),indent=2))
 print('bytes',rf.used,flush=True)
if __name__=='__main__':main()
