import argparse,json,sys,time,pathlib,hashlib,concurrent.futures
import numpy as np
from sim import CONFIGS,CASES,run
from vision import observe,calibrate,tracks
ROOT=pathlib.Path('marker-lift');OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
def task(args):
 config,case,seed,split=args
 start=time.time()
 ref,obs,summary=run(config,case,seed,observer=observe,save_sample=(ROOT/'input'/'dev') if split=='dev' and case in ['normal','stuck_grasp','occluded','late_disturbance'] else None)
 # Write independently measured state and raw image-corner observations, no ground-truth values enter detector.
 path=ROOT/'input'/split;path.mkdir(parents=True,exist_ok=True)
 rec={'summary':summary,'reference':ref,'observations':obs}
 p=path/f"{config[0]}-{case}.json";p.write_text(json.dumps(rec,separators=(',',':')))
 return summary,time.time()-start
def main():
 p=argparse.ArgumentParser();p.add_argument('--split',choices=['dev','held'],required=True);p.add_argument('--workers',type=int,default=2);args=p.parse_args()
 configs=CONFIGS[:2] if args.split=='dev' else CONFIGS[2:]
 tasks=[(c,case,20261225+i,args.split) for i,c in enumerate(configs,start=0 if args.split=='dev' else 20) for case in CASES]
 # separate processes isolate offscreen rendering; Mesa software only.
 with concurrent.futures.ProcessPoolExecutor(args.workers) as ex:
  for s,secs in ex.map(task,tasks):
   print(s['config'],s['case'],s['truth'],s['first_true_stable'],[round(v,3) for v in s['final_position']],round(secs,2),flush=True)
if __name__=='__main__':main()
