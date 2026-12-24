"""Read only pinned public data. Store sources in a disposable cache."""

import json, os, hashlib, shutil, sys, time, urllib.request as url
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from fetch import fetch, ROOT, HF, REV, meta
from raw import index, TU, SIZE

N = 65536
CAMS = ("hand", "hama1", "hama2")
SAMPLE = (21, 119, 77, 12, 93)


def side(ep, cam):
    return f"audio/episode_{ep:06d}/{cam}.wav"


def old(ep, cam):
    if "WRIST_CACHE" in os.environ and cam == "hand":
        p = Path(os.environ["WRIST_CACHE"]) / f"a{ep}.wav"
        if p.is_file():
            return p


def full(ep, cam):
    return old(ep, cam) or fetch(HF + side(ep, cam), f"{ep}-{cam}.wav")


def prefix(ep, cam):
    p = old(ep, cam) or ROOT / f"{ep}-{cam}.wav"
    if p.exists():
        with p.open("rb") as f:
            return f.read(N)
    return fetch(HF + side(ep, cam), f"{ep}-{cam}.prefix", (0, N - 1)).read_bytes()


def source(ep):
    member = index()[ep]
    pos = member.header_offset
    return fetch(TU, f"raw{ep}.part", (pos, pos + member.compress_size + 499))


def grab():
    meta("splits.json")
    fetch(TU, "zipfoot", (SIZE - 65536, SIZE - 1))
    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(source, e) for e in SAMPLE] + [
            pool.submit(full, e, c) for e in SAMPLE for c in CAMS
        ]
        for j in as_completed(jobs):
            j.result()


def sweep():
    api = f"https://huggingface.co/api/datasets/robot-lev/reassemble/revision/{REV}"
    v = json.loads(fetch(api, "hf.json").read_bytes())
    slots = [(ep, c) for ep in range(149) for c in CAMS]
    assert v["sha"] == REV
    assert sorted(
        x["rfilename"] for x in v["siblings"] if x["rfilename"].endswith(".wav")
    ) == sorted(side(*x) for x in slots)
    with ThreadPoolExecutor(8) as pool:
        jobs = {pool.submit(prefix, *x): x for x in slots}
        for j in as_completed(jobs):
            try:
                assert len(j.result()) == N
            except Exception as exc:
                print("unread", jobs[j], str(exc)[:110], flush=True)


if __name__ == "__main__":
    if "sample" in sys.argv:
        grab()
    if "prefix" in sys.argv:
        sweep()
