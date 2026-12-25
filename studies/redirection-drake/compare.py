"""Run the published LeRobot test on matched MuJoCo and Drake arms."""

import csv
import hashlib
import json
import sys
from pathlib import Path

import arm
import run

from engines import GRID, Engine


def weights(net):
    digest = hashlib.sha256()
    for name, v in net.state_dict().items():
        digest.update(name.encode())
        digest.update(v.detach().cpu().numpy().tobytes())
    return digest.hexdigest()


def expected(kind, seed):
    with (Path(arm.__file__).parent / "pairs.csv").open() as f:
        return [
            r for r in csv.DictReader(f) if r["kind"] == kind and int(r["seed"]) == seed
        ]


def evaluate(net, kind, seed, name):
    physics = Engine(name)
    # Only replace the three physical callbacks. All networking-free worker and
    # switch logic, probes, feedback representation, and scoring stay unchanged.
    run.pose, run.step, run.tip = physics.pose, physics.step, physics.tip
    rows = []
    ref = expected(kind, seed)
    assert len(ref) == 64
    for idx, (q, goals) in enumerate(arm.scenes()):
        for initial in (0, 1):
            triple = {
                b: run.run(net, q, goals, initial, b)
                for b in ("before", "after", "same")
            }
            a, b, c = [triple[t]["moves"] for t in ("before", "after", "same")]
            assert a[:8] == b[:8] and b[:16] == c[:16]
            assert triple["before"]["requests"][1] == [8, arm.TASKS[initial], False]
            assert all(req[2] for req in triple["after"]["requests"])
            row = {"kind": kind, "seed": seed, "scene": idx, "initial": initial}
            for branch, trial in triple.items():
                row[branch] = run.score(trial, goals, initial, branch)
            if name == "mj_rk4":
                flat = {k: str(v) for k, v in row.items() if k not in triple}
                flat.update(
                    {f"{b}_{k}": str(v) for b in triple for k, v in row[b].items()}
                )
                assert flat == ref[len(rows)], (idx, initial, flat, ref[len(rows)])
            rows.append(row)
    return {
        "network": weights(net),
        "max_abs_elbow": physics.max_abs_elbow,
        "rows": rows,
    }


def main(kind, seed):
    assert kind in arm.KINDS and seed in arm.SEEDS
    # Fit exactly once per condition and seed. Reuse that object across all settings.
    net = arm.fit(kind, seed).requires_grad_(False)
    frozen = weights(net)
    for name in GRID:
        record = evaluate(net, kind, seed, name)
        assert record["network"] == frozen
        (arm.ROOT / f"{kind}-{seed}-{name}.json").write_text(json.dumps(record) + "\n")
        print(kind, seed, name, len(record["rows"]), "complete", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
