"""Build a fixed contact stress grid and paired observation errors (mm)."""
import itertools, json, random
from pathlib import Path


def cases():
    rng = random.Random(43129)
    for i, (mu, yaw, axis, offset, sign) in enumerate(itertools.product(
            (0.35, 0.8), (0, 15), ("x", "z"), (0, 10, 20, 25, 32, 42), (-1, 1))):
        if not offset and (sign < 0 or axis == "z"):
            continue
        yield dict(id=i, mu=mu, yaw=yaw, x=sign * offset if axis == "x" else 0,
                   z=sign * offset if axis == "z" else 0, axis=axis,
                   nx=rng.gauss(0, 1), nz=rng.gauss(0, 1))


if __name__ == "__main__":
    p = Path(__file__).parent / "cases.json"
    p.write_text(json.dumps(list(cases()), separators=(",", ":")) + "\n")
