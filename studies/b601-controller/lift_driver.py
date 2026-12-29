"""B601-RS vertical lift and post-arrival hold in the headless MuJoCo plant.

The mass is fixed to the tool for the whole trial. No pickup or release
is modeled. Use separate processes for concurrent trials (SDK clocks).
"""

from unittest.mock import patch

import numpy as np

from compensation import install
from driver import _setup
from rebot_policyik_sdk import controller, rs_bus


def run(dy_mm, payload_g, estimate_g, descending=False):
    """Return two vertices, samples and status, keeping partial failure traces.

    Each row contains time since lift start (s), phase (1 lift, 2 hold),
    MuJoCo TCP xyz (m), angle to identity (degrees), and cumulative counts
    of DLS calls, nonzero proposals and accepted nonzero ramp increments.
    """
    y = dy_mm * 0.001
    vertices = np.array([[0.30, y, 0.28], [0.30, y, 0.44]])
    if descending:
        vertices=vertices[::-1].copy()
    samples = []
    status, stage = "ok", "setup"
    try:
        arm, plant = _setup(payload_g)
        policy = arm._policy
        tcp = plant.data.site("tcp")
        dt = plant.period
        tick = entry_ticks = phase = 0
        calls = nonzero = applied = 0
        now = 0.

        def dls(jacobian, residual, velocity):
            nonlocal calls, nonzero
            calls += 1
            gram = jacobian @ jacobian.T + 0.15 ** 2 * np.eye(6)
            step = jacobian.T @ np.linalg.solve(gram, residual)
            nonzero += int(np.any(step))
            return step

        def drive(predicate, timeout):
            # Both callers hold the SDK condition. The SDK supplies its own
            # feedback interval for active movement and for stationary hold.
            nonlocal tick, now, applied
            next_feedback = now + arm._feedback_dt()
            for _ in range(int(np.ceil(timeout / dt))):
                tick += 1
                now = tick * dt
                due = now + 1e-10 >= next_feedback
                arm._send_tick(now - dt, dt, due, arm._hold_epoch)
                if due:
                    before = calls
                    arm._feedback_tick(None)
                    next_feedback += arm._feedback_dt()
                    if calls > before and arm._motion_error is None:
                        applied += int(np.any(policy.last_action))
                if phase:
                    cosine = (np.trace(tcp.xmat.reshape(3, 3)) - 1.) / 2.
                    angle = np.rad2deg(np.arccos(np.clip(cosine, -1., 1.)))
                    samples.append(((tick - entry_ticks) * dt, phase, *tcp.xpos,
                                    angle, calls, nonzero, applied))
                if phase == 2:
                    # An idle safety pause can leave _motion_error unset.
                    arm._check_can_move()
                    if arm._hold_reason or arm._motion_error:
                        raise RuntimeError(arm._hold_reason or str(arm._motion_error))
                if predicate():
                    return True
            return False

        params = dict(tolerance=0.002, timeout=25.)
        rpy = (0., 0., 0.)
        with (patch.object(controller, "monotonic", lambda: now),
              patch.object(rs_bus, "monotonic", lambda: now),
              patch.object(controller, "MAX_REFINEMENT_REAPPROACHES", 0),
              patch.object(arm._changed, "wait_for", drive)):
            stage = "entry"
            if not arm.move_to_pose(*vertices[0], *rpy, **params):
                raise TimeoutError("did not settle within 25 s")
            entry_ticks = tick
            stage = "compensation"
            install(arm, estimate_g)
            with patch.object(policy, "pose_step", dls):
                stage, phase = "lift", 1
                if not arm.move_linear_pose(*vertices[1], *rpy, refine=True, **params):
                    raise TimeoutError("did not settle within 25 s")
                stage, phase = "hold", 2
                # Keep the same stationary reference after the SDK returns.
                # No further move or goal dwell is requested.
                last_tick = tick + round(3. / dt)
                with arm._changed:
                    if not drive(lambda: tick == last_tick, 3.):
                        raise TimeoutError("hold did not reach 3 s")
    except Exception as exc:
        status = f"{stage}: {type(exc).__name__}: {exc}"
    return dict(samples=np.asarray(samples, dtype=float).reshape(-1, 9),
                vertices=vertices, status=status)
