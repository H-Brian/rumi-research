"""Private test: pinned, actual ManiSkill arrays; no upstream files changed."""
from pathlib import Path
import ast,collections,hashlib,io,itertools,json,time,types,zipfile,os,sys
import h5py,numpy as np,pyarrow as pa,pyarrow.parquet as pq
ROOT=Path(os.environ.get("NIGHTBENCH_COMPARE_ROOT", Path(__file__).resolve().parent / "inputs")).resolve()
sys.path.insert(0, str(ROOT / "code"))
from nightbench.mix_data import load_source
from calibra.schema.episode import Episode,EpisodeMetadata
from calibra.leakage import find_leakage

REV='d674485bbffdd533914e52d272fdda34c0515608'
# Fixed tasks and modes; only the joint-delta RL representation for datasets with several variants.
SOURCES=[
 ('PegInsertionSide-v1','motionplanning/trajectory'),('PegInsertionSide-v1','rl/trajectory'),
 ('PickCube-v1','motionplanning/trajectory'),('PickCube-v1','rl/trajectory.none.pd_joint_delta_pos.physx_cuda'),
 ('LiftPegUpright-v1','rl/trajectory.none.pd_joint_delta_pos.physx_cuda')]
SEED=20261225
# Extract the unmodified pure identity functions (other imports belong to the CLI).
code=ast.parse((ROOT/'code/doctor_identity.py.txt').read_text())
nodes=[x for x in code.body if isinstance(x,ast.FunctionDef) and x.name in ('_column_bytes','evidence_hashes') or isinstance(x,ast.Assign) and any(getattr(y,'id','') in ('BOOKKEEPING_COLUMNS','LABEL_COLUMNS') for y in x.targets)]
dscope={'np':np,'hashlib':hashlib,'LoadedDataset':object}
exec(compile(ast.Module(body=nodes,type_ignores=[]),'doctor_identity','exec'),dscope)
doctor=dscope['evidence_hashes']

def read_source(task,src):
 with zipfile.ZipFile(ROOT/(task+'.zip')) as z:
  nm=task+'/'+src
  meta=json.loads(z.read(nm+'.json'))
  with h5py.File(io.BytesIO(z.read(nm+'.h5')),'r') as f:
   rows=[]; shapes=set(); names=set()
   assert len(f)==len(meta['episodes'])
   for i,e in enumerate(meta['episodes']):
    g=f['traj_'+str(e['episode_id'])]
    a=g['actions'][:]; t=len(a)
    assert t==e['elapsed_steps'] and a.dtype==np.float32
    parts=[]
    g['env_states'].visititems(lambda k,v:parts.append((k,v[:])) if isinstance(v,h5py.Dataset) else None)
    parts.sort(key=lambda x:x[0])
    assert all(x.shape[0]==t+1 and x.ndim==2 and x.dtype==np.float32 for _,x in parts)
    robot=np.concatenate([x[:-1] for k,x in parts if k.startswith('articulations/')],axis=1)
    full=np.concatenate([x[:-1] for k,x in parts],axis=1)
    assert np.isfinite(full).all() and np.isfinite(a).all()
    shapes.add((full.shape[1],robot.shape[1],a.shape[1]))
    names.add(tuple(k for k,x in parts))
    rows.append(dict(id=i,original_id=e['episode_id'],seed=int(e['episode_seed']),a=a,full=full,robot=robot,kind='original'))
  assert len(shapes)==1
 return rows,dict(archive=nm,shapes=list(shapes),state_names_examples=[list(x) for x in sorted(names)[:5]],n_state_name_variants=len(names),meta_total=len(meta['episodes']))

def pairs_for_values(values):
 groups=collections.defaultdict(list)
 for i,k in enumerate(values):
  if k is not None:groups[k].append(i)
 return { (i,j) for ids in groups.values() for i,j in itertools.combinations(ids,2)}

def assess_pairs(pred,gt):
 return dict(tp=len(pred&gt),fp=len(pred-gt),fn=len(gt-pred),pred=len(pred))

def scene_pairs(rows,key):
 starts=np.stack([r[key][0] for r in rows]).astype(np.float64)
 seeds=np.array([r['seed'] for r in rows])
 result={}
 # Same calculation as NB-010: max absolute coordinate difference, with published exact and 1e-12 tolerances.
 for tol in [0,1e-12,1e-7,1e-6,1e-4]:
  tp=fp=fn=0
  for i in range(len(rows)-1):
   pred=(np.max(np.abs(starts[i+1:]-starts[i]),axis=1)<=tol)
   gt=seeds[i+1:]==seeds[i]
   tp+=int(np.sum(gt&pred));fp+=int(np.sum(~gt&pred));fn+=int(np.sum(gt&~pred))
  result[str(tol)]=dict(tp=tp,fp=fp,fn=fn)
 return result

def digest(x):
 h=hashlib.sha256();h.update(str(x.shape).encode());h.update(x.tobytes());return h.digest()

def nb_hashes(rows,key):
 root=ROOT/'adapted'
 root.mkdir(exist_ok=True)
 (root/'meta').mkdir(exist_ok=True);(root/'data').mkdir(exist_ok=True)
 vectors=[r[key] for r in rows]; actions=[r['a'] for r in rows]
 lengths=[len(a) for a in actions]
 state=np.concatenate(vectors); action=np.concatenate(actions)
 def arr(a):return pa.FixedSizeListArray.from_arrays(pa.array(a.reshape(-1),type=pa.float32()),a.shape[1])
 table=pa.table({'episode_index':pa.array(np.repeat(np.arange(len(rows),dtype=np.int32),lengths)),
 'frame_index':pa.array(np.concatenate([np.arange(n,dtype=np.int32) for n in lengths])),
 'observation.state':arr(state),'action':arr(action)})
 info={'total_frames':len(action),'total_episodes':len(rows),'features':{'observation.state':{'dtype':'float32','shape':[state.shape[1]]},'action':{'dtype':'float32','shape':[action.shape[1]]}}}
 (root/'meta/info.json').write_text(json.dumps(info))
 pq.write_table(table,root/'data/episodes.parquet',compression='zstd')
 schema,eps=load_source(root)
 assert len(eps)==len(rows)
 return [e['motion'] if not e['constant'] else None for _,e in sorted(eps.items())],sum(e['constant'] for e in eps.values())

def doctor_hashes(rows,key):
 data=types.SimpleNamespace(episodes_data=[types.SimpleNamespace(episode_index=i,length=len(r['a']),columns={'observation.state':r[key],'action':r['a']}) for i,r in enumerate(rows)])
 return list(doctor(data).values())

def retake_hashes(rows,key):
 # Exactly the duplicate hash from check_dataset, including to_mat's float64 conversion.
 return [hashlib.md5(np.round(r[key].astype(float),4).tobytes()).hexdigest() if len(r[key])>=10 else None for r in rows]

def score_split(rows,train,val,hashes):
 known={hashes[i] for i in train if hashes[i] is not None}
 match={i for i in val if hashes[i] is not None and hashes[i] in known}
 return match

def calc_calibra(rows,key,train,val):
 def ep(i):
  r=rows[i]; return Episode(EpisodeMetadata(str(i)),np.arange(len(r['a']),dtype=float),{'state':r[key]},r['a'])
 res=find_leakage((ep(i) for i in train),(ep(i) for i in val))
 pred={int(x.val_episode) for x in res.pairs if x.kind in ('exact','near_identical')}
 exact={int(x.val_episode) for x in res.pairs if x.kind=='exact'}
 near={int(x.val_episode) for x in res.pairs if x.kind=='near_identical'}
 soft={int(x.val_episode) for x in res.pairs if x.kind=='suspicious'}
 return pred,dict(exact=sorted(exact),near=sorted(near),soft=sorted(soft),status=res.status,threshold=res.near_identical_threshold)

def summarize(rows,train,val,pred):
 seeds={rows[i]['seed'] for i in train}
 pos={i for i in val if rows[i]['seed'] in seeds}
 return dict(tp=len(pred&pos),fp=len(pred-pos),fn=len(pos-pred),tn=len(set(val)-pos-pred),
             positives=len(pos),negatives=len(set(val)-pos),
             exact_plants=sum(i in pred for i in val if rows[i]['kind']=='exact'),
             ulp_plants=sum(i in pred for i in val if rows[i]['kind']=='ulp'),
             natural_fp_examples=[rows[i]['original_id'] for i in sorted(pred-pos)[:10]])

def run(task,mode):
 started=time.monotonic()
 rows,details=read_source(task,mode)
 N=len(rows); gt=pairs_for_values([r['seed'] for r in rows]); ap=pairs_for_values([digest(r['a']) for r in rows])
 details.update(n=N,distinct_seeds=len({r['seed'] for r in rows}),same_seed_pairs=len(gt),action_exact_pairs=assess_pairs(ap,gt),frames=sum(len(r['a']) for r in rows))
 details['scene_full']=scene_pairs(rows,'full')
 details['scene_robot']=scene_pairs(rows,'robot')
 rng=np.random.default_rng(SEED)
 # Split episodes randomly before looking at outputs, and separately split entire seeds.
 perm=rng.permutation(N);nval=round(.2*N)
 v_random=sorted(perm[:nval]);t_random=sorted(perm[nval:])
 seed_list=np.array(sorted({r['seed'] for r in rows}));valid_seeds=set(rng.permutation(seed_list)[:round(.2*len(seed_list))])
 v_clean=[i for i,r in enumerate(rows) if r['seed'] in valid_seeds];t_clean=[i for i,r in enumerate(rows) if r['seed'] not in valid_seeds]
 assert not {rows[i]['seed'] for i in t_clean}&{rows[i]['seed'] for i in v_clean}
 # 20 unmodified copies and 20 copies with precisely one state value advanced by 1 float32 ULP.
 # Each plant uses a different training seed; original clean test split stays present.
 chosen=[]; seen=set()
 for i in rng.permutation(t_clean):
  if rows[i]['seed'] not in seen:
   chosen.append(int(i));seen.add(rows[i]['seed'])
   if len(chosen)==40:break
 assert len(chosen)==40
 for k,i in enumerate(chosen):
  r=dict(rows[i]);r['id']=len(rows);r['kind']='exact' if k<20 else 'ulp'
  if k>=20:
   for key in ['full','robot']:
    r[key]=r[key].copy()
    # nonzero gauge coordinate, deterministic selection: first nonzero element at first step
    j=int(np.flatnonzero(r[key][0]!=0)[0])
    before=r[key][0,j]
    r[key][0,j]=np.nextafter(before,np.float32(np.inf))
    assert r[key][0,j]!=before
  rows.append(r)
 v_plant=v_clean+list(range(N,len(rows)))
 for key in ['full','robot']:
  print('RUN',task,mode,key,'n',N,flush=True)
  nb,excluded=nb_hashes(rows,key)
  dr=doctor_hashes(rows,key);rt=retake_hashes(rows,key)
  method_hashes={'nightbench':nb,'doctor_identity':dr,'retake_round_state':rt}
  res=dict(excluded=excluded,all_natural_pairs={m:assess_pairs(pairs_for_values(h[:N]),gt) for m,h in method_hashes.items()},splits={})
  for label,tr,va in [('random',t_random,v_random),('grouped_plus_plants',t_clean,v_plant)]:
   sr={m:summarize(rows,tr,va,score_split(rows,tr,va,h)) for m,h in method_hashes.items()}
   if key=='full' or label=='grouped_plus_plants':
    pred,extra=calc_calibra(rows,key,tr,va)
    sr['calibra']=summarize(rows,tr,va,pred)
    sr['calibra'].update(near_count=len(extra['near']),exact_count=len(extra['exact']),soft_count=len(extra['soft']),threshold=extra['threshold'])
   res['splits'][label]=sr
  details[key]=res
 details['seconds']=round(time.monotonic()-started,2)
 return details

if __name__=='__main__':
 report={'revision':REV,'seed':SEED,'sources':[]}
 for task,mode in SOURCES:
  try:
   d=run(task,mode);report['sources'].append(dict(task=task,mode=mode,**d))
   print('RESULT',json.dumps(report['sources'][-1]),flush=True)
  except Exception as e:
   import traceback;traceback.print_exc();report['sources'].append(dict(task=task,mode=mode,error=repr(e)))
  (ROOT/'result.json').write_text(json.dumps(report,indent=2))
