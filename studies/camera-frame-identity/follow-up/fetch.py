"""Read pinned public data, using full-file hashes. Run from this directory."""

import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

root = Path("cache")
refs = json.loads(Path("sources.json").read_text())


def path(item):
    return root / (item["sha256"] + Path(item["path"]).suffix)


def verify(p, item):
    with p.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == item["sha256"]


def fetch(item):
    p = path(item)
    if p.exists() and verify(p, item):
        return p
    url = (
        "https://huggingface.co/datasets/"
        + item["repo"]
        + "/resolve/"
        + item["revision"]
        + "/"
        + quote(item["path"])
    )
    tmp = p.with_suffix(".part")
    for i in range(4):
        try:
            headers = (
                {"Range": "bytes=0-" + str(item["size"] - 1)} if "size" in item else {}
            )
            with (
                urlopen(Request(url, headers=headers), timeout=120) as res,
                tmp.open("wb") as dest,
            ):
                while buf := res.read(1048576):
                    dest.write(buf)
            if not verify(tmp, item):
                raise ValueError("digest mismatch")
            tmp.replace(p)
            print("verified", item["repo"], item["sha256"][:9], flush=True)
            return p
        except Exception as e:
            if i == 3:
                raise
            print("retry", item["repo"], str(e)[:80], flush=True)
            time.sleep(2 + i * 4)


if __name__ == "__main__":
    root.mkdir(exist_ok=True)
    group = sys.argv[1]
    with ThreadPoolExecutor(3 if group == "files" else 6) as pool:
        list(pool.map(fetch, {x["sha256"]: x for x in refs[group]}.values()))
