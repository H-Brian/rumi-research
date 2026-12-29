"""Compare compensation schedules. Use the commanded TCP for switching."""
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from unittest.mock import patch
import numpy as np
import lift_driver
from compensation import gravity_term
from rebot_policyik.sdk_shadow_plant import MemoryMotor

def trial(args, folder="transfer"):
    direction,y,g,mode,*bias=args
    err=bias[0] if bias else 0
    reported=g*(100+err)//100
    assert reported*100==g*(100+err) and err in (-20,0,20)
    down=direction=='down'
    start=.44 if down else .28
    length=-.16 if down else .16
    history=[]
    entry=[]
    def install(arm,estimate):
        assert len(arm._bus.motors)==6 and all(isinstance(o,MemoryMotor) for o in arm._bus.motors)
        p=arm._policy
        entry.extend(np.r_[arm._previous_q,arm._velocity,p.reference])
        tracker=p.tracking
        original=tracker.torque
        assert estimate==reported
        term=gravity_term(p,estimate)
        def applied(q,ref,*args,**kwargs):
            base=original(q,ref,*args,**kwargs)
            z=p.fk(ref)[0][2]
            f=(z-start)/length
            u=min(1.,max(0.,(f-.70)*5 if mode=="earlier" else (f-.90)*10))
            share={'zero':0.,'half':.5,'full':1.,'ramp':.5+.5*u*u*(3-2*u),'earlier':.5+.5*u*u*(3-2*u)}[mode]
            history.append((f,share,share*estimate) if bias else (f,share))
            return base+term(q)*share
        tracker.torque=applied
    with patch.object(lift_driver,'install',install):
        res=lift_driver.run(y,g,reported,descending=down)
    suffix=f"_{err}" if bias else ""
    name=f"{folder}/{direction}_{y}_{g}_{mode}{suffix}.npz"
    np.savez_compressed(name,direction=direction,dy=y,g=g,mode=mode,error_pct=err,estimate_g=reported,entry=entry,command=history,**res)
    print(name,res['status'],len(res['samples']),len(history),flush=True)

if __name__=='__main__':
    Path("transfer").mkdir(exist_ok=True)
    jobs=list(product(('up','down'),[-30,-15,15,30],[50,100,150],['zero','half','full','ramp']))
    with get_context('fork').Pool(8) as pool:pool.map(trial,jobs,chunksize=1)
