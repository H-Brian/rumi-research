"""Pinned public recordings. Write atomically and keep raw inputs local."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request as u, time, hashlib, json, sys, shutil, random

ROOT = Path("cache")
ROOT.mkdir(exist_ok=True)
REV = "37d242d3532fb17b6f749a26dad6d7aaacf810cd"
HF = f"https://huggingface.co/datasets/robot-lev/reassemble/resolve/{REV}/"


def fetch(url, name, span=None):
    out = ROOT / name
    if out.exists():
        return out
    tmp = out.with_suffix(out.suffix + ".resume-part")
    lo, hi = span if span else (0, None)
    for attempt in range(8):
        if out.exists():
            return out
        try:
            done = tmp.stat().st_size if tmp.exists() else 0
            start = lo + done
            if hi is not None and start == hi + 1:
                break
            sending_range = bool(done or span)
            req = u.Request(
                url,
                headers={"Range": "bytes=%d-%s" % (start, hi if hi is not None else "")}
                if sending_range
                else {},
            )
            with u.urlopen(req, timeout=90) as r:
                if sending_range:
                    assert r.status == 206 and r.headers.get(
                        "Content-Range", ""
                    ).startswith("bytes %d-" % start)
                if hi is None:
                    hi = start + int(r.headers["Content-Length"]) - 1
                with tmp.open("ab") as w:
                    shutil.copyfileobj(r, w, 1024 * 128)
                    assert w.tell() == hi - lo + 1
            break
        except Exception as e:
            print("retry", name, type(e).__name__, str(e)[:60], flush=True)
            if attempt == 7:
                raise
            time.sleep(35 if getattr(e, "code", None) == 429 else min(2**attempt, 8))
    assert tmp.stat().st_size == hi - lo + 1
    tmp.replace(out)
    print(name, out.stat().st_size, flush=True)
    return out


def meta(p):
    return fetch(HF + "meta/" + p, p.split("/")[-1])
