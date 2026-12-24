"""Prepare the exact public inputs under cache/. No git checkout or hardware needed."""
import hashlib
import json
import shutil
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
CACHE = BASE / "cache"
SOURCE = CACHE / "actuatorid"
SPEC = json.loads((BASE / "inputs.json").read_text())
MODEL = CACHE / SPEC["model"]["path"]


def matches(path, spec):
    if not path.is_file() or path.stat().st_size != spec["bytes"]:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == spec["sha256"]


def save(src, path, spec):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + ".part")
    with part.open("wb") as f:
        shutil.copyfileobj(src, f)
    if not matches(part, spec):
        raise ValueError(f"Digest mismatch for {path.name}")
    part.replace(path)


def verify():
    for item in SPEC["files"]:
        if not matches(SOURCE / item["path"], item):
            raise ValueError(item["path"])
    if not matches(MODEL, SPEC["model"]):
        raise ValueError(MODEL.name)
    if (BASE / "Manifest.toml").read_bytes() != (SOURCE / "Manifest.toml").read_bytes():
        raise ValueError("Julia manifest has changed")
    plan = hashlib.sha256((BASE / "PLAN.md").read_bytes()).hexdigest()
    if plan != (BASE / "PLAN.sha256").read_text().split()[0]:
        raise ValueError("Plan digest mismatch")
    return plan


def main():
    todo = {s["path"]: s for s in SPEC["files"] if not matches(SOURCE / s["path"], s)}
    if todo:
        url = f"https://codeload.github.com/{SPEC['source']}/tar.gz/{SPEC['revision']}"
        with tempfile.TemporaryFile() as tmp:
            with urlopen(url, timeout=300) as remote:
                shutil.copyfileobj(remote, tmp)
            tmp.seek(0)
            with tarfile.open(fileobj=tmp, mode="r:gz") as archive:
                for member in archive:
                    name = member.name.partition("/")[2]
                    if member.isfile() and name in todo:
                        with archive.extractfile(member) as src:
                            save(src, SOURCE / name, todo.pop(name))
        if todo:
            raise ValueError(f"Missing source files {sorted(todo)}")
    shutil.copyfile(BASE / "Manifest.toml", SOURCE / "Manifest.toml")
    m = SPEC["model"]
    if not matches(MODEL, m):
        url = f"https://huggingface.co/{m['source']}/resolve/{m['revision']}/{m['path']}"
        with urlopen(url, timeout=400) as src:
            save(src, MODEL, m)
    print("Verified source, recordings, model and plan", verify())


if __name__ == "__main__":
    main()
