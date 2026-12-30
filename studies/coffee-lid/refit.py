"""Recalculate both camera tests from saved filtered points. Needs NumPy only."""
import argparse
import csv
import hashlib
from pathlib import Path
import math
import numpy as np

from lid_angle import estimate, verdict

ROOT = Path(__file__).resolve().parent


def records(directory, name):
    with (directory / (name + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def check(clouds, folder):
    starts = {r["seed"]: r for r in records(folder, "starts")}
    rows = records(folder, "observations") + records(folder, "paired")
    seen = set()
    for r in rows:
        name = "{seed}-{case}-{depth}.npz".format(**r)
        with np.load(clouds / name, allow_pickle=False) as archive:
            p = archive["points"]
        if p.shape != (int(r["points"]), 3) or hashlib.sha256(p.tobytes()).hexdigest() != r["cloud_hash"]:
            raise ValueError(f"Different input for {name}")
        rim = float(starts[r["seed"]]["rim_m"])
        mm = (np.percentile(p[:, 2], 95) - rim) * 1000
        angle, n, rms = estimate(p)
        label = "closed" if mm < 50 else "open"
        if (label, verdict(angle, 0), verdict(angle), n) != (r["height"], r["angle"], r["guarded"], int(r["inliers"])):
            raise ValueError(f"Different decision or support for {name}")
        for key, computed in (("estimate_deg", angle), ("rms_mm", rms), ("height_mm", mm)):
            if computed is None and not r[key]:
                continue
            if computed is None or not r[key] or not math.isclose(computed, float(r[key]), abs_tol=1e-6):
                raise ValueError(f"Different {key} for {name}")
        if name in seen:
            raise ValueError(f"Repeated input {name}")
        seen.add(name)
    print(f"Verified {len(seen)} filtered clouds, heights, fits and calls.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("clouds", type=Path)
    p.add_argument("--tables", type=Path, default=ROOT)
    args = p.parse_args()
    check(args.clouds, args.tables)
