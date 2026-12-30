"""Exploratory physics follow-up with matched actions, including a timed hold control."""
import argparse
import hashlib
import json
from pathlib import Path
import random

import numpy as np

from bench import judge
from collect import state
from motion import run_path
from scene import make, image, cams, watch, replay


def initialize(e, src, stop):
    if not stop:
        replay(e, src)
        return
    seed = src["seed"]
    np.random.seed(seed)
    random.seed(seed)
    e.reset()
    assert hashlib.sha256(e.sim.data.qpos.tobytes()).hexdigest() == src["initial_hash"]
    j = e.sim.model.joint_name2id("coffee_machine_lid_main_joint0")
    assert e.sim.model._model.jnt_limited[j]
    e.sim.model._model.jnt_range[j, 0] = np.deg2rad(16.)
    for action in src["actions"]:
        e.step(np.array(action, float))


def paired(e, src, dest):
    seed = src["seed"]
    rows = []
    if not (src["success"] and src["verification"] and src["end"]["clear"]):
        return rows
    j = e.sim.model.joint_name2id("coffee_machine_lid_main_joint0")
    lower = float(e.sim.model._model.jnt_range[j, 0])
    for stop in (False, True):
        condition = "stop" if stop else "ordinary"
        for branch in ("wait", "move"):
            try:
                initialize(e, src, stop)
                if branch == "wait":
                    baseline = state(e)
                else:
                    assert state(e) == baseline
                history = [watch(e)]
                for step, _, sample in run_path(e, branch):
                    history.append(sample)
                    if step not in (20, 120):
                        continue
                    views = [image(e, cam) for cam in cams]
                    pixels = [int(mask.sum()) for _, mask in views]
                    a, cloud = judge([f for f, _ in views], src["machine"], False)
                    key = f"{condition}-{branch}-{step}"
                    np.savez_compressed(dest.parent / "clouds" / f"{seed}-{key}-native.npz", points=cloud)
                    stable = all(x["clear"] and x["pod"] and x["lid"] != stop
                                 and x["native"] != stop for x in history)
                    rows.append(dict(seed=seed, case=key, depth="native", stable=stable,
                                     hinge_deg=sample["lid_deg"], lid_closed=sample["lid"],
                                     pod=sample["pod"], task=sample["native"],
                                     gripper_pixels=sum(pixels), **a))
                    print(seed, key, round(sample["lid_deg"], 2), a["height"], a["guarded"], stable)
            finally:
                e.sim.model._model.jnt_range[j, 0] = lower
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("starts", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("seeds", type=int, nargs="+")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output.parent / "clouds").mkdir(exist_ok=True)
    env = make(args.repo)
    try:
        for seed in args.seeds:
            target = args.output / f"{seed}.json"
            if target.exists():
                continue
            src = json.loads((args.starts / target.name).read_bytes())
            rows = paired(env, src, args.output)
            tmp = target.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(seed=seed, rows=rows), indent=2, allow_nan=False) + "\n")
            tmp.rename(target)
    finally:
        env.close()
