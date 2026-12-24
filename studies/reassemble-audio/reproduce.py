"""Validate the exact upstream sidecar function and the patch. No LeRobot training stack needed."""

import ast, contextlib, csv, gc, hashlib, io, json, struct, subprocess, sys, tempfile, time, zipfile, zlib
from pathlib import Path
import numpy as np
import h5py, soundfile as sf
from acquire import SAMPLE, CAMS, source, full, index
from check_wav import inspect_prefix, check, LIMIT
from reference import mpg123, resample

OUT = Path("results")
OUT.mkdir(exist_ok=True)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def writer(p):
    # Only the functions under test, plus their two top-level constants.
    tree = ast.parse(Path(p).read_text())
    tree.body = [
        n
        for n in tree.body
        if (
            isinstance(n, ast.FunctionDef)
            and n.name in ("write_sidecars", "_write_audio")
        )
        or (
            isinstance(n, ast.Assign)
            and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id in ("AUDIO_KEYS", "AUDIO_SAMPLE_RATE")
        )
    ]
    env = {
        "np": np,
        "gc": gc,
        "Path": Path,
        "subprocess": subprocess,
        "tempfile": tempfile,
    }
    exec(compile(tree, str(p), "exec"), env)
    return env["write_sidecars"]


@contextlib.contextmanager
def member(i):
    info = index()[i]
    with source(i).open("rb") as f, tempfile.TemporaryFile() as out:
        head = f.read(30)
        assert head[:4] == b"PK\x03\x04" and info.compress_type == 8
        name, extra = struct.unpack("<HH", head[-4:])
        assert f.read(name).decode() == info.filename
        f.read(extra)
        z = zlib.decompressobj(-15)
        crc = 0
        while not z.eof:
            block = f.read(1 << 18)
            assert block
            decoded = z.decompress(block)
            assert out.tell() + len(decoded) <= info.file_size
            crc = zlib.crc32(decoded, crc)
            out.write(decoded)
        assert out.tell() == info.file_size and info.CRC == crc
        with h5py.File(out, "r") as h:
            yield h, info


def compare(ep, h, info, cam, old, new):
    array = h[cam + "_audio"][:]
    assert (
        array.dtype.kind in "iu"
        and array.ndim == 1
        and 0 <= array.min() <= array.max() <= 255
    )
    mp3 = array.astype(np.uint8).tobytes()
    pub = full(ep, cam)
    actual = pub.read_bytes()
    baseline = old.read_bytes()
    signature = inspect_prefix(actual[:LIMIT])
    original, sr = sf.read(pub, dtype="int32")
    assert np.array_equal(original, array)
    assert actual == baseline, (ep, cam, "different WAV serialization")
    assert signature["status"] == "review"
    # Decode with libmpg123 independently of the ffmpeg patch.
    ref, rate = mpg123(mp3)
    assert (
        signature["encoded_hz"] == rate
        and signature["encoded_channels"] == ref.shape[1]
    )
    desired = resample(ref, rate)
    output, hz = sf.read(new, dtype="float64", always_2d=True)
    assert (
        output.shape == desired.shape
        and hz == 16000
        and sf.info(new).subtype == "PCM_32"
    )
    assert np.isfinite(output).all() and np.max(abs(output)) > 0
    diff = float(np.abs(output - desired).max())
    assert diff <= 1e-4, (ep, cam, diff)
    status = check(new)["status"]
    assert status == ("no_match" if output.shape[1] == 1 else "out_of_scope")
    # Include every channel in a separate in-scope, mono negative.
    for channel in output.T:
        f = io.BytesIO()
        sf.write(f, channel[:17000], 16000, format="WAV", subtype="PCM_32")
        assert inspect_prefix(f.getvalue())["status"] == "no_match"
    # Numeric consistency with the advertised source format. This also
    # detects channel collapse and lost samples independently of duration.
    return dict(
        episode=ep,
        source=info.filename,
        member_crc32=f"{info.CRC:08x}",
        microphone=cam,
        source_type=str(array.dtype),
        audio_timestamp=cam + "_audio" in h["timestamps"],
        mp3_sha256=sha(mp3),
        wav_sha256=sha(actual),
        old_exact=actual == baseline,
        source_hz=rate,
        source_channels=ref.shape[1],
        source_samples_per_channel=len(ref),
        old_frames=len(original),
        old_hz=sr,
        old_seconds=round(len(original) / sr, 6),
        new_frames=len(output),
        new_hz=hz,
        new_seconds=round(len(output) / hz, 6),
        new_channels=output.shape[1],
        new_sha256=sha(new.read_bytes()),
        max_abs_error=diff,
        corrected_check=status,
    )


def main():
    old = writer("base/scripts/port_reassemble.py")
    new = writer("fixed/scripts/port_reassemble.py")
    rows = []
    elapsed = 0
    for ep in SAMPLE:
        with member(ep) as (h, info), tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            old(dest / "old", ep, h, False, True)
            t = time.perf_counter()
            new(dest / "new", ep, h, False, True)
            elapsed += time.perf_counter() - t
            for cam in CAMS:
                fname = f"audio/episode_{ep:06d}/{cam}.wav"
                row = compare(
                    ep, h, info, cam, dest / "old" / fname, dest / "new" / fname
                )
                rows.append(row)
                print(
                    ep,
                    cam,
                    row["old_seconds"],
                    row["new_seconds"],
                    row["new_channels"],
                    row["max_abs_error"],
                    flush=True,
                )
    assert len(rows) == 15
    with (OUT / "end_to_end.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("Total patch elapsed (seconds)", round(elapsed, 3))


if __name__ == "__main__":
    main()
