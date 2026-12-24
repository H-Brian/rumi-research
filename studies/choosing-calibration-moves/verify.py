"""Independent recount from result rows, including the locked decision rule."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

BASE = Path(__file__).resolve().parent
COLUMNS = ["10+15", "10+30", "10+45", "15+30", "15+45", "30+45"]
CASES = {"motors": 2048, "arms": 576, "recordings": 54, "additional": 36}


def near(a, b):
    np.testing.assert_allclose(a, b, atol=1e-6, rtol=1e-8)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(folder):
    for file in ["RUN.sha256", "PLAN.sha256"]:
        for line in (BASE/file).read_text().splitlines():
            expected, path = line.split()
            assert sha(BASE/path) == expected
    lock = json.loads((folder/"locked.json").read_text())
    summary = json.loads((folder/"summary.json").read_text())
    assert sha(folder/"locked.json") == summary["choice_sha256"]
    assert sha(BASE/"PLAN.md") == summary["plan_sha256"] == lock["plan"]
    assert COLUMNS == lock["pairs"]
    assert np.argmin(lock["development_adaptive_mrad"]) == lock["learned_opening"]
    assert np.argmax(lock["mean_first_logdet"]) == lock["physics_opening"]
    fixed = int(np.argmin(lock["development_fixed_mrad"]))
    assert fixed == lock["fixed_index"]
    allowed = lambda first: [k for k,label in enumerate(COLUMNS)
                             if ["10","15","30","45"][first] in label.split("+")]
    same = min(allowed(lock["learned_opening"]), key=lock["development_fixed_mrad"].__getitem__)
    assert same == lock["same_opening_index"]
    passed, observed = [], {}
    for name, n in CASES.items():
        record = summary["results"][name]
        with (folder/(name+".csv")).open() as f:
            data = list(csv.DictReader(f))
        assert len({r["case"] for r in data}) == len(data) == n == record["n"]
        assert sum(int(r["target_steps"]) for r in data) == record["targets"]
        assert sum(int(r["fast"]) for r in data) == dict(
            motors=1024, arms=288, recordings=15, additional=0)[name]
        if name == "arms":
            assert [r["case"] for r in data] == [f"{i}-{j}" for i in range(1,97) for j in range(1,7)]
        for r in data:
            if name == "recordings":
                observed[r["case"]] = r
            if name == "additional":
                # Same decisions and fits, different targets.
                assert all(observed[r["case"]][k] == v for k, v in r.items()
                           if k != "target_steps" and not k.startswith("mrad_"))
        loss = np.array([[float(r["mrad_"+p]) for p in COLUMNS] for r in data])
        idx = np.array([[int(r["fit_"+p]) for p in COLUMNS] for r in data])
        assert (loss >= 0).all() and ((idx >= 0) & (idx < 7056)).all()
        good = (idx >= 3528) == np.array([int(r["fast"]) for r in data])[:, None]
        near(loss.mean(0), record["fixed_mrad"])
        by_policy = dict(fixed=fixed, same_opening=same, largest=5, widest=2, hindsight=loss.argmin(1))
        for method, opening in [("learned","learned_opening"), ("information","physics_opening")]:
            a = np.array([int(r[method]) for r in data])
            assert set(a) <= set(allowed(lock[opening]))
            assert np.bincount(a, minlength=6).tolist() == record["pair_counts"][method]
            by_policy[method] = a
        errors = {m: loss[np.arange(n), k] for m,k in by_policy.items()}
        rates = {m: good[np.arange(n), k].mean() for m,k in by_policy.items()}
        errors["random"] = loss.mean(1)
        rates["random"] = good.mean()
        for m in errors:
            near(errors[m].mean(), record["methods_mrad"][m])
            near(rates[m], record["correct_rate"][m])
        ref = min(["fixed","information","largest","widest","same_opening","random"],
                  key=lambda m: errors[m].mean())
        assert ref == record["best_control"]
        gain = 100*(1-errors["learned"].mean()/errors[ref].mean())
        near(gain, record["gain_pct"])
        difference = errors["learned"]-errors["fixed"]
        wins = [int(np.sum(c)) for c in (difference<0, difference==0, difference>0)]
        assert wins == record["versus_fixed"]
        if name in ("arms", "motors"):
            groups = 96 if name == "arms" else n
            rng = np.random.default_rng(24122505)
            draws = rng.integers(groups, size=(2000, groups))
            def means(m):
                return errors[m].reshape(groups,-1).mean(1)[draws].mean(1)
            bounds = np.quantile(100*(1-means("learned")/means(ref)), [.025,.975])
            near(bounds, record["interval_pct"])
            result = gain >= 10 and bounds[0] > 0 and rates["learned"] >= rates[ref]-.02
        else:
            result = difference.mean() <= 0
        assert bool(result) == record["passes"]
        passed.append(bool(result))
        print(name, "vs", ref, round(gain, 4), "percent improvement, wins/ties/losses vs fixed", wins)
    assert all(passed) == summary["advance"]
    print("Recount complete. Advance", all(passed))


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, default="results", nargs="?")
    check(parser.parse_args().folder)
