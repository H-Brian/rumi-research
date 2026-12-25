import argparse, pathlib,json,time,concurrent.futures
from retreat_sim import CONFIGS,run
from sim import CASES
from vision import observe
ROOT=pathlib.Path('marker-lift')
def task(args):
 config,case,seed,split=args;start=time.time()
 ref,obs,summary=run(config,case,seed,observer=observe,save_sample=(ROOT/'input'/'retreat-samples') if split=='dev' and case in ['normal','stuck_grasp','occluded'] else None)
 p=ROOT/'input'/('retreat-'+split);p.mkdir(parents=True,exist_ok=True)
 (p/f'{config[0]}-{case}.json').write_text(json.dumps({'summary':summary,'reference':ref,'observations':obs},separators=(',',':')))
 return summary,time.time()-start
def main():
 p=argparse.ArgumentParser();p.add_argument('--split',choices=['dev','held'],required=True);p.add_argument('--workers',type=int,default=3);args=p.parse_args()
 c=CONFIGS[:2] if args.split=='dev' else CONFIGS[2:]
 tasks=[(x,case,20261300+i,args.split) for i,x in enumerate(c,start=0 if args.split=='dev' else 20) for case in CASES]
 with concurrent.futures.ProcessPoolExecutor(args.workers) as ex:
    for s,t in ex.map(task,tasks):print(s['config'],s['case'],s['truth'],s['first_true_stable'],round(t,2),flush=True)
if __name__=='__main__':main()
