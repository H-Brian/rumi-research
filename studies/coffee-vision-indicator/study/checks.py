"""Verify range contents, source index consistency and a separate native decode spot-check."""
import argparse,hashlib,json,pathlib,subprocess
import pandas as pd
from decode import config,moov_from_file,elementary
from range_fetch import parse_index
def main():
 a=argparse.ArgumentParser();a.add_argument('--root',default='coffee-vision');args=a.parse_args();root=pathlib.Path(args.root);inp=root/'input'
 counts={};nbytes=0; spot={}
 for cam in ['front','wrist']:
  m=json.loads((inp/f'{cam}-range-manifest.json').read_text())
  for entry in m['files']:
   fi=int(pathlib.Path(entry['source_path']).stem.split('-')[-1]);p=inp/f'{cam}-{fi:03d}.mp4'
   with p.open('rb') as f:f.seek(entry['range_start']);b=f.read(entry['bytes'])
   assert hashlib.sha256(b).hexdigest()==entry['sha256']
  nbytes+=m['bytes']
  rows=json.loads((inp/f'{cam}-clips.json').read_text());d=json.loads((inp/f'{cam}-decoded.json').read_text())
  assert len(rows)==len(d)==33
  for r,q in zip(rows,d):
   assert r['episode_index']==q['episode_index'] and r['frames']==q['frames']
   assert [s['local_frame'] for s in q['samples']]==sorted(set(range(0,r['frames'],15))|{59,r['frames']-1})
   for s in q['samples']:
    assert s['source_frame']==r['start_frame']+s['local_frame']
    assert hashlib.sha256(pathlib.Path(s['file']).read_bytes()).hexdigest()==s['sha256']
  counts[cam]=sum(len(r['samples']) for r in d)
  # Native MP4 seek and raw Annex B extraction on an early clip; compare first three full RGB frames.
  r=rows[0];p=r['file'];moov=moov_from_file(p);indices={p:(*parse_index(moov),*config(moov))}
  vid,decoded_order,ordered=elementary(r,indices);offset=decoded_order.index(ordered[r['start_frame']])
  common=['-an','-frames:v','3','-threads','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
  base=['ffmpeg','-hide_banner','-xerror','-loglevel','error','-threads','1']
  native=subprocess.run(base+['-probesize','32','-analyzeduration','1','-ss',f"{r['start_frame']/30:.9f}",'-i',p]+common,capture_output=True,timeout=30)
  raw=subprocess.run(base+['-f','h264','-framerate','30','-i','pipe:0','-vf',f"select='between(n,{offset},{offset+2})'"]+common,input=vid,capture_output=True,timeout=30)
  assert native.returncode==raw.returncode==0,(native.stderr,raw.stderr)
  assert len(native.stdout)==len(raw.stdout)==3*640*480*3 and native.stdout==raw.stdout,(cam,len(native.stdout),len(raw.stdout))
  spot[cam]={'frames':3,'same_rgb_bytes':True,'sha256':hashlib.sha256(raw.stdout).hexdigest()}
 assert nbytes<=100_000_000
 print(json.dumps({'range_hashes_verified':True,'total_media_bytes':nbytes,'sample_hashes_verified':counts,'native_decode_spotcheck':spot},indent=2))
 (root/'results/checks.json').write_text(json.dumps({'range_hashes_verified':True,'total_media_bytes':nbytes,'sample_hashes_verified':counts,'native_decode_spotcheck':spot},indent=2)+'\n')
if __name__=='__main__':main()
