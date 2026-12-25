"""Offline SO-101 study. Inputs from fetch.py, results contain only aggregate counts."""

import json
import os
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from sklearn.ensemble import ExtraTreesClassifier

root = Path(os.getenv("SOTAC_ROOT", "work/data"))
families = ("foam", "rubber", "cup")
methods = ("no_load", "actual", "request", "gap", "motion_tree", "combined_tree")


def read(p):
    return json.loads((root / p).read_bytes())


def reference(force, cut=1.0):
    load = force >= cut
    return load[1:] & load[:-1]


def episodes():
    a = read("annotations/episode_annotations.json")["episodes"]
    assert len(a) == len({r["source_raw_episode"] for r in a.values()}) == 163
    for src, key in read("curation_map.json")["map_source_to_output"].items():
        assert int(src) == a[str(key)]["source_raw_episode"]
    info = read("meta/info.json")
    assert info["fps"] == 30
    assert all(
        info["features"][k]["names"][-1] == "gripper.pos"
        for k in ("action", "observation.state")
    )
    d = pq.read_table(root / "data/chunk-000/file-000.parquet")
    assert len(d) == info["total_frames"]
    ix = d["episode_index"].to_numpy()
    assert set(ix) == set(range(163))
    actual = np.stack(d["observation.state"].to_numpy())[:, -1].astype(float)
    cmd = np.stack(d["action"].to_numpy())[:, -1].astype(float)
    touch = d["observation.sensors.paxini_fingertip"].combine_chunks()
    values = np.asarray(touch.to_pylist(), dtype=np.float32).reshape(len(d), 2, 52, 3)
    # Sum in tenths of a stored unit to avoid binary rounding at the cutoffs.
    assert (
        np.isfinite(values).all()
        and np.isfinite(actual).all()
        and np.isfinite(cmd).all()
    )
    assert np.max(np.abs(values * 10 - np.rint(values * 10))) < 0.001
    normal = np.rint(values[:, :, :, 2] * 10).astype(int).sum(axis=2).min(axis=1) / 10.0
    frame = d["frame_index"].to_numpy()
    times = d["timestamp"].to_numpy()
    for ep in range(163):
        ids = np.flatnonzero(ix == ep)
        assert np.array_equal(frame[ids], np.arange(len(ids)))
        assert np.allclose(times[ids], np.arange(len(ids)) / 30, atol=1e-4)
        meta = a[str(ep)]
        (fam,) = [f for f in families if f in meta["task"]]
        yield ep, fam, meta, actual[ids], cmd[ids], normal[ids], values[ids]


def features(actual, cmd):
    # At row t the action written on the same row may not yet have been sent.
    # Build causal five-reading histories without crossing recording boundaries.
    pos = np.lib.stride_tricks.sliding_window_view(actual, 5)
    req = np.lib.stride_tricks.sliding_window_view(cmd[:-1], 4)
    gaps = pos[:, 1:] - req
    motion = np.column_stack([pos, np.diff(pos, axis=1)])
    allx = np.column_stack([motion, req, np.diff(req, axis=1), gaps])
    return {
        "actual": -np.median(pos[:, -3:], axis=1),
        "request": -np.median(req[:, -3:], axis=1),
        "gap": np.median(gaps[:, -3:], axis=1),
        "motion_tree": motion,
        "combined_tree": allx,
    }


def prepare():
    data = []
    for ep, fam, m, x, c, t, _ in episodes():
        if ep == 0:
            continue
        data.append(
            dict(
                family=fam,
                reviewed=m["reviewed"],
                scores=features(x, c),
                force=t[4:],
                closed=c[3:-1] <= 5,
                targets={k: reference(t, k)[3:] for k in (0.5, 1.0, 2.0)},
            )
        )
    return data


def threshold(x, y):
    # Equal values stay together. Prefer the most conservative split on ties.
    vals, g = np.unique(x, return_inverse=True)
    pos = np.bincount(g[y], minlength=len(vals))[::-1].cumsum()
    neg = np.bincount(g[~y], minlength=len(vals))[::-1].cumsum()
    assert pos[-1] and neg[-1]
    margin = pos * neg[-1] - neg * pos[-1]
    if margin.max() <= 0:
        return float(np.nextafter(vals[-1], np.inf))
    return float(vals[::-1][margin.argmax()])


def tree(x, y):
    assert len(np.unique(y)) == 2
    return ExtraTreesClassifier(
        n_estimators=64,
        min_samples_leaf=25,
        max_features=1.0,
        class_weight="balanced",
        random_state=25,
        n_jobs=1,
    ).fit(x, y)


def events(y, p, sign):
    true = np.where(np.diff(y.astype(int)) == sign)[0] + 1
    pred = np.where(np.diff(p.astype(int)) == sign)[0] + 1
    options = sorted(
        (abs(int(i - j)), int(i), int(j)) for i in true for j in pred if abs(i - j) <= 6
    )
    matched = []
    tt = set()
    pp = set()
    for _, i, j in options:
        if i not in tt and j not in pp:
            matched.append(j - i)
            tt.add(i)
            pp.add(j)
    return len(true), len(pred), matched


def rate(a, b):
    return round(float(a / b), 6) if b else None


def metrics(y, p):
    tp, tn, fp, fn = map(
        int, ((y & p).sum(), (~y & ~p).sum(), (~y & p).sum(), (y & ~p).sum())
    )
    return dict(
        tp=tp,
        tn=tn,
        fp=fp,
        fn=fn,
        ba=round((tp / (tp + fn) + tn / (tn + fp)) / 2, 6)
        if (tp + fn) * (tn + fp)
        else None,
        fpr=rate(fp, fp + tn),
        miss=rate(fn, tp + fn),
    )


def score(rows, key, cut=1.0, timing=False):
    y = np.concatenate([r["targets"][cut] for r in rows])
    p = np.concatenate([r["pred"][key] for r in rows])
    closed = np.concatenate([r["closed"] for r in rows]) & ~y
    out = metrics(y, p)
    out.update(closed_unloaded=int(closed.sum()), closed_fp=int(p[closed].sum()))
    if timing:
        for event, s in (("on", 1), ("off", -1)):
            values = [events(r["targets"][cut], r["pred"][key], s) for r in rows]
            delta = [z for _, _, v in values for z in v]
            n = len(delta)
            out[event] = dict(
                matched=n,
                missed=sum(v[0] for v in values) - n,
                extra=sum(v[1] for v in values) - n,
                median_frames=float(np.median(delta)) if n else None,
                median_abs_frames=float(np.median(np.abs(delta))) if n else None,
            )
    return out


def run():
    data = prepare()
    study = {}
    for f in families:
        train = [r for r in data if r["family"] != f]
        test = [r for r in data if r["family"] == f]
        assert len(train) + len(test) == 162
        y = np.concatenate([r["targets"][1.0] for r in train])
        load = np.concatenate([r["force"] for r in train])

        def concat(key):
            return np.concatenate([r["scores"][key] for r in train])

        cuts = {k: threshold(concat(k), y) for k in ("actual", "request", "gap")}
        models = {k: tree(concat(k), y) for k in ("motion_tree", "combined_tree")}
        upper = float(np.quantile(load[y], 0.75))
        high = tree(concat("combined_tree")[y], load[y] >= upper)
        for r in test:
            r["pred"] = {"no_load": np.zeros(len(r["force"]), dtype=bool)}
            for k, v in cuts.items():
                r["pred"][k] = r["scores"][k] >= v
            for k, v in models.items():
                r["pred"][k] = v.predict(r["scores"][k])
        ytest = np.concatenate([r["targets"][1.0] for r in test])
        testx = np.concatenate([r["scores"]["combined_tree"] for r in test])
        high_y = np.concatenate([r["force"] for r in test])[ytest] >= upper
        study[f] = dict(
            episodes=len(test),
            frames=len(ytest),
            reviewed=sum(r["reviewed"] for r in test),
            thresholds=cuts,
            results={m: score(test, m) for m in methods},
            high_cut=upper,
            high=metrics(high_y, high.predict(testx[ytest])),
        )
    groups = {"all": data, "reviewed": [r for r in data if r["reviewed"]]}
    pooled = {
        g: {k: score(rows, k, timing=True) for k in methods}
        for g, rows in groups.items()
    }
    mean = {
        k: round(float(np.mean([v["results"][k]["ba"] for v in study.values()])), 6)
        for k in methods
    }
    sensitivity = {str(x): {k: score(data, k, x) for k in methods} for x in (0.5, 2.0)}
    out = dict(folds=study, macro_ba=mean, pooled=pooled, sensitivity=sensitivity)
    Path("results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print("Equal family means", mean)
    for f, v in study.items():
        print(f, v["episodes"], v["frames"], "high", v["high"])
        print({k: (m["ba"], m["fpr"]) for k, m in v["results"].items()})


if __name__ == "__main__":
    run()
