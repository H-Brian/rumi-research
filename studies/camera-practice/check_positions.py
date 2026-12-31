"""Reconstruct the study's simulated starts and check for exact overlap."""

import json
from pathlib import Path

import numpy as np

from run import fetch


def verify():
    fetch()
    import bench

    env = bench.make()

    def initial(seed):
        env.reset(seed=int(seed), options={"target_index": 0})
        return env._get_target_pose()[:2]

    try:
        starts = np.array([initial(s) for s in range(330000, 330960)])
        assert len(np.unique(starts, axis=0)) == len(starts)
        bank = np.load("inputs/bank.npy")
        assert set(map(tuple, starts)).isdisjoint(map(tuple, bank[:, 1:3]))
        xy = {int(s): [x, y] for s, x, y, _ in bank}
        placed = [
            int(seed)
            for b in json.loads(Path("collection.json").read_text())
            for seed in b["teacher"]
        ]
        error = max(np.linalg.norm(initial(s) - xy[s]) for s in placed)
        assert error < 1e-8
        print(
            f"All {len(starts)} test positions are distinct and outside the exact training bank."
        )
        print(f"All {len(placed)} teaching positions match the source within 1e-8 m.")
    finally:
        env.close()


if __name__ == "__main__":
    verify()
