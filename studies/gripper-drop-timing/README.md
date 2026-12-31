# Can a gripper marker distinguish a drop from controlled lowering?

December 27, 2026 · H-Brian · Rumi Robotics

**Research decision:** the fixed relative-motion cue passed the predeclared episode gate on both contact solvers; proceed to more realistic tests, not deployment. It sacrifices recall and interval accuracy for fewer negative-episode alarms. No hardware test, learned policy, or automatic stop function.

This follows [the GAM timing comparison](https://github.com/H-Brian/rumi-research/tree/main/studies/gam-robot-timing). In a separate analytic pilot, acceleration detected 24/24 generated falls, but alerted on 10/48 negatives. We froze a new contact-resolved comparison before scoring the evaluation seeds. The actual dynamic cube is held on retractable L-shaped support jaws, not a friction-only robot hand. Both Godot 4.8 solvers ran the same 24 release/retention pairs (48 episodes each), with four carrier motions and four paired observation treatments. Each engine had 24 positive and 24 negative episodes; all 48 intended command outcomes agreed with the logged reference in each. References depend on downward velocity, height, and low measured impulse, not a command label or image. The configurations reuse seeds, geometry, and observation model; **96 scored episodes, not 96 independent scenarios**.

| Method | Jolt in-flight hits / 24 | Jolt negative alerts / 24 | Godot Physics hits / 24 | Godot Physics negative alerts / 24 |
|---|---:|---:|---:|---:|
| Adapted historical RGB (offline) | 9 | 0 | 8 | 0 |
| Causal speed | 24 | 12 | 24 | 12 |
| Causal acceleration | 24 | 7 | 24 | 5 |
| Causal relative motion | 20 | 0 | 20 | 0 |

Episode F1 (relative: 0.909 in both; acceleration: 0.873/0.906) cleared the predeclared >=80% hits, <=10% negative alerts, and strict improvement gate. The Godot Physics F1 margin is small. Both missed the **same four pair IDs 6, 12, 19, 22** (release episode IDs 12, 24, 38, 44), all at orange distractor + intermittent marker occlusion; other three observation treatments were 6/6 each. Relative motion flagged outside the reference interval on 11/24 Jolt and 9/24 Godot Physics positive episodes. It matched 14/24 and 17/28 reference intervals at IoU ≥0.3; acceleration matched 24/24 and 24/28. Godot Physics sometimes produced multiple intervals per episode. Median in-flight alert delay was 0.092/0.079 s (simulated time, not real pipeline latency). All four methods' episode counts were independently recounted from saved intervals using integer ticks. All causal predictions passed a prefix-invariance check at four truncations per episode. Marker observations were available 99.17% of frames, but color centroid availability does not establish identity.

## Reproducibility

- [Frozen protocol](PROTOCOL.md), [source hashes](FROZEN.sha256), [physics fixture](simulate.gd), [pixel scoring](evaluate.py), [integer-tick recount](recount.py), [full output](results/summary.json).
- CPU Godot 4.8 stable 6b1d9928d; Jolt Physics and GodotPhysics3D project settings. Python 3, NumPy, Pillow. No downloads, weights, or paid jobs. Headless physics simulation runs took about 30 and 25 seconds concurrently; scoring took about 16 seconds.
- In this directory (the private checkpoint also includes actual physics state logs), run:

    sha256sum -c FROZEN.sha256
    mkdir -p rerun
    godot --headless --path . --fixed-fps 120 --script simulate.gd -- "$PWD/rerun/jolt.jsonl" 2026122800 24
    godot --headless --path godotphysics --fixed-fps 120 --script simulate.gd -- "$PWD/rerun/godot.jsonl" 2026122800 24
    python evaluate.py --jolt rerun/jolt.jsonl --godot rerun/godot.jsonl --out rerun/summary.json
    python recount.py rerun/summary.json

To recount saved outputs without rerunning physics: python recount.py results/summary.json. If raw state logs are bundled, score them directly with python evaluate.py --jolt results/jolt.jsonl --godot results/godot.jsonl --out rerun/summary.json. Exact byte-level simulation reproduction can vary by platform.

## Follow-up on the four misses

[Two gripper markers](../two-gripper-markers/) recovered all four on replay in each backend. Separate fresh trials show when a backup helps and when the answer must remain unknown. The original study counts are unchanged.

## Limitations and next test

Images are stylized color projections of actual logged physics poses (not native simulator camera renders; approximated axis-aligned cube, kinematic gripper marker, known calibration). Orange distractors and marker occlusion are engineered. No physical validation, arbitrary objects, articulated SO-101 dynamics, RGB camera latency, or measured sensor noise. The labels are an operational definition, and thresholds are not universal; contact models differ. Same seed/commands across engines are paired, not independent external confirmation. Zero observed negative alerts in 24 negatives per solver is not a zero underlying false-alarm probability. A genuine alert precision/latency guarantee would require more positives, timing-matched negatives, and new camera/marker conditions. Keep the result **research-only**. Next: maintain an explicit UNKNOWN when marker is missing or object identity ambiguous, try a second marker or independent view, and freeze a coverage/error gate before new scenes and separately timed footage. Do not tune on these four failures as a held-out test.
