"""Exercise the real patched module using all microphone arrays in one source member."""

from pathlib import Path
import h5py, os, sys, subprocess, tempfile
from reproduce import member
from acquire import CAMS

with member(21) as (h, _), tempfile.TemporaryDirectory() as temp:
    f = Path(temp) / "microphones.h5"
    with h5py.File(f, "w") as d:
        for c in CAMS:
            key = c + "_audio"
            d.create_dataset(key, data=h[key][:])
    subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd="fixed",
        env=dict(os.environ, REASSEMBLE_AUDIO_H5=str(f.resolve())),
        check=True,
    )
