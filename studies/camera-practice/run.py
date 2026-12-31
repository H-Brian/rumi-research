"""SO-101 simulation only. Run in this directory. No hardware interface."""

import os

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "LP_NUM_THREADS"):
    os.environ[key] = "1"
os.environ.setdefault("MUJOCO_GL", "egl")

import argparse
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import chain
from pathlib import Path

import mujoco as mj
import numpy as np

from fetch import fetch
from score import METHODS

sys.path.insert(0, str(Path("inputs").resolve()))
SIZE = 128
N = 40


def detect(rgb):
    """Find the red cube on an otherwise neutral table with known camera geometry."""
    red, green, blue = rgb.astype(int).transpose(2, 0, 1)
    rows, cols = np.where((red > 60) & (red - green > 30) & (red - blue > 30))
    if len(cols) < 3:
        return None
    pixels = np.array([cols.mean() + 0.5 - SIZE / 2, SIZE / 2 - rows.mean() - 0.5])
    return np.array([0.25, 0]) + pixels * (0.68 / SIZE)


def fill(pool, already, n):
    """Farthest-point coverage on a 1 mm ruler. Ties favor the nearer target."""
    ids = list(already)
    planned = [pool[s] for s in ids]
    for _ in range(n):
        target = max(
            range(160, 396), key=lambda t: round(min(abs(t / 10 - x) for x in planned), 8)
        )
        planned.append(target / 10)
        ids.append(
            min((s for s in pool if s not in ids), key=lambda s: (abs(pool[s] - target / 10), s))
        )
    return ids[len(already) :]


def failure_first(pool, start, probes):
    promoted = [s for s, score in probes if score == 0][:2]
    return promoted + fill(pool, start + promoted, 4 - len(promoted))


@lru_cache(1)
def setup():
    import bench
    from learn import demos

    teacher = bench.fit(list(demos("inputs/original.parquet")), range(50))
    env = bench.make()
    env.model.vis.quality.offsamples = 0
    cam = mj.MjvCamera()
    cam.azimuth, cam.elevation = 90, -90
    cam.lookat[:] = [0.25, 0, 0.016]
    cam.distance = 0.34 / np.tan(np.deg2rad(env.model.vis.global_.fovy / 2))
    renderer = mj.Renderer(env.model, height=SIZE, width=SIZE)
    assert env._N_SUBSTEPS == 4 and env.model.opt.timestep == 0.005
    return teacher, env, cam, renderer


def block(b, stress=False):
    import bench
    from learn import polar

    teacher, env, cam, renderer = setup()
    pool = {
        int(seed): r
        for seed, _, _, r in np.load("inputs/bank.npy").reshape(24, 600, 4)[b]
        if 16 <= r <= 39.5
    }
    with open("inputs/collection.csv") as file:
        rows = [
            r for r in csv.DictReader(file) if r["source"] == "new" and int(r["starter"]) == b + 1
        ]

    def original(plan):
        return [int(r["scene_or_episode"]) for r in rows if r["plan"] == plan]

    start, fixed, random = map(original, ("before", "fixed", "random"))
    assert len(start) == 8 and len(fixed) == len(random) == 4
    assert fill(pool, start, 4) == original("gap")
    eight = []
    for target in np.linspace(160, 395, 8).round() / 10:
        eight.append(
            min(
                (s for s in pool if s not in start + eight),
                key=lambda s: (abs(pool[s] - target), s),
            )
        )

    @lru_cache(None)
    def image(seed):
        env.reset(seed=seed, options={"target_index": 0})
        renderer.update_scene(env.data, camera=cam)
        renderer.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = False
        return detect(renderer.render())

    def play(model, seed, teaching=False, pixel_bias=0):
        xy = image(seed)
        env.reset(seed=seed, options={"target_index": 0})
        truth = env._get_target_pose()[:3]
        if xy is None and not teaching:
            return 0, None
        position = truth[:2] if teaching else xy
        if pixel_bias:
            position = xy + np.array([pixel_bias * (0.68 / SIZE), 0])
        commands = np.clip(
            bench.predict(model, position), env.action_space.low, env.action_space.high
        )
        assert len(commands) == 226
        longest = run = 0
        for action in commands:
            env.data.ctrl[env._actuator_ids] = action
            env._advance_physics()
            high = env._get_target_pose()[2] - truth[2] > 0.05
            run = run + 1 if high and env._is_grasping() > 0.5 else 0
            longest = max(run, longest)
        if not np.isfinite(env.data.qpos).all() or any(w.number for w in env.data.warning):
            raise RuntimeError(f"Unstable simulation at {seed}")
        return int(longest), commands

    @lru_cache(None)
    def teach(s):
        longest, y = play(teacher, s, True)
        if image(s) is None:
            raise RuntimeError(f"Training image missing at {s}")
        r, angle = polar(image(s))
        y = y[:211].copy()
        y[:, 0] += angle * np.clip(np.arange(211) / 90, 0, 1)
        return r, y, longest

    def train(ids):
        samples = [teach(s) for s in ids]
        return np.array([x[0] for x in samples]), np.stack([x[1] for x in samples]), 0.047

    if stress:
        model = train(start + fixed)
        return [
            [b + 1, s, play(model, s)[0], play(model, s, pixel_bias=2)[0]]
            for s in range(330000 + b * N, 330000 + b * N + 8)
        ]

    base = train(start)
    probes = [(s, play(base, s)[0]) for s in fixed]
    additions = {
        "before": [],
        "random": random,
        "even": fixed,
        "gap": fill(pool, start, 4),
        "failure": failure_first(pool, start, probes),
        "even8": eight,
    }
    models = {name: train(start + ids) for name, ids in additions.items()}
    teaching = {
        s: teach(s)[2] for s in sorted(set(start + list(chain.from_iterable(additions.values()))))
    }
    trials = []
    for seed in range(330000 + b * N, 330000 + (b + 1) * N):
        xy = image(seed)
        env.reset(seed=seed, options={"target_index": 0})
        truth = env._get_target_pose()[:2]
        error = None if xy is None else round(float(np.linalg.norm(xy - truth) * 1000), 3)
        scores = [play(models[m], seed)[0] for m in METHODS]
        trials.append([b + 1, seed, error, *scores])
    out = {
        "starter": b + 1,
        "before": start,
        "probes": probes,
        "additions": additions,
        "teacher": teaching,
    }
    return out, trials


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    fetch()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        results = []
        for setting, rows in pool.map(block, range(24)):
            results.append((setting, rows))
            print("Finished starter", setting["starter"], flush=True)
    Path("collection.json").write_text(
        json.dumps([x for x, _ in results], separators=(",", ":")) + "\n"
    )
    with open("trials.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["starter", "seed", "error_mm", *METHODS])
        for _, rows in results:
            writer.writerows(rows)
    print("Run python stress.py and then python score.py to audit both logs.")
