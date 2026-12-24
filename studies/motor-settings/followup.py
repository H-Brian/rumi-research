"""Exploratory check on secondary recordings. Use only the primary run's frozen fits."""
import csv
import hashlib
import json
import tarfile
from urllib.request import urlopen

import numpy as np

from inputs import FILES, SOURCE, ROOT, CACHE, JOINTS, valid
from motor import simulate, GRID
from responses import extract

EXTRA = json.loads((ROOT / "extra_inputs.json").read_text())


def prepare_extra():
    assert hashlib.sha256((ROOT / "FOLLOWUP.md").read_bytes()).hexdigest() == (
        ROOT / "FOLLOWUP.sha256").read_text().split()[0]
    assert len({f["sha256"] for f in FILES+EXTRA}) == 36 and len(EXTRA) == 9
    missing = {f["path"]: f for f in EXTRA if not (CACHE / f["path"]).exists()}
    if missing:
        url = f"https://codeload.github.com/{SOURCE['repo']}/tar.gz/{SOURCE['revision']}"
        with urlopen(url, timeout=300) as remote, tarfile.open(fileobj=remote, mode="r|gz") as archive:
            for member in archive:
                name = member.name.partition("/")[2]
                if member.isfile() and name in missing:
                    with archive.extractfile(member) as src:
                        data = src.read()
                    if not valid(data, missing.pop(name)):
                        raise ValueError(name)
                    path = CACHE / name
                    path.parent.mkdir(exist_ok=True, parents=True)
                    path.write_bytes(data)
    for item in EXTRA:
        if not valid((CACHE / item["path"]).read_bytes(), item):
            raise ValueError(item["path"])


def evaluate(item, rows):
    setting, pose = item["setting"], item["pose"]
    raw = np.genfromtxt(CACHE / item["path"], delimiter=",", names=True)
    t = raw["t"]
    assert np.all(np.diff(t) > 0)
    for j in JOINTS:
        row = rows[setting, pose, j]
        size, truth = extract(t, raw["command_"+j], raw["angle_"+j])
        result = dict(condition=setting, pose=pose, group=item["group"], joint=j,
                      test_steps=len(size), fast_trees=row["fast_trees"],
                      fast_expected=row["fast_expected"])
        for m, key in (("trees", "fast_trees"), ("register", "fast_expected")):
            fast = int(row[key])
            index = int(row["grid_fast" if fast else "grid_standard"])
            pred = simulate(size, bool(fast), np.repeat(GRID[[index]], len(size), axis=0))
            result[m+"_mrad"] = float(np.sqrt(np.mean((pred-truth)**2))*1000)
            assert np.isfinite(result[m+"_mrad"])
        yield result


def main():
    assert __debug__
    prepare_extra()
    with (ROOT / "out/scores.csv").open() as f:
        rows = {(r["condition"], r["pose"], r["joint"]): r for r in csv.DictReader(f)
                if r["calibration"] == "steps"}
    assert len(rows) == 54
    results = [r for item in EXTRA for r in evaluate(item, rows)]
    assert len(results) == 54
    with (ROOT / "out/extra.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    for r in results:
        if r["fast_trees"] != r["fast_expected"]:
            print(r["group"], r["pose"], r["joint"], round(r["trees_mrad"], 2),
                  round(r["register_mrad"], 2))


if __name__ == "__main__":
    main()
