"""Independent schedule replay. Refit once per seed and bypass LeRobot entirely."""

import json
import math
import sys
from pathlib import Path

import arm
import numpy as np
import torch

from engines import GRID, Engine


@torch.inference_mode()
def trace(net, physics, q, goals, color, switch):
    d = physics.pose(q, [0, 0])
    aim = color if switch == 99 else 1 - color
    target = goals[aim]
    streak = 0
    reached = 99
    first = None
    for t in range(56):
        if t % 8 == 0:
            state = np.concatenate((d.qpos[:2], d.qvel[:2], goals.ravel()))
            selected = color if t < switch else aim
            block = net(
                torch.tensor(state, dtype=torch.float32)[None, :],
                torch.eye(2)[[selected]],
            )[0].numpy()
            if t == switch:
                start = math.dist(physics.tip(d), target)
                alt = physics.pose(d.qpos[:2], d.qvel[:2])
                alt_controls = net(
                    torch.tensor(state, dtype=torch.float32)[None, :],
                    torch.eye(2)[[color]],
                )[0].numpy()
                for cmd in alt_controls[:8]:
                    alt_pt = physics.step(alt, cmd)
                still = physics.pose(d.qpos[:2], [0, 0])
                rest = math.dist(physics.step(still, block[0]), target)
        pos = physics.step(d, block[t % 8])
        separation = math.dist(pos, target)
        if t == switch:
            first = separation
        if t == switch + 7:
            gain = min(start, math.dist(alt_pt, target)) - separation
        if t >= 8:
            streak = streak + 1 if separation <= 0.015 else 0
            if streak == 3:
                reached = min(reached, t - 7)
    return (
        [reached]
        if first is None
        else [reached, 1000 * (first - start), 1000 * (rest - start), 1000 * gain]
    )


def main(seed):
    n = 0
    for kind in arm.KINDS:
        net = arm.fit(kind, seed)
        for name in GRID:
            e = Engine(name)
            vals = []
            for i, (q, g) in enumerate(arm.scenes()):
                for color in [0, 1]:
                    vals.append([trace(net, e, q, g, color, t) for t in (8, 16, 99)])
                    n += 3
            Path(f"work/audit-{kind}-{seed}-{name}.json").write_text(json.dumps(vals))
            print(kind, seed, name, "checked", flush=True)
    print(n, "traces", flush=True)


def audit():
    count = 0
    for seed in arm.SEEDS:
        for kind in arm.KINDS:
            for name in GRID:
                tag = f"{kind}-{seed}-{name}.json"
                vals = json.loads(Path("work/audit-" + tag).read_text())
                obs = json.loads(Path("work/" + tag).read_text())["rows"]
                for row, t in zip(obs, vals, strict=True):
                    for key, actual in zip(["before", "after", "same"], t, strict=True):
                        x = row[key]
                        assert (x["reach_tick"] or 99) == actual[0]
                        if key != "same":
                            want = [
                                x["first"] - x["start"],
                                x["rest"] - x["start"],
                                min(x["start"], x["old8"]) - x["new8"],
                            ]
                            np.testing.assert_allclose(
                                want, actual[1:], rtol=0, atol=0.000011
                            )
                        count += 1
    assert count == 6912
    print(count, "independent schedule replays matched")


if __name__ == "__main__":
    if sys.argv[1] == "score":
        audit()
    else:
        main(int(sys.argv[1]))
