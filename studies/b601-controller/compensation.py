"""Static tool-load compensation in this simulated RS plant only."""
import numpy as np
import pinocchio as pin

def gravity_term(policy, grams):
    if not np.isfinite(grams) or not 0 <= grams <= 180:
        raise ValueError("Outside pilot mass range")
    m=policy.model
    data=m.createData()
    frame=m.getFrameId(policy.frame)
    def correction(q):
        J=pin.computeFrameJacobian(m,data,policy.model_q(q),frame,pin.LOCAL_WORLD_ALIGNED)
        return (grams*.001*9.81)*J[2,:6].copy()
    return correction

def install(arm,estimate_g):
    # Add upstream of the unmodified SDK effort limits and damping.
    from rebot_policyik.sdk_shadow_plant import MemoryMotor
    assert all(isinstance(x, MemoryMotor) for x in arm._bus.motors) and len(arm._bus.motors)==6
    if not estimate_g:return
    tracker=arm._policy.tracking
    original=tracker.torque
    extra=gravity_term(arm._policy,estimate_g)
    def with_weight(q,*args,**kwargs):
        return original(q,*args,**kwargs)+extra(q)
    tracker.torque=with_weight
