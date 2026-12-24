"""Prepare the simulator's restricted inputs and check the public full-log table."""
import json
import os
import subprocess
from collections import Counter
import hashlib
import numpy as np

from get_inputs import BASE, CACHE, SOURCE, SPEC, verify

NAMES = "shoulder_pan shoulder_lift elbow_flex wrist_flex wrist_roll gripper".split()
WORK = CACHE / "work"
OUT = BASE / "out"
H = 192
T = np.arange(1, 257) / 64
ARMS = ("follower", "leader")
# hardware/results/so101_session_2026-12-15.md, locked held-out table.
PUBLISHED = {
    "follower_command": [79.5, 83.6, 71.5, 80.7, 84.5, 83.1, 69.6],
    "follower_physics": [4.6, 3.4, 7.0, 6.6, 3.8, 2.0, 2.1],
    "leader_command": [81.0, 85.7, 72.2, 96.2, 83.8, 77.9, 64.0],
    "leader_physics": [20.0, 6.3, 9.4, 46.4, 10.1, 3.2, 1.9],
}


def recordings():
    for s in SPEC["files"]:
        if not s["path"].endswith(".csv"):
            continue
        path = SOURCE / s["path"]
        arm, _, group = path.parent.name.split("_")
        yield arm, group, path


def read(path):
    expected = ["t"] + [k + n for k in ["command_", "angle_"] for n in NAMES] + ["t_read"]
    with path.open() as f:
        assert f.readline().strip().split(",") == expected
        a = np.loadtxt(f, delimiter=",")
    assert a.shape[1] == 14 and np.isfinite(a).all()
    assert np.all(np.diff(a[:, [0, 13]], axis=0) > 0)
    assert np.all(a[:, 0] <= a[:, 13]) and a[0, 13] <= T[0] and a[-1, 0] >= T[-1]
    return a


def latest(ts):
    idx = np.searchsorted(ts, T, side="right") - 1
    assert (idx >= 0).all() and (ts[idx] <= T).all() and (ts[idx + 1] > T).all()
    return idx


def features(a):
    """No future positions returned. Native inputs end on the last command by 4 s."""
    cmd = a[latest(a[:, 0]), 1:7]
    hist = a[latest(a[:, 13])[:H], 7:13]
    native = a[a[:, 0] <= T[-1], :7]
    return cmd, hist, native, a[0, 7:13]


def jobs():
    WORK.mkdir(parents=True, exist_ok=True)
    todo, seen, counts = [], set(), Counter()
    for arm, group, path in recordings():
        a = read(path)
        key = hashlib.sha256(a.tobytes()).digest()
        assert key not in seen
        seen.add(key)
        counts[arm, group] += 1
        cmd, hist, native, start = features(a)
        muted = a.copy()
        muted[muted[:, 13] > 3, 7:13] = np.nan
        for lhs, rhs in zip(features(a), features(muted), strict=True):
            np.testing.assert_array_equal(lhs, rhs)
        variants = {"grid": (hist[0], np.column_stack((T, cmd))),
                    "prefix": (start, native)}
        if group == "b":
            variants["full"] = start, a[:, :7]
        for variant, (q0, series) in variants.items():
            filename = f"{arm}_{path.stem}_{variant}"
            with (WORK / filename).open("w") as f:
                np.savetxt(f, q0[None, :], delimiter=",", fmt="%.17g")
                np.savetxt(f, series, delimiter=",", fmt="%.17g")
            todo.append(filename)
    assert len(set(todo)) == len(todo) == 60
    assert counts == {(a, g): 6 for a in ARMS for g in "bc"}
    (WORK / "jobs.txt").write_text("\n".join(todo) + "\n")


def simulated(arm, path, variant):
    with (WORK / f"{arm}_{path.stem}_{variant}.out").open() as f:
        ms = float(f.readline())
        angles = np.loadtxt(f, delimiter=",")
    assert ms > 0 and np.isfinite(angles).all()
    return ms, angles


def rms(d, axis=None):
    return np.sqrt(np.mean(d**2, axis=axis))


def replicate():
    scores = {k: [] for k in PUBLISHED}
    for arm, group, path in recordings():
        if group != "b":
            continue
        a = read(path)
        _, full = simulated(arm, path, "full")
        _, short = simulated(arm, path, "prefix")
        np.testing.assert_allclose(full[:len(short)], short, rtol=0, atol=1e-12)
        for name, pred in [("command", a[:, 1:7]), ("physics", full)]:
            err = (pred - a[:, 7:13]) * 1000
            scores[arm + "_" + name].append([rms(err), *rms(err, 0)])
    result = {}
    for key, values in scores.items():
        assert len(values) == 6
        result[key] = np.mean(values, axis=0).tolist()
        rounded = [round(x, 1) for x in result[key]]
        print(key, rounded, flush=True)
        assert rounded == PUBLISHED[key], (key, PUBLISHED[key])
    return result


def main():
    assert __debug__, "Run Python without -O"
    plan = verify()
    OUT.mkdir(exist_ok=True)
    jobs()
    run = subprocess.run([os.getenv("JULIA", "julia"), "--startup-file=no", "--threads=1",
                          f"--project={SOURCE}", str(BASE / "physics.jl")],
                         check=True, text=True, stdout=subprocess.PIPE)
    print(run.stdout, flush=True)
    data = dict(plan_sha256=plan, julia=run.stdout.strip(), columns=["all", *NAMES],
                native_mrad=replicate(), expected_rounded_mrad=PUBLISHED)
    (OUT / "replication.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
