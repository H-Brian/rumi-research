"""An illustrative one-dimensional camera check. No simulator or robot required.

All distances are changes in millimetres from a known starting position.
The two images share a reference. A fixed mark on the table supplies a
separate constraint because its true displacement is known to be zero.
"""
import argparse


def readings(block, offset, mark_motion=0):
    """Return two apparent block movements and the apparent mark movement."""
    return block + offset, block + offset, mark_motion + offset


def estimate(first, second, mark):
    """Infer block movement assuming the mark stayed fixed."""
    return (first + second) / 2 - mark


def verify():
    """Exercise both ambiguous examples, the slider grid and a failed assumption."""
    moved = readings(30, 0)
    shifted = readings(0, 30)
    assert moved[:2] == shifted[:2] == (30, 30)
    assert estimate(*moved) == 30 and estimate(*shifted) == 0
    for block in range(-40, 41):
        for offset in range(-40, 41):
            a, b, mark = readings(block, offset)
            assert a == b
            assert (a + b) / 2 - block == offset
            assert estimate(a, b, mark) == block
            assert estimate(*readings(block, offset, 10)) == block - 10
    assert estimate(*readings(0, 30, 10)) == -10


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg, default, label in [
        ("block", 0, "actual movement of the block"),
        ("offset", 30, "shared position error"),
        ("mark", 0, "actual movement of the reference mark"),
    ]:
        parser.add_argument("--" + arg, type=int, default=default,
                            help=label + " in mm (default %(default)s)")
    args = parser.parse_args()
    verify()
    a, b, mark = readings(args.block, args.offset, args.mark)
    inferred = estimate(a, b, mark)
    print(f"Block readings     {a:+d} mm and {b:+d} mm")
    print(f"Actual movement    {args.block:+d} mm")
    print(f"Two-view average   {(a + b) / 2:+g} mm")
    print(f"Mark reading       {mark:+d} mm")
    print(f"After subtraction  {inferred:+g} mm")
    print(f"Remaining error    {inferred - args.block:+g} mm")


if __name__ == "__main__":
    main()
