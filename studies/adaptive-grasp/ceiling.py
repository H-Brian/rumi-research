"""Retrospective upper bounds from the complete simulated action menu."""
from pathlib import Path
import sys
from baselines import Trials

def bounds(t):
    possible = t.done.any(axis=2)
    return dict(layouts=len(t.idx), any_pair=int(possible.any(axis=1).sum()),
                any_first=int(t.one.any(axis=1).sum()),
                face_first_any_retry=int(possible[:,1].sum()),
                no_pair=int((~possible.any(axis=1)).sum()))

if __name__ == "__main__":
    for split in ("test", "stress"):
        for engine in ("jolt", "builtin"):
            print(split, engine, bounds(Trials(Path(sys.argv[1]), engine, split)))
