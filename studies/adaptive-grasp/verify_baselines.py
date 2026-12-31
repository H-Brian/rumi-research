"""Compare the five public policies on freshly generated physics tables with both CSVs."""
import sys
from pathlib import Path

from baselines import Controls, Trials
from score import BASELINES, ENGINES, read_trials


def check(root):
    training = [Trials(root, "jolt", name) for name in ("train", "vartrain")]
    controls = Controls().fit(training, Trials(root, "jolt", "dev"))
    print("Development choices", controls.pair, controls.rule)
    for split, name in (("test", "outcomes.csv"), ("stress", "stress.csv")):
        with Path(__file__).with_name(name).open(encoding="utf-8", newline="") as f:
            expected = read_trials(f)
        for engine in ENGINES:
            t = Trials(root, engine, split)
            predicted = controls.predict(t)
            if set(predicted) != set(BASELINES):
                raise ValueError("Unexpected baseline list")
            checked = 0
            for method, pair in predicted.items():
                for e, i, group, m, first, recovered, seconds in t.rows(method, pair):
                    if (first, recovered, seconds) != expected[e, i, m]:
                        raise ValueError(f"Mismatch on {split} {e} {i} {m}")
                    checked += 1
            print(split, engine, checked, "baseline rows matched")


if __name__ == "__main__":
    check(sys.argv[1])
