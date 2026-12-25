"""Retrieve two public MIT checkpoints. Verify each file before reading it."""

import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def get(item):
    k, (name, rev, digest) = item
    assert name == f"kuds/fetch-{k}-dense-tqc"
    p = Path("work") / (k + ".zip")
    if not p.exists():
        url = f"https://huggingface.co/{name}/resolve/{rev}/best_model.zip"
        with urllib.request.urlopen(url, timeout=120) as r:
            b = r.read(26_000_000)
        assert hashlib.sha256(b).hexdigest() == digest
        p.write_bytes(b)
    assert hashlib.sha256(p.read_bytes()).hexdigest() == digest
    print(k, p.stat().st_size, "bytes verified", flush=True)


if __name__ == "__main__":
    Path("work").mkdir(exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(get, json.loads(Path("models.json").read_text()).items()))
