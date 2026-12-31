"""Rebuild the optional +2 pixel bias experiment."""

import csv
from concurrent.futures import ProcessPoolExecutor
from functools import partial

from run import block, fetch

if __name__ == "__main__":
    fetch()
    with ProcessPoolExecutor(max_workers=2) as pool, open("stress.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["starter", "seed", "normal", "shifted"])
        for results in pool.map(partial(block, stress=True), range(24)):
            writer.writerows(results)
            print("Finished stress block", results[0][0], flush=True)
