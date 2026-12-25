"""Gate the real LeRobot worker. The only actions reaching MuJoCo are network predictions."""

import json
import sys
import time
from types import SimpleNamespace

import numpy as np
from lerobot.inference import RTCInferenceEngine
from lerobot.policies.rtc.configuration_rtc import RTCConfig
from tests.inference.rtc_helpers import ControlledPolicy, Pipeline, stop

from arm import (
    KINDS,
    ROOT,
    SEEDS,
    TASKS,
    H,
    decide,
    fit,
    pose,
    scenes,
    state,
    step,
    tip,
    xy,
)

FPS = 50
PERIOD = 8
OBS = ["q0", "q1", "v0", "v1", "red.x", "red.y", "blue.x", "blue.y"]
ACT = ["u0", "u1"]


def spec(names):
    return {"dtype": "float32", "shape": (len(names),), "names": names}


class Worker(ControlledPolicy):
    """Borrow the CPU test fixture's configuration and semaphore only."""

    def __init__(self, net):
        super().__init__()
        self.net = net
        self.config.chunk_size = self.config.n_action_steps = H
        self.log = []

    def predict_action_chunk(
        self, batch, *, inference_delay=0, prev_chunk_left_over=None, **kwargs
    ):
        obs = batch["observation.state"].flatten()
        task = batch["task"][0]
        result = decide(self.net, obs, task)
        self.log.append((task, obs.numpy().copy(), result[0].numpy().copy()))
        if not self.release.acquire(timeout=15):
            raise TimeoutError("model gate")
        return result


def dist(p, g):
    return float(np.linalg.norm(p - g) * 1000)


def probe(net, d, targets, want, pred):
    # Same physical state and color order. Change just the token.
    x = state(d, targets)
    same = decide(net, x, TASKS[want])[0].numpy()
    other = decide(net, x, TASKS[1 - want])[0].numpy()
    np.testing.assert_array_equal(same, pred)
    old = pose(d.qpos[:2], d.qvel[:2])
    fresh = pose(d.qpos[:2], d.qvel[:2])
    rest = pose(d.qpos[:2], [0, 0])
    target = targets[want]
    start = dist(tip(d), target)
    zero = dist(step(rest, same[0]), target)
    for k in range(PERIOD):
        a = step(fresh, same[k])
        b = step(old, other[k])
        if k == 0:
            first = dist(a, target)
    return {
        "start": start,
        "first": first,
        "rest": zero,
        "new8": dist(a, target),
        "old8": dist(b, target),
    }


def run(net, start, targets, initial, branch):
    d = pose(start, [0, 0])
    np.testing.assert_allclose(xy(start), tip(d), atol=1e-10)
    goal = initial if branch == "same" else 1 - initial
    old, new = TASKS[initial], TASKS[goal]
    p = Worker(net)
    e = RTCInferenceEngine(
        policy=p,
        preprocessor=Pipeline(),
        postprocessor=Pipeline(),
        robot_wrapper=SimpleNamespace(
            robot_type="mock", action_features={}, supports_hold=True
        ),
        rtc_config=RTCConfig(enabled=True, execution_horizon=4),
        rtc_queue_threshold=H - PERIOD,
        dataset_features={"observation.state": spec(OBS), "action": spec(ACT)},
        task=old,
        fps=FPS,
        device="cpu",
    )
    runtime = e._runtime
    q = e.action_queue
    t = 0
    runtime.clock = lambda: t / FPS
    moves = []
    requests = []
    evidence = None

    def wait(test):
        until = time.monotonic() + 10
        while not test():
            if time.monotonic() > until or e.failed:
                raise RuntimeError(
                    (t, branch, len(p.log), e.failure_traceback, runtime.failure)
                )
            time.sleep(0.0004)

    def ask(task):
        e._robot.observation_time = t / FPS
        x = state(d, targets)
        e.notify_observation(dict(zip(OBS, x.tolist(), strict=True)))
        wait(lambda: len(p.log) > len(requests))
        assert len(p.log) == len(requests) + 1
        name, seen, commands = p.log[-1]
        np.testing.assert_array_equal(x, seen)
        with runtime.lock:
            req = runtime.pending
            assert req is not None and req.observation.capture_time == t / FPS
            assert req.observation.task == name == task
        # The next refill may only use its own capture, never a recycled observation.
        with e._obs_lock:
            e._obs_holder["obs"] = None
        requests.append([t, name, False])
        return commands

    def accept():
        p.release.release()
        wait(lambda: runtime.pending is None and q.qsize() == H)
        with runtime.lock:
            assert runtime.last_accept["accepted"]
            src = q.snapshot().provenance
            assert len(src) == H and len({v.request_id for v in src}) == 1
            assert all(
                v.task == requests[-1][1] and v.capture_time == t / FPS for v in src
            )
        requests[-1][2] = True

    e.start()
    try:
        e.resume()
        for block in range(7):
            task = old if block in (0, 1) else new
            commands = ask(task)
            if block == 1 and branch == "before":
                assert e.set_task(new) and e._hold.requested and q.empty()
                assert not e.dispatch_allowed()
                e.acknowledge_hold()
                e._robot.observation_time = t / FPS
                e.notify_observation(
                    dict(zip(OBS, state(d, targets).tolist(), strict=True))
                )
                p.release.release()
                wait(lambda: not e._hold.requested)
                task = new
                commands = ask(new)
            accept()
            if block == 1 and branch != "before":
                changed = e.set_task(new)
                assert changed == (branch == "after") and not e._hold.requested
            if block > 0 and branch != "same" and task == new and evidence is None:
                evidence = probe(net, d, targets, goal, commands)
            for i in range(PERIOD):
                assert e.dispatch_allowed()
                actual = e.get_action(None).numpy()
                assert e.dispatched_task == task == runtime.current.task
                assert runtime.current.capture_time == (t - i) / FPS
                assert np.array_equal(actual, commands[i])
                pt = step(d, actual)
                t += 1
                moves.append(
                    [len(requests), TASKS.index(task), *actual.tolist(), *pt.tolist()]
                )
            assert q.qsize() == H - PERIOD and not e.failed
        assert len(requests) == len(p.log)
    finally:
        stop(e)
    return {"requests": requests, "moves": moves, "probe": evidence}


def score(row, goals, initial, branch):
    goal = initial if branch == "same" else 1 - initial
    m = row["moves"]
    ds = [dist(np.array(a[-2:]), goals[goal]) for a in m[7:]]
    at = next((t for t in range(3, 49) if max(ds[t - 2 : t + 1]) <= 15), None)
    stats = {
        "reach_tick": at,
        "off_task": sum(a[1] != goal for a in m[8:]),
        "end_mm": round(ds[-1], 4),
    }
    if branch != "same":
        f = row["probe"]
        i = stats["off_task"]
        assert [a[1] for a in m[8:]] == [initial] * i + [goal] * (48 - i)
        for k, v in [("start", i), ("first", i + 1), ("new8", i + PERIOD)]:
            assert abs(f[k] - ds[v]) < 1e-7
        stats.update({k: round(v, 5) for k, v in f.items()})
    return stats


def evaluate(kind, seed, smoke=False):
    net = fit(kind, seed)
    out = []
    for scene, (q, g) in enumerate(scenes(894, 1) if smoke else scenes()):
        for initial in (0, 1):
            triple = {
                b: run(net, q, g, initial, b) for b in ("before", "after", "same")
            }
            assert triple["before"]["moves"][:8] == triple["after"]["moves"][:8]
            assert triple["after"]["moves"][:16] == triple["same"]["moves"][:16]
            assert triple["before"]["requests"][1] == [8, TASKS[initial], False]
            assert all(x[2] for x in triple["after"]["requests"])
            if scene == 0 and initial == 0 and seed == SEEDS[0] and kind == KINDS[0]:
                example = {"q": q.tolist(), "targets": g.tolist(), "traces": triple}
                (ROOT / ("smoke.json" if smoke else "example.json")).write_text(
                    json.dumps(example, indent=2) + "\n"
                )
            out.append(
                dict(
                    kind=kind,
                    seed=seed,
                    scene=scene,
                    initial=initial,
                    **{b: score(row, g, initial, b) for b, row in triple.items()},
                )
            )
    if not smoke:
        (ROOT / f"{kind}-{seed}.json").write_text(json.dumps(out) + "\n")
    print("complete", kind, seed, len(out), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "smoke":
        evaluate(KINDS[0], SEEDS[0], True)
    else:
        seed = int(sys.argv[1])
        assert seed in SEEDS
        for kind in KINDS:
            evaluate(kind, seed)
