"""Verify the two sibling studies and cache a pinned ActuatorID snapshot."""
import hashlib
import json
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
SOURCE = json.loads((HERE / "sources.json").read_text())
CACHE = HERE / "cache"
AID = CACHE / "actuatorid"
RESULT = HERE / "out"
sys.path.insert(0, str(HERE.parent / "motor-settings"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_code():
    assert __debug__, "Run with assertions enabled"
    plan = digest(HERE / "PLAN.md")
    assert plan == (HERE / "PLAN.sha256").read_text().split()[0]
    for entry in SOURCE["local"]:
        assert digest(HERE.parent / entry["path"]) == entry["sha256"], entry["path"]
    return plan


def prepare():
    plan = verify_code()
    files = SOURCE["files"]
    assert len({e["sha256"] for e in files if e["path"].endswith(".csv")}) == 39
    needed = {e["path"]: e for e in files if not (AID / e["path"]).exists()}
    if needed:
        url = f"https://codeload.github.com/{SOURCE['upstream']}/tar.gz/{SOURCE['revision']}"
        with tempfile.TemporaryFile() as f:
            with urlopen(url, timeout=300) as stream:
                shutil.copyfileobj(stream, f)
            f.seek(0)
            with tarfile.open(fileobj=f, mode="r:gz") as archive:
                for member in archive:
                    name = member.name.partition("/")[2]
                    if member.isfile() and name in needed:
                        item = needed.pop(name)
                        with archive.extractfile(member) as stream:
                            data = stream.read()
                        if hashlib.sha256(data).hexdigest() != item["sha256"]:
                            raise ValueError(name)
                        dst = AID / name
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.write_bytes(data)
    for e in files:
        if digest(AID / e["path"]) != e["sha256"]:
            raise ValueError(e["path"])
    shutil.copyfile(HERE.parent / "forecasting-vs-physics/Manifest.toml", AID / "Manifest.toml")
    print("Verified sources and plan", plan)


if __name__ == "__main__":
    prepare()
