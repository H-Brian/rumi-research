"""Headless B601-RS square trial for Rebot-PolicyIK dfc2572.

Uses the SDK's own motion requests, planning, safety checks and in-memory
MuJoCo plant. No transport is opened. Run trials serially or in separate
processes because the two simulated clocks are scoped module patches.
"""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from motorbridge import Mode
from rebot_policyik import sdk_shadow_plant
from rebot_policyik_sdk import PolicyIK, controller, rs_bus
from rebot_policyik_sdk.cli import quiet_planner
from rebot_policyik_sdk.servo_io import FINE_SPEED_DEG_S


def _square(plane, dy_mm):
    # Example 15, fixed 160 mm sides. Respect the order of the four edges.
    vertices = np.zeros((5, 3))
    vertices[:, 1] = 0.001 * dy_mm + np.array([1, -1, -1, 1, 1]) * 0.08
    offset = np.array([1, 1, -1, -1, 1]) * 0.08
    if plane == "front":
        vertices[:, 0], vertices[:, 2] = 0.30, 0.36 + offset
        return vertices, (0., 0., 0.), np.eye(3)
    if plane == "base":
        vertices[:, 0], vertices[:, 2] = 0.28 + offset, 0.08
        return vertices, (0., np.pi / 2, 0.), np.array([[0., 0., 1.], [0., 1., 0.], [-1., 0., 0.]])
    raise ValueError("Expected front or base")


def _setup(payload_g):
    quiet_planner()
    arm = PolicyIK(config_path="rebotarm_rs.yaml", pose_blend=True,
                   max_joint_speed=np.deg2rad(40.), max_fine_speed=np.deg2rad(FINE_SPEED_DEG_S))
    cfg = arm.hardware_config
    if cfg.arm != "rs":
        raise ValueError("Expected RS profile")
    start = arm._geometry.home.copy()
    # The headless copy keeps the SDK's embedded collision hulls and omits
    # visual meshes. Use the original calibrated dynamics and payload logic.
    calibrate = sdk_shadow_plant._calibrated_model
    headless_xml = Path(__file__).resolve().parent / "plant" / "reach.xml"

    def build(_xml, config, payload_kg):
        return calibrate(headless_xml, config, payload_kg)

    with patch.object(sdk_shadow_plant, "_calibrated_model", build):
        plant = sdk_shadow_plant.Plant(start, np.zeros(6), cfg.rate, cfg, payload_kg=payload_g * 0.001)
    bus = arm._bus
    bus.bus = SimpleNamespace(poll_feedback_once=lambda: None)
    bus.motors = plant.handles
    for motor in plant.handles:
        motor.ensure_mode(Mode.MIT, 0.)
        motor.enable()
        bus.enabled.append(motor)
    arm._policy.reset(start)
    arm._previous_q = start
    arm._velocity = np.zeros(6)
    arm._xyz, arm._rotation, _ = arm._policy.fk(start)
    arm._gravity = arm._compute_gravity(start)
    arm._axis_stamps = np.zeros(6)
    arm._stamp = 0.
    arm._ready = arm._running = True
    return arm, plant


def run(plane, dy_mm, payload_g, mode, damping, tolerance_mm=2.0,estimate_g=0):
    """Return samples, vertices and status, including partial traces on failure.

    Columns are time (s) since entry finished, edge 1..4, MuJoCo TCP xyz (m),
    angle error (deg), pose-step calls, nonzero proposals, nonzero accepted
    ramp increments. The three counters are cumulative within each edge.
    """
    vertices, rpy, target = _square(plane, dy_mm)
    if mode not in ("ppo", "dls", "zero"):
        raise ValueError("Expected ppo, dls or zero")
    if mode == "dls" and (not np.isfinite(damping) or damping < 0):
        raise ValueError("Expected finite nonnegative damping")
    samples = []
    status = "ok"
    phase = "setup"
    try:
        arm, plant = _setup(payload_g)
        policy = arm._policy
        ppo = policy.pose_step
        tcp = plant.data.site("tcp")
        dt = plant.period
        tick = entry_ticks = edge = 0
        now = 0.
        calls = nonzero = applied = 0

        def propose(jacobian, residual, velocity):
            nonlocal calls, nonzero
            calls += 1
            if mode == "dls":
                gram = jacobian @ jacobian.T + damping ** 2 * np.eye(6)
                step = jacobian.T @ np.linalg.solve(gram, residual)
            elif mode == "ppo":
                step = ppo(jacobian, residual, velocity)
            else:
                step = np.zeros(6)
            nonzero += int(np.any(step))
            return step

        def drive(predicate, timeout):
            # Invoked with the SDK condition held. Advance its two clocks in
            # place of a background servo and wall-clock wait (sim_pose.py).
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
                        # PlannedMotion._correct records the post-guard ramp
                        # increment in last_action, including post-path steps.
                        applied += int(np.any(policy.last_action))
                if edge:
                    cosine = (np.sum(target * tcp.xmat.reshape(3, 3)) - 1.) / 2.
                    angle = np.rad2deg(np.arccos(np.clip(cosine, -1., 1.)))
                    samples.append(((tick - entry_ticks) * dt, edge, *tcp.xpos,
                                    angle, calls, nonzero, applied))
                if predicate():
                    return True
            return False

        params = dict(tolerance=tolerance_mm * 0.001, timeout=25.)
        with (patch.object(controller, "monotonic", lambda: now),
              patch.object(rs_bus, "monotonic", lambda: now),
              patch.object(controller, "MAX_REFINEMENT_REAPPROACHES", 0),
              patch.object(arm._changed, "wait_for", drive)):
            phase = "entry"
            if not arm.move_to_pose(*vertices[0], *rpy, **params):
                raise TimeoutError("did not settle within 25 s")
            entry_ticks = tick
            if estimate_g:
                from compensation import install
                install(arm,estimate_g)
            with patch.object(policy, "pose_step", propose):
                for edge, goal in enumerate(vertices[1:], 1):
                    phase = f"edge {edge}"
                    calls = nonzero = applied = 0
                    if not arm.move_linear_pose(*goal, *rpy, refine=True, **params):
                        raise TimeoutError("did not settle within 25 s")
    except Exception as exc:
        status = f"{phase}: {type(exc).__name__}: {exc}"
    return dict(samples=np.asarray(samples, dtype=float).reshape(-1, 9),
                vertices=vertices, status=status)
