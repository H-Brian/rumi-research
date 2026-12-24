"""Download only pinned public files to a local cache and check each SHA-256."""
import hashlib
import json
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
SOURCE = json.loads((ROOT / "inputs.json").read_text())
FILES = SOURCE["files"]
JOINTS = "shoulder_pan shoulder_lift elbow_flex wrist_flex wrist_roll gripper".split()
CONDITIONS = ("leader0", "leader254", "follower254")
POSES = ("mid", "high", "side")


def valid(data, item):
    return len(data) == item["bytes"] and hashlib.sha256(data).hexdigest() == item["sha256"]


def prepare():
    plan = hashlib.sha256((ROOT / "PLAN.md").read_bytes()).hexdigest()
    if plan != (ROOT / "PLAN.sha256").read_text().split()[0]:
        raise ValueError("Plan mismatch")
    expected = {(s, p, t) for s in CONDITIONS for p in POSES for t in ("steps", "small", "random1")}
    assert {(e["setting"], e["pose"], e["task"]) for e in FILES} == expected
    assert len(FILES) == len(set(e["sha256"] for e in FILES)) == 27
    missing = {f["path"]: f for f in FILES if not (CACHE / f["path"]).is_file()}
    if missing:
        url = f"https://codeload.github.com/{SOURCE['repo']}/tar.gz/{SOURCE['revision']}"
        with tempfile.TemporaryFile() as temp:
            with urlopen(url, timeout=300) as remote:
                while block := remote.read(1 << 20):
                    temp.write(block)
            temp.seek(0)
            with tarfile.open(fileobj=temp, mode="r:gz") as archive:
                for member in archive:
                    name = member.name.partition("/")[2]
                    if member.isfile() and name in missing:
                        with archive.extractfile(member) as stream:
                            data = stream.read()
                        if not valid(data, missing.pop(name)):
                            raise ValueError(name)
                        path = CACHE / name
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(data)
    for item in FILES:
        if not valid((CACHE / item["path"]).read_bytes(), item):
            raise ValueError(item["path"])
    return plan


if __name__ == "__main__":
    print("Verified 27 recordings and plan", prepare())
