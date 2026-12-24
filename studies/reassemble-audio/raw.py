from fetch import *
import zipfile, tempfile, struct, zlib, h5py, numpy as np

TU = "https://researchdata.tuwien.ac.at/api/records/0ewrv-8cb44/files/data.zip/content"
SIZE = 58881334586


def index():
    tail = fetch(TU, "zipfoot", (SIZE - 65536, SIZE - 1))
    split = json.loads(meta("splits.json").read_text())
    with tempfile.TemporaryFile() as f:
        f.seek(SIZE - 65536)
        f.write(tail.read_bytes())
        with zipfile.ZipFile(f) as z:
            return {
                int(i): z.getinfo("data/" + r["recording"] + ".h5")
                for i, r in split.items()
            }
