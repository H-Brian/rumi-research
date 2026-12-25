"""Read only the named public source files. Fail closed on a revision or byte change."""

import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

meta = json.loads(Path("sources.json").read_bytes())
root = Path(os.getenv("SOTAC_ROOT", "work/data"))
url = (
    "https://huggingface.co/datasets/"
    + meta["repo"]
    + "/resolve/"
    + meta["revision"]
    + "/"
)


def fetch(pair):
    name, digest = pair
    dest = root / name
    assert dest.resolve().is_relative_to(root.resolve())
    if dest.exists():
        assert hashlib.sha256(dest.read_bytes()).hexdigest() == digest, name
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    for i in range(4):
        try:
            with urlopen(url + name, timeout=90) as r:
                body = r.read()
            assert hashlib.sha256(body).hexdigest() == digest, name
            dest.write_bytes(body)
            return
        except OSError:
            if i == 3:
                raise
            time.sleep(3 * (i + 1))


if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(fetch, meta["sha256"].items()))
    print(len(meta["sha256"]), "source files verified")
