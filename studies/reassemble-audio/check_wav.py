"""Read-only detector for the byte-as-PCM conversion signature. Python 3.12+, stdlib."""

import argparse
import io
import json
import wave
from pathlib import Path

LIMIT = 65536
MIN_FRAMES = 8
BITRATES = {
    3: (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0),
    2: (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0),
}


def inspect_prefix(data):
    """Return evidence, never a diagnosis about the entire recording."""
    try:
        with wave.open(io.BytesIO(data[:LIMIT]), "rb") as w:
            info = dict(
                wav_hz=w.getframerate(),
                wav_channels=w.getnchannels(),
                wav_bits=w.getsampwidth() * 8,
            )
            if w.getnchannels() != 1 or w.getsampwidth() != 4:
                return dict(status="out_of_scope", **info)
            samples = w.readframes(LIMIT // 4)
    except (wave.Error, EOFError, ValueError, OverflowError):
        return dict(status="unreadable_or_short_header")
    samples = samples[: len(samples) // 4 * 4]
    if len(samples) < 16:
        return dict(status="inconclusive", **info)
    if any(any(samples[k::4]) for k in (1, 2, 3)):
        return dict(status="no_match", **info)
    b = samples[::4]
    i = 0
    frames = 0
    shape = None
    while i + 4 <= len(b):
        a, z, rate, mode = b[i : i + 4]
        ver = (z >> 3) & 3
        hz_index = (rate >> 2) & 3
        # Only MPEG-1 and MPEG-2 Layer III with a specified bitrate.
        if (
            a != 255
            or z >> 5 != 7
            or ver not in BITRATES
            or (z >> 1) & 3 != 1
            or hz_index == 3
            or (mode & 3) == 2
        ):
            return dict(status="no_match", **info)
        kbps = BITRATES[ver][rate >> 4]
        if not kbps:
            return dict(status="no_match", **info)
        hz = (44100, 48000, 32000)[hz_index] // (1 if ver == 3 else 2)
        ch = 1 if mode >> 6 == 3 else 2
        if shape and shape != (ver, hz, ch):
            return dict(status="no_match", **info)
        shape = ver, hz, ch
        length = (144000 if ver == 3 else 72000) * kbps // hz + ((rate >> 1) & 1)
        if i + length > len(b):
            break
        i += length
        frames += 1
    if frames < MIN_FRAMES:
        return dict(status="inconclusive", frames=frames, **info)
    return dict(
        status="review",
        frames=frames,
        encoded_hz=shape[1],
        encoded_channels=shape[2],
        **info,
    )


def check(path):
    try:
        with Path(path).open("rb") as f:
            return inspect_prefix(f.read(LIMIT))
    except OSError as e:
        return {"status": "read_error", "detail": str(e)}


def main():
    ap = argparse.ArgumentParser(
        description="Inspect up to 64 KiB per local WAV for MP3 bytes stored as PCM integers. No writes or uploads."
    )
    ap.add_argument("files", nargs="+", type=Path)
    bad = unknown = False
    for path in ap.parse_args().files:
        finding = check(path)
        if finding["status"] == "review":
            bad = True
            finding["action"] = (
                "Check the source encoding. Decode the original MP3 before using these samples. Verify timing separately."
            )
        if finding["status"] not in ("no_match", "review"):
            unknown = True
        print(json.dumps({"path": str(path), **finding}))
    return 1 if bad else 2 if unknown else 0


if __name__ == "__main__":
    raise SystemExit(main())
