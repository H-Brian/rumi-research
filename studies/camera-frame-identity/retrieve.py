"""Independent image-only retrieval probe. Whole-recording folds and integer-valued distances."""

import json
from pathlib import Path

import numpy as np

from learn import examples, mae, routes, w


def closest(q, bank):
    # All values and squared distances are exact integers in binary64.
    a = q.astype(float)
    b = bank.astype(float)
    return np.argmin(np.square(b).sum(1)[None, :] - 2 * (a @ b.T), axis=1)


def assess(bgs, cases, mode):
    def image(x):
        return np.rint(x[mode][:, 54:] * 255).astype(float)

    result = {}
    pics = {k: image(v) for k, v in (bgs | cases).items()}
    changes = {
        r: np.where(np.any(pics[r] != pics["scoped"], axis=1))[0]
        for r in ["saved", "stream"]
    }
    for key, rec in bgs.items():
        keys = sorted([k for k in bgs if k != key] + ["episode_007"])
        assert key not in keys

        def route(r):
            return [k if k != "episode_007" else r for k in keys]

        offset = sum(len(pics[k]) for k in keys[: keys.index("episode_007")])
        bank = bgs | cases
        commands = np.vstack(
            [bank[k]["target"] + bank[k]["state"] for k in route("scoped")]
        )
        target = rec["target"] + rec["state"]
        nearest = {
            r: closest(pics[key], np.vstack([pics[k] for k in route(r)]))
            for r in routes
        }
        row = dict(n=len(target))
        for r in routes:
            x = nearest[r]
            row[r + "_error_rad"] = mae(commands[x] - target)
            row[r + "_case_picks"] = int(
                np.sum((x >= offset) & (x < offset + len(pics["scoped"])))
            )
            if r != "scoped":
                y = nearest["scoped"]
                changed = offset + changes[r]
                row[r + "_chosen_either"] = int(
                    (np.isin(x, changed) | np.isin(y, changed)).sum()
                )
                row[r + "_neighbor_changes"] = int(np.sum(x != y))
                row[r + "_command_changes"] = int(
                    np.any(commands[x] != commands[y], axis=1).sum()
                )
        result[key] = row
    sums = {
        k: float(np.mean([v[k] for v in result.values()]))
        if k.endswith("_rad")
        else sum(v[k] for v in result.values())
        for k in row
    }
    return dict(summary=sums, episodes=result)


if __name__ == "__main__":
    accepted = json.loads((w / "training_selection.json").read_text())[
        "accepted_episodes"
    ]
    bgs = {k: examples(w / "background" / k) for k in accepted if k != "episode_007"}
    cases = {k: examples(w / k) for k in routes}
    out = {k: assess(bgs, cases, k) for k in ("video", "raw")}
    for k, r in out.items():
        print(k, r["summary"])
    Path("results/retrieval.json").write_text(json.dumps(out, indent=2) + "\n")
