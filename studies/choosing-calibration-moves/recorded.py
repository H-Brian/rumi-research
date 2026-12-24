"""Replay a restricted menu from pre-existing logs. No robot connections."""
from functools import lru_cache
import numpy as np
from prepare import AID
from responses import extract
from inputs import FILES, JOINTS, CONDITIONS, POSES
from planner import P, FAST, SIZES
from motor import simulate


@lru_cache(maxsize=None)
def read(path):
    with open(path) as f:
        cols = f.readline().strip().split(",")
        keys = ["t"] + [k+n for k in ("command_", "angle_") for n in JOINTS]
        a = np.loadtxt(f, delimiter=",", usecols=[cols.index(k) for k in keys])
    assert np.isfinite(a).all() and np.all(np.diff(a[:, 0]) > 0)
    return a


def windows(path, j):
    a = read(path)
    return extract(a[:, 0], a[:, 1+j], a[:, 7+j])


def calibration():
    paths = {(f["setting"], f["pose"], f["task"]): AID/f["path"] for f in FILES}
    ids, samples, flags, random_targets, additional = [], [], [], [], []
    worst = 0.
    for condition in CONDITIONS:
        for pose in POSES:
            for j, name in enumerate(JOINTS):
                selected = []
                for action, size in enumerate(SIZES):
                    task = "small" if action < 2 else "steps"
                    sizes, responses = windows(paths[condition, pose, task], j)
                    idx = np.flatnonzero(np.abs(sizes-size) <= .002)
                    assert len(idx), (condition, pose, name, size)
                    # First qualifying change, chosen only by the command stream.
                    selected.append(responses[idx[0]])
                    worst = max(worst, abs(sizes[idx[0]]-size))
                samples.append(selected)
                ids.append(f"{condition}-{pose}-{name}")
                flags.append(condition == "leader0" and name != "shoulder_lift")
                random_targets.append(windows(paths[condition, pose, "random1"], j))
                if condition != "leader0":
                    role = condition[:-3]
                    base = AID / "hardware/logs_2026_12_15/more" / (role+"_heldout_a")
                    # Restrict the list to the two pinned seeds for this pose.
                    number = 20 + POSES.index(pose)
                    parts = [windows(base/f"{pose}_random{i}.csv", j) for i in (number, number+3)]
                    additional.append(tuple(np.concatenate([p[k] for p in parts]) for k in (0, 1)))
    print("Maximum menu rounding error in radians", worst)
    assert len(ids) == 54 and len(additional) == 36 and sum(flags) == 15
    return ids, np.array(samples), np.array(flags), random_targets, additional


def score(fits, targets):
    # Vectorize event scoring. Equal weight per joint and pose after pooling its ticks.
    assert len(targets) == len(fits)
    counts = np.array([len(x[0]) for x in targets])
    sizes = np.concatenate([t[0] for t in targets])
    expected = np.concatenate([t[1] for t in targets])
    models = np.repeat(fits, counts, axis=0).ravel()
    pred = simulate(np.repeat(sizes, 6), FAST[models], P[models])
    squared = (pred.reshape(-1, 6, 25) - expected[:, None])**2
    start = np.cumsum(counts) - counts
    mse = np.add.reduceat(squared.mean(2), start, axis=0) / counts[:, None]
    return 1000*np.sqrt(mse), counts
