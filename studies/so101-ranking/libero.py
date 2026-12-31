"""Recount the authors' October LIBERO classifications from the pinned CSV."""
from collections import Counter
import csv
import hashlib
from pathlib import Path
import sys

PIN = "a5ad04ab0f26d46680c4d1c24911c728d37f7d16"
PATH = "statistical_significance/significance_categories/all_comparisons.csv"
URL = f"https://raw.githubusercontent.com/ripl/ManipulationBenchmarkAudit/{PIN}/{PATH}"
SHA = "fc8b3e667a61c882249399e6caace1905a15d269a83e3e8f8f025d50a2f58546"
SUITES = ["spatial", "object", "goal"]
FIELDS = ["no_improvement", "provably_not_significant", "indeterminate", "provably_significant"]


def recount(data):
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Unexpected source file. Check upstream commit and raw line endings.")
    counts = Counter((r["track"], r["category"])
                     for r in csv.DictReader(data.decode().splitlines(keepends=True))
                     if r["benchmark"] == "LIBERO")
    return [[s, *(counts[s, k] for k in FIELDS)] for s in SUITES]


if __name__ == "__main__":
    if len(sys.argv) == 2:
        source = Path(sys.argv[1]).read_bytes()
    elif len(sys.argv) == 1:
        from urllib.request import urlopen
        with urlopen(URL, timeout=30) as resp:
            source = resp.read()
    else:
        raise SystemExit("Usage: python libero.py [all_comparisons.csv]")
    rows = recount(source)
    with Path(__file__).with_name("libero.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["track", *FIELDS])
        writer.writerows(rows)
    print(rows)
