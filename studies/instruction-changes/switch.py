"""Drive LeRobot's actual local inference workers with a controlled policy and logical clock."""

import itertools
import json
import time
from collections import deque
from pathlib import Path

import numpy as np
import torch
from lerobot.inference import SyncInferenceEngine
from lerobot.policies.pretrained import PreTrainedPolicy
from lerobot.policies.rtc.configuration_rtc import RTCConfig
from tests.inference.rtc_helpers import (
    ControlledPolicy,
    Pipeline,
    make_engine,
    observe,
    stop,
)


def direction(task):
    return 1 if task == "pick" else -1


class Tagged(ControlledPolicy):
    """Action is [direction, serial number]. Ignore context, never blend predictions."""

    count_queued_actions = PreTrainedPolicy.count_queued_actions
    _action_queue_attrs = ("_action_queue",)

    def __init__(self, size, wrong=False):
        super().__init__()
        self.config.chunk_size = self.config.n_action_steps = size
        self.tags = []
        self.wrong = wrong
        self._action_queue = deque()
        self.hook = None

    def generate(self, task, gate):
        self.tags.append(task)
        ident = len(self.tags)
        if gate:
            assert self.release.acquire(timeout=8), "model gate timed out"
        elif self.hook:
            self.hook()
        sign = direction(task)
        if self.wrong and task != self.tags[0]:
            sign = -sign
        return torch.tensor([sign, ident], dtype=torch.float32).repeat(
            1, self.config.chunk_size, 1
        )

    def predict_action_chunk(
        self, batch, *, inference_delay=0, prev_chunk_left_over=None, **kwargs
    ):
        return self.generate(batch["task"][0], True)

    def select_action(self, batch):
        if not self._action_queue:
            self._action_queue.extend(self.generate(batch["task"], False).unbind(1))
        return self._action_queue.popleft()


def read_action(engine, p, obs=None):
    a = engine.get_action(obs)
    assert a is not None
    sign, ident = a.tolist()
    task = p.tags[int(ident) - 1]
    assert task == engine.dispatched_task
    return int(sign), int(ident), task


def async_case(mode, n, refill, delay, when, reverse=False, wrong=False):
    p = Tagged(n, wrong)
    engine = make_engine(
        policy=p,
        rtc_queue_threshold=refill,
        rtc_config=RTCConfig(enabled=(mode == "guided"), execution_horizon=4),
    )
    old, new = ("left", "pick") if reverse else ("pick", "left")
    if reverse:
        engine.set_task(old)
    t = 0
    engine._runtime.clock = lambda: t / 30
    q = engine.action_queue

    def wait(check):
        deadline = time.monotonic() + 6
        while not check():
            if engine.failed or time.monotonic() > deadline:
                raise RuntimeError(
                    (
                        mode,
                        n,
                        refill,
                        delay,
                        when,
                        t,
                        p.tags,
                        engine.failure_traceback,
                        engine._runtime.failure,
                    )
                )
            time.sleep(0.0005)

    def notify():
        engine._robot.observation_time = t / 30
        observe(engine)

    def tick():
        nonlocal t
        assert engine.dispatch_allowed()
        row = read_action(engine, p)
        t += 1
        notify()
        return row

    def finish(k):
        p.release.release()
        wait(lambda: engine._runtime.pending is None and q.qsize() >= k)
        # Take the runtime lock to ensure the accept operation has ended.
        with engine._runtime.lock:
            assert engine._runtime.last_accept["accepted"]

    engine.start()
    try:
        engine.resume()
        notify()
        wait(lambda: len(p.tags) == 1)
        finish(n)
        for _ in range(n - refill):
            assert tick() == (direction(old), 1, old)
        wait(lambda: len(p.tags) == 2)
        assert p.tags == [old, old] and q.qsize() == refill
        at = t
        before = when == "before"
        if before:
            assert engine.set_task(new)
            assert (
                engine._hold.requested and not engine.dispatch_allowed() and q.empty()
            )
            engine.acknowledge_hold()
            notify()
            p.release.release()
            wait(lambda: not engine._hold.requested)
            notify()
        else:
            finish(n)
            if when == "same":
                assert not engine.set_task(old)
                for _ in range(refill + 1):
                    assert tick()[2] == old
                return {"unchanged_ticks": refill + 1, "hold": engine._hold.requested}
            assert engine.set_task(new)
            assert not engine._hold.requested
        assert t == at
        trace = []
        # Let the real engine request another chunk at its own refill threshold.
        while q.qsize() > refill:
            trace.append(tick())
        wait(lambda: len(p.tags) == 3)
        assert p.tags[2] == new
        for _ in range(delay):
            if before:
                assert not engine.dispatch_allowed()
                t += 1
                notify()
            else:
                trace.append(tick())
        finish(n - delay)
        for _ in range(n + refill + 1):
            trace.append(tick())
            if trace[-1][2] == new:
                break
        assert trace[-1][2] == new and trace[-1][1] == 3 and not engine.failed
        assert all(
            task == old and sign == direction(old) and ident < 3
            for sign, ident, task in trace[:-1]
        )
        fresh_ok = trace[-1][0] == direction(new)
        assert fresh_ok != wrong
        return {
            "old": len(trace) - 1,
            "first_new_tick": t - at - 1,
            "first_correct": fresh_ok,
            "from_first_prediction": sum(x[1] == 1 for x in trace),
            "from_second_prediction": sum(x[1] == 2 for x in trace),
        }
    finally:
        stop(engine)


def sync_case(when):
    p = Tagged(12)
    e = SyncInferenceEngine(
        p,
        Pipeline(),
        Pipeline(),
        {"action": {"dtype": "float32", "shape": (2,), "names": ["x", "id"]}},
        ["x", "id"],
        "pick",
        "cpu",
        "mock",
    )
    obs = {"observation.state": np.zeros(2, dtype=np.float32)}
    if when == "during":
        p.hook = lambda: e.set_task("left")
    else:
        assert read_action(e, p, obs) == (1, 1, "pick")
        assert len(p._action_queue) == 11
        e.set_task("left")
    out = [read_action(e, p, obs)]
    p.hook = None
    if out[0][2] == "pick":
        out.append(read_action(e, p, obs))
    assert out[-1] == (-1, 2, "left")
    return len(out) - 1


def replay(old, wait, deadline):
    # Axis points toward the new target. Stop once the new target is reached.
    x = 0
    for i in range(deadline):
        x += -1 if i < old else 0 if i < old + wait else 1
        if x >= 6:
            return True
    return False


def run():
    rows = []
    for mode, n, k, d in itertools.product(
        ("guided", "append"), (12, 20), (4, 8), (0, 2)
    ):
        pair = {"mode": mode, "size": n, "refill": k, "new_delay": d}
        for when in ("before", "after"):
            pair[when] = async_case(mode, n, k, d, when)
        rows.append(pair)
    control = {}
    for m in ("guided", "append"):
        control[m] = {
            "no_change": async_case(m, 12, 4, 0, "same"),
            "reverse": async_case(m, 12, 4, 2, "after", reverse=True),
            "wrong": async_case(m, 12, 4, 2, "before", wrong=True),
        }
    control["sync_old"] = {k: sync_case(k) for k in ("during", "between")}
    return {"pairs": rows, "controls": control}


def main():
    a = run()
    assert a == run(), "unstable traces"
    a["repeat_identical"] = True
    a["replay"] = {}
    for limit in (12, 24):
        r = {}
        for mode in ("guided", "append"):
            pairs = [p for p in a["pairs"] if p["mode"] == mode]
            for when in ("before", "after"):
                obs = [p[when] for p in pairs]
                r[mode + "_" + when] = sum(
                    replay(x["old"], x["first_new_tick"] - x["old"], limit) for x in obs
                )
            r[mode + "_matched_wait"] = sum(
                replay(0, p["after"]["first_new_tick"], limit) for p in pairs
            )
        r["immediate"] = replay(0, 0, limit)
        a["replay"][str(limit)] = r
    Path("results.json").write_text(json.dumps(a, indent=2) + "\n")
    print(a["controls"], a["replay"])


if __name__ == "__main__":
    main()
