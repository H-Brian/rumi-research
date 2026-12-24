"""Parser unit tests. No third party imports, credentials, network or media output."""

import unittest, struct, random, hashlib
from check_wav import inspect_prefix, check
from pathlib import Path
import tempfile


def chunk(tag, body):
    return tag + struct.pack("<I", len(body)) + body + (b"\0" if len(body) % 2 else b"")


def fixture(values, junk=b"", channels=1, bits=32):
    size = bits // 8 * channels
    fmt = struct.pack("<HHIIHH", 1, channels, 16000, size * 16000, size, bits)
    payload = bytearray(4 * len(values))
    payload[::4] = values
    return chunk(
        b"RIFF",
        b"WAVE"
        + chunk(b"fmt ", fmt)
        + (chunk(b"JUNK", junk) if junk else b"")
        + chunk(b"data", payload),
    )


class TestProbe(unittest.TestCase):
    # Header-only parser fixtures. Zero placeholders deliberately cannot
    # establish the existence of a usable acoustic signal.
    frame = bytes.fromhex("fffb14c4") + bytes(92)

    def test_minimum_eight(self):
        self.assertEqual(
            inspect_prefix(fixture(self.frame * 7))["status"], "inconclusive"
        )
        self.assertEqual(inspect_prefix(fixture(self.frame * 8))["status"], "review")

    def test_broken_chain(self):
        self.assertEqual(
            inspect_prefix(fixture(self.frame * 8 + bytes(20)))["status"], "no_match"
        )

    def test_ignores_riff_metadata(self):
        self.assertEqual(
            inspect_prefix(fixture(bytes(4096), junk=self.frame * 9))["status"],
            "no_match",
        )

    def test_silence_and_byte_range_values(self):
        for v in [
            bytes(8192),
            bytes([1]) * 8192,
            bytes(range(256)) * 32,
            random.Random(20261224).randbytes(8192),
        ]:
            self.assertEqual(inspect_prefix(fixture(v))["status"], "no_match")

    def test_truncated_file(self):
        for data in (b"", b"RIFF", fixture(bytes(2))[:22], fixture(b"")):
            self.assertIn(
                inspect_prefix(data)["status"],
                ["unreadable_or_short_header", "inconclusive"],
            )

    def test_unsupported(self):
        for v in (
            fixture(self.frame * 9, bits=16),
            fixture(self.frame * 8, channels=2),
        ):
            self.assertEqual(inspect_prefix(v)["status"], "out_of_scope")

    def test_never_modifies_file(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "control.bin"
            data = fixture(self.frame * 9)
            p.write_bytes(data)
            self.assertEqual(check(p)["status"], "review")
            self.assertEqual(p.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
