"""Download only the pinned public inputs and verify every file before use."""

import hashlib
import urllib.request
from pathlib import Path

REV = "78653514212b7d66b42ad4a8415e18068451cf63"
SOURCE = f"https://raw.githubusercontent.com/H-Brian/nightbench/{REV}/experiments/so101-next/"
PARQUET = "https://huggingface.co/datasets/johnsutor/MuJoCoPickLift-Black-Arm/resolve/cec436ea9b8d585769331aeb5d25ff062767164b/data/chunk-000/file-000.parquet"
FILES = {
    "bench.py": "ea7b676b55a2c6a487fa6c57b3778f56c5a54b2b0ff11f3de6269c952e90cd4c",
    "learn.py": "b3081a5aeca14f967bddf057cac3e5e51522bd82616fbb41a4970e4e75effa6b",
    "bank.npy": "e809886f00f97d990b80163ec04cebff15bca6384d91bf249adfd09fe8c559fd",
    "original.parquet": "993ef6690d1bbc55a13281cd2b52cf1eaaf1960e243421d3341a87503596c6b6",
    "collection.csv": "9c95b27ac4ee84804ab6ac6b8c68b518d39f10e4921280bcdb52f576d6abffa4",
}


def fetch():
    for name, digest in FILES.items():
        path = Path("inputs") / name
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            data = path.read_bytes()
        else:
            url = PARQUET if name == "original.parquet" else SOURCE + name
            with urllib.request.urlopen(url, timeout=90) as stream:
                data = stream.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(name + " failed verification")
        if not path.exists():
            path.write_bytes(data)


if __name__ == "__main__":
    fetch()
