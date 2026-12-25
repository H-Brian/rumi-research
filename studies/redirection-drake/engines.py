"""Two physical backends for the same closed-loop controller. No rendering or hardware."""

import json
from pathlib import Path

import arm
import mujoco as mj
import numpy as np
from pydrake.common.eigen_geometry import Quaternion
from pydrake.math import RigidTransform, RotationMatrix
from pydrake.multibody.plant import MultibodyPlant
from pydrake.multibody.tree import (
    FixedOffsetFrame,
    RevoluteJoint,
    RotationalInertia,
    SpatialInertia,
)
from pydrake.systems.analysis import ResetIntegratorFromFlags, Simulator

GRID = ("mj_rk4", "dr_rk3", "mj_e10", "dr_e10", "mj_e1", "dr_e1")
METHODS = {
    "rk3": ("runge_kutta3", 2),
    "e10": ("semi_explicit_euler", 2),
    "e1": ("semi_explicit_euler", 20),
}
M = arm.MODEL


def build():
    p = MultibodyPlant(time_step=0.0)
    p.mutable_gravity_field().set_gravity_vector(M.opt.gravity)
    parent = p.world_frame()
    for i, name in enumerate(("body0", "body1", "fingertip")):
        b = M.body(name)
        # Principal moments -> central inertia expressed in the link frame.
        w, x, y, z = b.iquat
        Q = RotationMatrix(Quaternion(w, x, y, z)).matrix()
        I = Q @ np.diag(b.inertia) @ Q.T
        J = RotationalInertia(I[0, 0], I[1, 1], I[2, 2], I[0, 1], I[0, 2], I[1, 2])
        spatial = SpatialInertia.MakeFromCentralInertia(
            float(M.body_mass[b.id]), b.ipos, J
        )
        body = p.AddRigidBody(name, spatial)
        X = RigidTransform(b.pos)
        if i < 2:
            base = p.AddFrame(FixedOffsetFrame(f"base{i}", parent, X))
            j = p.AddJoint(
                RevoluteJoint(
                    f"j{i}",
                    base,
                    body.body_frame(),
                    [0.0, 0.0, 1.0],
                    float(M.dof_damping[i]),
                )
            )
            motor = p.AddJointActuator(f"m{i}", j)
            motor.set_default_gear_ratio(1.0)
            motor.set_default_rotor_inertia(float(M.dof_armature[i]))
        else:
            p.WeldFrames(parent, body.body_frame(), X)
        parent = body.body_frame()
    p.Finalize()
    assert p.num_positions() == p.num_velocities() == p.num_actuators() == 2
    return p, body


P, TIP = build()


def torque(u):
    return np.asarray(u, dtype=np.float64) * M.actuator_gear[:, 0]


class Drake:
    def __init__(self, q, v, mode):
        self.sim = Simulator(P)
        self.ctx = self.sim.get_mutable_context()
        P.SetPositionsAndVelocities(self.ctx, np.r_[q, v])
        self.port = P.get_actuation_input_port()
        self.port.FixValue(self.ctx, np.zeros(2))
        scheme, self.n = METHODS[mode]
        self.integ = ResetIntegratorFromFlags(self.sim, scheme, 0.02 / self.n + 1e-14)
        self.integ.set_fixed_step_mode(True)
        self.sim.Initialize()
        self.count = 0

    @property
    def qpos(self):
        return P.GetPositions(self.ctx).copy()

    @property
    def qvel(self):
        return P.GetVelocities(self.ctx).copy()

    def tip(self):
        return P.EvalBodyPoseInWorld(self.ctx, TIP).translation()[:2].copy()

    def step(self, u):
        self.port.FixValue(self.ctx, torque(u))
        self.count += 1
        self.sim.AdvanceTo(self.count / 50.0)
        assert self.integ.get_num_steps_taken() == self.n * self.count, (
            self.count,
            self.n,
            self.integ.get_num_steps_taken(),
        )
        return self.tip()


class Engine:
    def __init__(self, name):
        who, self.mode = name.split("_")
        self.drake = who == "dr"
        self.max_abs_elbow = 0.0
        if not self.drake:
            self.m = mj.MjModel.from_xml_path(str(arm.XML))
            self.n = 2
            if self.mode != "rk4":
                self.n = METHODS[self.mode][1]
                self.m.opt.integrator = mj.mjtIntegrator.mjINT_EULER
                self.m.opt.disableflags |= mj.mjtDisableBit.mjDSBL_EULERDAMP
                self.m.opt.timestep = 0.02 / self.n

    def pose(self, q, v):
        if self.drake:
            return Drake(q, v, self.mode)
        d = mj.MjData(self.m)
        d.qpos[:2] = q
        d.qvel[:2] = v
        mj.mj_forward(self.m, d)
        return d

    def tip(self, d):
        return d.tip() if self.drake else arm.tip(d)

    def step(self, d, u):
        assert np.max(np.abs(u)) <= 1.0
        if self.drake:
            pt = d.step(u)
        else:
            d.ctrl[:] = u
            mj.mj_step(self.m, d, nstep=self.n)
            mj.mj_forward(self.m, d)
            assert d.ncon == d.nefc == 0
            pt = arm.tip(d)
        self.max_abs_elbow = max(self.max_abs_elbow, abs(float(d.qpos[1])))
        assert self.max_abs_elbow < 3
        return pt


def calibrate():
    r = np.random.default_rng(767)
    worst = np.zeros(3)
    for _ in range(96):
        q = r.uniform([-2.0, -0.5], [1.0, 2.5])
        v = r.uniform(-5, 5, 2)
        u = r.uniform(-0.9, 0.9, 2)
        a = arm.pose(q, v)
        a.ctrl[:] = u
        mj.mj_forward(M, a)
        mat = np.empty((4, 4))
        mj.mj_fullM(M, mat, a.qM)
        b = Drake(q, v, "rk3")
        b.port.FixValue(b.ctx, torque(u))
        errors = (
            np.max(abs(b.tip() - arm.tip(a))),
            np.max(abs(P.CalcMassMatrix(b.ctx) - mat[:2, :2])),
            np.max(abs(P.EvalTimeDerivatives(b.ctx).CopyToVector()[2:] - a.qacc[:2])),
        )
        worst = np.maximum(worst, errors)
    print("96 off-task states. Worst tip, inertia, acceleration errors", worst)
    assert np.all(worst < [1e-9, 1e-9, 1e-7])
    for name in GRID:
        e = Engine(name)
        a = e.pose([-0.7, 1.4], [0.02, 0.05])
        for _ in range(56):
            e.step(a, np.array([0.001, 0.0005]))
    Path("work").mkdir(exist_ok=True)
    Path("work/calibration.json").write_text(
        json.dumps(
            dict(
                zip(
                    ["position_m", "inertia_kg_m2", "acceleration_rad_s2"],
                    worst.tolist(),
                    strict=True,
                )
            )
        )
        + "\n"
    )


if __name__ == "__main__":
    calibrate()
