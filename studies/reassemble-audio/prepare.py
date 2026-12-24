"""Create separate copies of pinned inputs in base/ and fixed/. Never edit the supplied repo."""

import hashlib, sys, shutil, subprocess, urllib.request
from pathlib import Path

REV = "54aba4d2f688a3ffaf4afab7e2a045f13cab12c7"
PINS = {
    "scripts/port_reassemble.py": "93b690cce0f4298ec3072104f4909ae0e1844db0",
    "README.md": "84626278eaf78db0ffe798ce2112b0b429a763e8",
    "reassemble_card.md": "5c0bf558691022729598ce8fbd6e5b4ad22bb7c5",
    "REASSEMBLE_to_LeRobot.html": "469a43a8ed9c09e68ea77a45612d0c92ca8dbc38",
    "LICENSE": "d645695673349e3947e8e5ae42332d0ac3164cd7",
}


def run():
    base = Path("base")
    patch = Path("reassemble-audio.patch").resolve()
    if Path("fixed").exists():
        raise FileExistsError("Run in a fresh directory with no fixed/ folder.")
    for path, oid in PINS.items():
        target = base / path
        if target.is_file():
            data = target.read_bytes()
        elif len(sys.argv) > 1:
            data = (Path(sys.argv[1]) / path).read_bytes()
        else:
            with urllib.request.urlopen(
                f"https://raw.githubusercontent.com/lvjonok/reassemble-lerobot-port/{REV}/{path}",
                timeout=45,
            ) as response:
                data = response.read()
        if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != oid:
            raise ValueError("Unexpected upstream blob: " + path)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        destination = Path("fixed") / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    for flags in [["--check"], []]:
        subprocess.run(["git", "apply", *flags, str(patch)], cwd="fixed", check=True)
    print("Matched all five pinned Git blobs. Patch applied to fixed/.")


if __name__ == "__main__":
    run()
