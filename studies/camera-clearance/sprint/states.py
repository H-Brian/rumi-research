"""Export terminal states from CyberStudio's pinch task. H-Brian, 2026-12-29.
Use version a2e99a60cf0aef9705c2c4a3762cd70fcf099c88, Python 3.12,
mujoco-core 4.2.0, NumPy 2.3.5. Both reference and alternative are fixed.
Usage: python states.py ../inputs/pinch -o states.csv
px,py,pz are world metres. Quaternion components are ordered w,x,y,z.
vx,vy,vz and wx,wy,wz are the six unmodified MuJoCo free-joint velocities
(world linear m/s and local angular rad/s). The final 0.5 s checks flat and
face describe orientation alone. The field clear checks hand contacts only.
"""
from pathlib import Path
import argparse, csv, hashlib, io, json, sys, time
import numpy as np
import mujoco as mj

start=time.perf_counter()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('inputs',type=Path,nargs='?',default=Path(__file__).resolve().parent.parent/'inputs'/'pinch')
parser.add_argument('-o','--output',type=Path,default=Path(__file__).resolve().with_name('states.csv'))
parser.add_argument('--holdout',action='store_true',help='Only export the second set of random starts. Supply -o holdout_states.csv.')
args=parser.parse_args()
if args.holdout and args.output.name=='states.csv':parser.error('Use -o holdout_states.csv for the second set.')
here=args.inputs
for filename,digest in {
    'level.json':'358e2c4bc8ed991dac767f61cb110761b0ca34a54e7508f398e90b02591b0467',
    'entries/random-search.json':'c2797de9502056f786145be24fff68fd57437ea4b36921953099b8a66b2a2a03',
}.items():
    if hashlib.sha256((here/filename).read_bytes()).hexdigest()!=digest:
        raise ValueError(f'Unexpected input: {filename}')

def read(name):
    return json.loads((here/name).read_bytes())

level=read('level.json')
for name in ['model','reference']:
    data=(here/level[name]['file']).read_bytes()
    assert hashlib.sha256(data).hexdigest()==level[name]['sha256']
xml=(here/'model.xml').read_text()
assert not any(x in xml for x in ['file=', '<plugin', '<include', '<extension'])
ref=read('reference.json')
knots=read('entries/random-search.json')['policy']['knots']
q=np.array(ref['q'],float)
poses=np.array(ref['object'],float)
held=np.array(ref['contact']).astype(bool).any(axis=1)
k,n=len(q),len(q)+level['control']['settle_steps']
assert (k,n)==(293,333)
release_pin=int(np.argmax(np.linalg.norm(poses[:,:3]-poses[0,:3],axis=1)>.0005))
assert release_pin==110
at=[r['step'] for r in knots]
actions=np.asarray([r['action'] for r in knots])
delta=np.column_stack([np.interp(np.arange(n),at,col) for col in actions.T])
scales=np.array([r['scale'] for r in level['action']['joints']])
M=mj.MjModel.from_xml_string(xml)
assert M.opt.timestep==.005
D=mj.MjData(M)
joints=np.asarray([M.joint(name).id for name in level['control']['joints']])
qa=M.jnt_qposadr[joints]
ctrl=[np.where(M.actuator_trnid[:,0]==j)[0][0] for j in joints]
obj=M.joint('object_free').id
a,b=M.jnt_qposadr[obj],M.jnt_dofadr[obj]
pin=M.equality('pin').id
object_id=M.body('object').id
obj_geom=M.geom('object').id
hand=~np.isin(M.geom_bodyid,[0,object_id,M.body('holder').id])
assert not any(M.geom_bodyid==M.body('holder').id)
lo,hi=M.jnt_range[joints].T
raw=q[np.minimum(np.arange(n),k-1)]
schedules=[np.clip(raw,lo,hi),np.clip(raw+scales*np.clip(delta,-1,1),lo,hi)]
# Express world up in the local coordinates of the piece. The angle between
# the two up vectors ignores yaw around world vertical.
def up(quats):
    quats=np.atleast_2d(quats)
    w,x,y,z=(quats/np.linalg.norm(quats,axis=1,keepdims=True)).T
    return np.column_stack((2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)))

axis=up(poses[-1,3:])[0]
required_lift=.8*np.ptp([poses[0,2],poses[:,2].max()])
def simulate(schedule,offset):
    target=poses.copy()
    target[:,:2]+=np.array(offset)*.001
    mj.mj_resetData(M,D)
    D.qpos[qa]=q[0]
    D.qpos[a:a+7]=target[0]
    D.mocap_pos[0]=target[0,:3]
    D.mocap_quat[0]=target[0,3:]
    D.eq_active[pin]=1
    D.ctrl[ctrl]=q[0]
    mj.mj_forward(M,D)
    actual=np.empty((n,7))
    touches=0
    top_speed=0.
    for t,cmd in enumerate(schedule):
        D.ctrl[ctrl]=cmd
        if t==release_pin:D.eq_active[pin]=0
        if t<n-25:
            mj.mj_step(M,D,nstep=4)
        else:
            for tick in range(4):
                mj.mj_step(M,D)
                for contact in D.contact:
                    i,j=contact.geom
                    if (i==obj_geom and hand[j]) or (j==obj_geom and hand[i]):
                        touches+=1
                        break
            top_speed=max(top_speed,np.linalg.norm(D.qvel[b:b+3]))
        actual[t]=D.qpos[a:a+7]
    assert np.isfinite(actual).all()
    A=actual[:k][held]
    B=target[held]
    lifted=A[:,2].max()-poses[0,2]>=required_lift
    d=np.linalg.norm(A[:,:3]-B[:,:3],axis=1)
    cos=np.abs((A[:,3:]*B[:,3:]).sum(1))/(np.linalg.norm(A[:,3:],axis=1)*np.linalg.norm(B[:,3:],axis=1))
    carried=d.max()<=.03 and cos.min()>=np.cos(np.deg2rad(15))
    xy=np.linalg.norm(actual[-1,:2]-target[-1,:2])
    speed=np.linalg.norm(D.qvel[b:b+3])
    placed=xy<=.04 and speed<=.02
    native=lifted and carried and placed
    tilt=np.rad2deg(np.arccos(np.clip(up(actual[-25:,3:])@axis,-1,1)))
    # Cross-check the tilt calculation using MuJoCo's rotation matrices.
    R=np.zeros(9)
    mj.mju_quat2Mat(R,poses[-1,3:])
    expected_up=R[6:].copy()
    measured=[]
    for quat in actual[-25:,3:]:
        mj.mju_quat2Mat(R,quat)
        measured.append(np.dot(expected_up,R[6:]))
    assert np.allclose(measured,np.cos(np.deg2rad(tilt)),rtol=0,atol=1e-12)
    # Verify which face is down independently from height over the table.
    half_height_mm=1000*(actual[-25:,2]-level['scene']['origin'][2])
    parallel=np.minimum(tilt,180.-tilt).max()<=15.
    if native:
        assert (np.max(np.abs(half_height_mm-12))<1)==parallel
        assert np.max(np.abs(half_height_mm-(12 if parallel else 29)))<1
    terminal=np.concatenate([D.qpos[a:a+7],D.qvel[b:b+6]])
    assert np.isfinite(terminal).all() and abs(np.linalg.norm(terminal[3:7])-1)<1.e-10
    state=dict(zip('px py pz qw qx qy qz vx vy vz wx wy wz'.split(),terminal,strict=True))
    return dict(published_rule=int(native),lift=int(lifted),carry=int(carried),place=int(placed),
                final_xy_mm=1000*xy,final_speed_mm_s=1000*speed,max_tail_speed_mm_s=1000*top_speed,
                final_tilt_deg=tilt[-1],max_tail_tilt_deg=tilt.max(),hand_contact_substeps=touches,
                final_height_mm=half_height_mm[-1],either_flat_face=int(native and parallel and touches==0),
                stricter_rule=int(native and tilt.max()<=15 and touches==0),
                **state, flat=int(parallel), face=int(tilt.max()<=15), clear=int(touches==0))

# The two prior tables supply independent references, recorded as digests.
# Each first digest covers the case key, the three component scores and all
# three verdicts. The second covers the complete earlier CSV including floats.
baseline = {
    'public': ('60bace12e114744953d5d13561e4591902008a02b2916d22f424bee25ccaad0a',
               '641df578d5d6623da2910afc57d2abcd39edc392c0039d05c61c0118c345e6bc'),
    'intermediate': ('6dca073b9294c7490e2e40a0b5580fcb973c46466485e84ae7115a226e70af85',
                     '88728e6f8c613deea21da6183ce3ffbf7f4bcf3faf63f56d4dbcee19c6b262ce'),
}
def check_previous(split, batch):
    fields='method friction x_mm y_mm expected published_rule lift carry place either_flat_face stricter_rule'.split()
    summary=''.join(','.join(str(r[k]) for k in fields)+'\n' for r in batch)
    if hashlib.sha256(summary.encode()).hexdigest()!=baseline[split][0]:
        raise RuntimeError(f'{split} outcomes changed. Stop and inspect platform and inputs.')
    keys=list(batch[0])
    old_fields=keys[keys.index('method'):keys.index('px')]
    table=io.StringIO()
    w=csv.DictWriter(table,fieldnames=old_fields,extrasaction='ignore',lineterminator='\n')
    w.writeheader()
    w.writerows(batch)
    identical=hashlib.sha256(table.getvalue().encode()).hexdigest()==baseline[split][1]
    print(split,len(batch),'matching prior outcomes. Exact table match:',identical,file=sys.stderr)

starts={
    'public':level['score']['starts_mm'],
    'intermediate':[[x,y] for x in [-1,0,1] for y in [-1,0,1] if x or y],
    'fresh':np.random.default_rng(20261229).uniform(-2,2,(16,2)).tolist(),
}
assert len({tuple(v) for group in starts.values() for v in group})==33
if args.holdout:
    extra=np.random.default_rng(20261229).uniform(-2,2,(32,2)).tolist()[16:]
    assert len({tuple(v) for v in extra}|{tuple(v) for group in starts.values() for v in group})==49
    starts={'holdout':extra}
rows=[]
for split,offsets in starts.items():
    first=len(rows)
    for ir,mu in enumerate(level['score']['pad_friction']):
        M.body_mass[object_id]=.05
        M.geom_friction[hand,0]=mu
        mj.mj_setConst(M,D)
        for ic,offset in enumerate(offsets):
            for method,sc in enumerate(schedules):
                result=simulate(sc,offset)
                expected=''
                if split=='public':
                    expected=[level['baseline'],level['examples'][0]][method]['grid'][ir][ic]
                    if result['published_rule']!=expected:
                        raise RuntimeError(f'Published result did not reproduce in cell {ir},{ic}, policy {method}.')
                rows.append(dict(uid=len(rows)+(462 if args.holdout else 0),split=split,start=ic,
                                 method=['reference','tuned'][method],friction=mu,
                                 x_mm=offset[0],y_mm=offset[1],expected=expected,**result))
    if split in baseline:
        check_previous(split,rows[first:])
assert len(rows)==(224 if args.holdout else 462)
with args.output.open('w',newline='',encoding='utf8') as output:
    w=csv.DictWriter(output,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print(len(rows),'terminal states. MuJoCo',mj.__version__,'NumPy',np.__version__,
      'wall seconds',round(time.perf_counter()-start,2),file=sys.stderr)
