"""Reconstruct one complete fold with a direct augmented least-squares solve."""

import json
from pathlib import Path

import numpy as np

from learn import examples, routes, w

targets = json.loads(Path("results/learning.json").read_text())["measurements"][
    "video_pooled"
]["folds"]
test = "episode_001"
train = [examples(w / "background" / other) for other in targets if other != test]
holdout = examples(w / "background" / test)
out = {}
for name in routes:
    full = train + [examples(w / name)]
    x = np.concatenate([v["video"] for v in full])
    y = np.concatenate([v["target"] for v in full])
    count = x.shape[1]
    design = np.column_stack([x, np.ones(len(x))])
    regularizer = np.column_stack([np.eye(count), np.zeros(count)])
    wts = np.linalg.lstsq(
        np.vstack([design, regularizer]),
        np.vstack([y, np.zeros((count, 54))]),
        rcond=None,
    )[0]
    pred = np.column_stack([holdout["video"], np.ones(len(holdout["video"]))]) @ wts
    actual = float(np.abs(holdout["target"] - pred).mean())
    discrepancy = abs(targets[test][name] - actual)
    assert discrepancy < 1e-10
    out[name] = discrepancy
print("Direct solve agrees", out)
