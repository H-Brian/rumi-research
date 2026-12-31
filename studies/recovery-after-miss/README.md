# After a missed grasp, should the robot aim again?

**31 December 2026 · Exploratory contact simulation · No physical trials**

A second attempt helped when the new position estimate was accurate. With 5 mm of simulated error per axis, re-aiming rescued 36 of 36 missed lifts in Jolt and 39 of 55 in Godot Physics. Repeating the original target rescued 12 in each engine. With 30 mm of error, re-aiming tied the simple retry in Jolt and fell behind in Godot Physics. Both engines had fewer modeled lifts per hour than a simple retry at 30 mm.

**What to check on a bench** — Measure how far the fresh estimate misses the cube, how long the measurement takes, and how often someone has to reset the scene. A faster or more accurate pickup earns its keep only if those costs are included. [Proposed SO-101 pilot](PILOT.md) · [Blank trial sheet](pilot.csv)

## How many missed lifts did the second reach recover?

Both engines ran the same 84 starting layouts. The cube could move during the first reach. Each retry started from the resulting state, with no repositioning or resetting of the cube. A successful first attempt ended the job.

| Rule after a miss | Jolt, 36 misses | Godot Physics, 55 misses |
|---|---:|---:|
| End job and reset | 0 | 0 |
| Repeat original aim | 12 | 12 |
| Re-aim with exact position | 36 | 41 |
| Re-aim with 5 mm error | 36 | 39 |
| Re-aim with 15 mm error | 28 | 31 |
| Re-aim with 30 mm error | 12 | 6 |

The engines disagreed on **31 first attempts**. On the 30 layouts both missed, the 5 mm estimate recovered 30 versus 10 for repeating in Jolt and 22 versus 7 in Godot Physics. Across all misses, re-aiming at 5 mm added 24 and 27 lifts respectively with no lost lifts versus repeating. At 30 mm Jolt gained eight and lost eight. Godot Physics gained four and lost ten. A tied total can hide different failures.

## Modeled time and manual help

A job is one sustained lift. Each reach consumes 2.5 simulated seconds. A new estimate adds 0.5 seconds, a successful lift gets 3 seconds for routine restocking, and a final failure requires one 10-second manual reset. Only the reaches ran in physics. All other times are illustrative accounting assumptions. The delay does not move the object in this calculation. At the decision point every missed cube moved slower than 1 mm/s.

| Backend | Rule | First lifts | Recovered | Manual resets | Modeled lifts/hour |
|---|---|---:|---:|---:|---:|
| Jolt | Reset | 48 | 0 | 36 | 242 |
| Jolt | Repeat | 48 | 12 | 24 | 300 |
| Jolt | Re-aim, 5 mm | 48 | 36 | 0 | 531 |
| Jolt | Re-aim, 30 mm | 48 | 12 | 24 | 293 |
| Godot Physics | Reset | 29 | 0 | 55 | 123 |
| Godot Physics | Repeat | 29 | 12 | 43 | 164 |
| Godot Physics | Re-aim, 5 mm | 29 | 39 | 16 | 331 |
| Godot Physics | Re-aim, 30 mm | 29 | 6 | 49 | 130 |

Divide total lifts by total elapsed time. In Jolt, for example, 84 first attempts, 36 fresh estimates, 36 retries, and 84 restocks take 570 seconds at 5 mm. At an illustrative $30 per hour for manual resets alone, reset labor per 84 jobs falls from $2.00 to $0 in Jolt and from $3.58 to $1.33 in Godot Physics when switching from repeating to re-aiming at 5 mm. No other labor, hardware, or compute cost is estimated.

With 10-second resets and fixed outcomes, waiting **12.67 seconds** per fresh estimate in Jolt or **14.22 seconds** in Godot Physics erases that advantage over repeating. These crossover times depend on this deliberate mix of failures. [Summary and sensitivity grid](summary.json) gives 0, 3, 10, and 30 second resets with 0.5, 5, and 15 second observations. Negative crossover values mean re-aiming already loses at zero delay.

## What the simulation can establish

We adapted [Rumi’s two-pad fixture](https://github.com/H-Brian/rumi-research/tree/253eaa9dc8a7a0debbf31aa7ce3e4b6f76d85118/studies/contact-grasp-insertion) for a fresh stress test. All lifts succeeded in the earlier grid. Here an unrestrained 40 mm, 50 g cube sits on a flat table. Two rotation-locked servo pads close on the original target. The pad mass is 150 g. Proportional and damping gains are 500 N/m and 15 N·s/m, with gravity compensation and 8 N per-axis force limits. No motor acts on the cube. A lift counts if the cube center stays at least 70 mm above the table for all final 60 physics samples, a 50 mm rise above its nominal start for 0.25 s at 240 Hz. A failed first lift is known from simulator state.

[The grid](design.py) crosses two yaw angles (0°, 15°), two nominal friction settings (0.35, 0.8), and 21 positions. Each position is centered or shifted 10, 20, 25, 32, or 42 mm in either direction along either horizontal axis. One paired Gaussian draw per layout supplies the horizontal measurement errors. Millimeter values are standard deviations per axis. No images or learned policy enter the rule. The exact-position case is a diagnostic reference. Re-aiming only changes the horizontal target.

The built-in solver left three missed cube centers more than 2 mm below nominal resting height. Keeping those trials preserves the complete grid. Omitting them leaves 38 rescues for re-aiming at 5 mm versus 12 for repeating. The solver defaults and idealized contact geometry limit the interpretation. These are repeated settings on one constructed grid. They cannot estimate field failure rates or establish a universal error limit.

**Decision** — Test the measurement on hardware. The experiment does not establish whether a real camera locates the cube accurately enough or whether another attempt increases damage. The previous agenda’s damage condition remains open. A lift is only part of a pick-and-place job.

## Reproduce

The [compact trial table](trials.csv) keeps one row per engine and layout, first-miss position and speed measurements, and the minimum cube-center height in each scoring window. Horizontal axes are X and Z, vertical is Y. Empty retry cells indicate first-attempt success. Match IDs to the generated grid. Recount with Python 3.12 and the standard library.

```sh
python3 score.py
python3 -m unittest -v test_study
```

To rerun physics on CPU, put Godot 4.8 stable (6b1d9928d) on PATH as godot and run from this directory.

```sh
sh run.sh
python3 score.py --pack rerun > rebuilt.csv
python3 score.py rebuilt.csv
diff -u trials.csv rebuilt.csv
```

[The simulator](run.gd) runs each policy from the beginning. Packing checks the full first-lift outcome, pose, speed, and a digest of the cube and pad transforms and velocities before any second move. The digest excludes solver internals. Each policy in an engine reproduced the same measured decision states. A second complete local run reproduced all ten detailed CSV files byte for byte. Platforms and solver versions can differ.
