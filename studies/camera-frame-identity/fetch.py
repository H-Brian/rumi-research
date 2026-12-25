"""Fetch pinned Onol NERO references and recordings into the scratch area."""

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

manifest = json.loads(Path("sources.json").read_text())


def get(path):
    p = Path("work") / path
    p.parent.mkdir(exist_ok=True, parents=True)
    for n in range(5):
        try:
            if not p.exists():
                tmp = p.with_suffix(".partial")
                with (
                    urlopen(manifest["base"] + path, timeout=150) as src,
                    tmp.open("wb") as dst,
                ):
                    while chunk := src.read(1048576):
                        dst.write(chunk)
                with tmp.open("rb") as downloaded:
                    if (
                        hashlib.file_digest(downloaded, "sha256").hexdigest()
                        != manifest["files"][path]
                    ):
                        raise ValueError(path)
                tmp.replace(p)
            with p.open("rb") as f:
                if (
                    hashlib.file_digest(f, "sha256").hexdigest()
                    != manifest["files"][path]
                ):
                    raise ValueError(path)
            return
        except Exception:
            if p.exists() or n == 4:
                raise
            time.sleep(2 + n * 2)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(get, manifest["files"]))
    print(len(manifest["files"]), "pinned source hashes verified")
