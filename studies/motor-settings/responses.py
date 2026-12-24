"""Extract movement windows using only the commands to determine eligibility."""
import numpy as np

from inputs import CACHE, FILES, JOINTS
from motor import TICKS


def read(setting, pose, task):
    item, = [e for e in FILES if (e["setting"], e["pose"], e["task"]) == (setting, pose, task)]
    with (CACHE / item["path"]).open() as f:
        header = f.readline().strip().split(",")
        cols = ["t"] + [k+n for k in ("command_", "angle_") for n in JOINTS]
        data = np.loadtxt(f, delimiter=",", usecols=[header.index(k) for k in cols])
    assert np.isfinite(data).all() and np.all(np.diff(data[:, 0]) > 0)
    return data[:, 0], data[:, 1:7], data[:, 7:13]


def changes(t, u):
    for i in np.flatnonzero(np.abs(np.diff(u)) >= 0.08) + 1:
        time = t[i]
        if time - t[0] < 0.100 or t[-1] - time < 0.260:
            continue
        before = (time - 0.100 <= t) & (t < time)
        after = (time <= t) & (t <= time + 0.260)
        if (np.ptp(u[before]) < 0.002 and np.ptp(u[after]) < 0.002 and
                t[np.searchsorted(t, time + 0.250)] <= time + 0.260):
            yield i


def extract(t, u, q):
    size, movement = [], []
    for i in changes(t, u):
        pre = (t >= t[i] - 0.050) & (t < t[i])
        start = np.median(q[pre])
        change = u[i] - u[i-1]
        size.append(abs(change))
        movement.append(np.sign(change)*(np.interp(t[i]+TICKS, t, q) - start))
    assert len(size) and np.isfinite(movement).all()
    return np.array(size), np.array(movement)


def windows(setting, pose, task):
    t, u, q = read(setting, pose, task)
    return [extract(t, u[:, j], q[:, j]) for j in range(6)]
