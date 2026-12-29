"""Check sign, frame, magnitude and linearity using the simulator's own bias."""
import numpy as np
import mujoco
from driver import _setup
from compensation import gravity_term
arm,plant=_setup(100)
_,empty=_setup(0)
fn=[gravity_term(arm._policy,g) for g in (0,50,100)]
mismatches=[]
for q in [np.zeros(6), *np.random.default_rng(29).uniform(-.7,.7,(10,6))]:
    for obj in (plant,empty):
        obj.data.qpos[:]=q
        obj.data.qvel[:]=0
        mujoco.mj_forward(obj.model,obj.data)
    expected=plant.data.qfrc_bias-empty.data.qfrc_bias
    assert np.array_equal(fn[0](q),np.zeros(6))
    assert np.allclose(fn[1](q),.5*fn[2](q),atol=1e-14)
    mismatches.append(abs(expected-fn[2](q)).max())
print("Worst static torque discrepancy on 11 poses (Nm)",max(mismatches))
assert max(mismatches)<1e-6
