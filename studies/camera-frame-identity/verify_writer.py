"""Run the archived NERO verifier using its actual LeRobot reader and TorchCodec."""

import sys
from pathlib import Path

import verify_export

for name in sys.argv[1:]:
    if name == "scoped":
        import alternate

        alternate.enable()
    folder = Path("work") / name
    assert not (folder / "lerobot/INCOMPLETE").exists()
    sys.argv = [
        "verify_export",
        str(folder / "lerobot"),
        "--output",
        str(folder / "verified.json"),
    ]
    verify_export.main()
