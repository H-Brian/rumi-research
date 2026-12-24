"""Separate MP3 implementation. libmpg123 decodes, FFmpeg only resamples float PCM here."""

import ctypes as c
import ctypes.util, sys
import numpy as np
from subprocess import run

L = c.CDLL(ctypes.util.find_library("mpg123") or "libmpg123.so.0")
P, I, Z = c.c_void_p, c.c_int, c.c_size_t


def bind(name, out, *args):
    f = getattr(L, "mpg123_" + name)
    f.restype = out
    f.argtypes = args
    return f


init = bind("init", I)
new = bind("new", P, c.c_char_p, c.POINTER(I))
delete = bind("delete", None, P)
no_formats = bind("format_none", I, P)
allow = bind("format", I, P, c.c_long, I, I)
start = bind("open_feed", I, P)
feed = bind("feed", I, P, c.c_char_p, Z)
read = bind("read", I, P, P, Z, c.POINTER(Z))
fmt = bind("getformat", I, P, c.POINTER(c.c_long), c.POINTER(I), c.POINTER(I))
if init() != 0:
    raise RuntimeError("libmpg123 initialization failed")


def mpg123(blob):
    handle = new(None, None)
    if not handle:
        raise RuntimeError("libmpg123 handle")
    try:

        def ok(rc):
            if rc:
                raise RuntimeError("mpg123 error " + str(rc))

        ok(no_formats(handle))
        # Permit the two native rates and both channel layouts as floats.
        for rate in [16000, 48000]:
            ok(allow(handle, rate, 3, 0x200))
        ok(start(handle))
        ok(feed(handle, blob, len(blob)))
        block = c.create_string_buffer(65536)
        pieces = []
        count = Z()
        actual = None
        while True:
            rc = read(handle, block, len(block), c.byref(count))
            if count.value:
                pieces.append(block.raw[: count.value])
            if rc == -11:
                sr, ch, enc = c.c_long(), I(), I()
                ok(fmt(handle, c.byref(sr), c.byref(ch), c.byref(enc)))
                assert enc.value == 0x200 and ch.value in (1, 2)
                assert actual is None or actual == (sr.value, ch.value)
                actual = sr.value, ch.value
            elif rc in [-10, -12]:
                break
            else:
                ok(rc)
        if not actual or not pieces:
            raise ValueError("No PCM")
        sr, ch = actual
        return np.frombuffer(b"".join(pieces), np.float32).reshape(-1, ch), sr
    finally:
        delete(handle)


def resample(x, rate):
    if rate == 16000:
        return np.clip(x, -1, 1)
    p = run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-f",
            "f32le",
            "-ar",
            str(rate),
            "-ac",
            str(x.shape[1]),
            "-i",
            "pipe:0",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "pipe:1",
        ],
        input=x.astype("<f4", copy=False).tobytes(),
        capture_output=True,
        check=True,
        timeout=60,
    )
    return np.clip(np.frombuffer(p.stdout, "<f4").reshape(-1, x.shape[1]), -1, 1)
