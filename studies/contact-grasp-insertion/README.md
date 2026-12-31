# Does lowering the cube before release improve insertion?
December 25, 2026 · Rumi Robotics · Controlled exploratory simulation, CPU-only. This is not an articulated robot, learned policy, physical hardware trial, or claim of real-world accuracy.

## Decision
Use clearance and independently observed final outcomes to choose an insertion approach. A successful lift, carry, or near-plate approach is not sufficient. Do not choose a high drop or a lowering method merely because it scores well in one simulator.

## Method
See [the frozen plan](PLAN.md), [freeze note](FREEZE.md), and [pre-held hashes](FROZEN.sha256). A free 40 mm, 50 g cube is squeezed by two 150 g dynamic, rotation-locked pads. Servo forces are bounded to ±8 N per world axis (500 N/m, 15 N·s/m, gravity compensation); only fingers receive actuator forces. No cube teleport, weld, artificial attachment, or grip constraint. MuJoCo translation-only joints, Bullet zero inverse angular inertia, and Jolt angular locks are ideal guides, not an arm model. Plate top 120 mm, bottom 100 mm, square openings 44 or 60 mm; source y=-160 mm, target y=160 mm. The fingers close, lift, carry, then either release high or lower before opening, withdraw, and settle. Lowering is a prescribed position trajectory, not force-aware insertion or a recovery controller. Both strategies use the same time budget of 7.5 s. 32 matched inputs: opening, yaw, initial lateral offset, nominal friction, and commanded target offset. Two release strategies, 240/480 Hz, three engines = 384 scored trials.
All 4 development controls passed in each engine/rate (24 total): wide aligned closed, open-jaw, undersized aperture, frictionless. No held-grid tuning. Lift and carry predicates use native cube position at 20 Hz within specified windows; final success requires both plus a slow, released cube below the plate near the hole during the final six samples. The approach proxy is center below 140 mm, distance <30 mm, and tilt <10° in the last three samples before opening at 5.2 s, not a proof of passage.
Contact logs are not equivalent across APIs: Bullet reports positive normal-force contacts, MuJoCo nonpositive separation contacts, Jolt reports colliding-body notifications. In particular, Jolt may report contacts outside observed load-bearing grip. Contact flags are diagnostics and the final no-pad-contact requirement is additional to geometry and velocity. Solver/margin/friction-material defaults are not calibrated to equivalent contact. Godot/Jolt uses separate cells in one world; every recorded cube stayed within its cell.

## Results
Full-task completions out of 32 paired starts per protocol:
| Backend | Rate (Hz) | High release | Lower first | Lower gains / losses |
|---|---:|---:|---:|---:|
| Bullet 3.2.7 | 240 | 25 | 23 | 4 / 6 |
| Bullet 3.2.7 | 480 | 21 | 23 | 4 / 2 |
| MuJoCo 3.3.7 | 240 | 32 | 25 | 0 / 7 |
| MuJoCo 3.3.7 | 480 | 32 | 25 | 0 / 7 |
| Godot 4.8 / Jolt | 240 | 24 | 24 | 0 / 0 |
| Godot 4.8 / Jolt | 480 | 24 | 24 | 0 / 0 |

All 384 lifted and carried. 302 completed the full task. All 192 wide (60 mm) conditions passed. Tight 44 mm centered target: 86/96; 3 mm commanded target offset: 24/96. Because the aligned 40 mm cube has nominal half-clearance 2 mm, 3 mm is deliberately outside that margin. All 192 lower runs met the approach proxy but 48 failed completion. Changing time step reversed the small Bullet aggregate preference; paired full-task verdicts changed in 4/64 Bullet, 2/64 MuJoCo, and 0/64 Jolt trials. MuJoCo and Jolt disagreed on 9/64 path/protocol verdicts at either rate. This is a deterministic grid with overlapping factors and no population estimate.
Do not extrapolate the more successful high release to real hardware: impact, component damage, grasp force, sensing, compliance, and physical geometry remain untested.

## Same-machine rerun
Jolt 240 Hz repeated 64 cases. All numeric sampled fields matched exactly at logged precision (including cube and pads); 177/9,664 rows differ in native contact flags across 32 cases. 140 left and 55 right flags changed (overlap), but none during the lift window and every final placed verdict matched. This is repeatability of the measured trajectory and outcome, not identical raw logs or an independent replication. The cause of the contact-flag variation is not established.

## Reproduction
Python 3.12.16, NumPy 2.3.5, MuJoCo 3.3.7, PyBullet 3.2.7, Godot 4.8.stable.official.6b1d9928d with Jolt enabled. Run on CPU. PyBullet may compile from source on Python 3.12 (we used GCC/G++); setup can take several minutes. From this directory:
```sh
python -m venv .venv
. .venv/bin/activate
CC=gcc CXX=g++ pip install -r requirements.txt
mkdir -p dev results rerun
python cases.py
# verify the frozen design
sha256sum -c FROZEN.sha256
for hz in 240 480; do
  for e in Bullet MuJoCo; do python simulate.py --engine "$e" --hz "$hz" --dev; done
  godot --headless --path godot --fixed-fps "$hz" --script run.gd -- "$hz" dev
done
python analyze.py --dev
for hz in 240 480; do
  for e in Bullet MuJoCo; do python simulate.py --engine "$e" --hz "$hz"; done
  godot --headless --path godot --fixed-fps "$hz" --script run.gd -- "$hz"
done
python analyze.py
```
For archived-data-only analysis, unzip each `results/*-trajectories.zip` into `results/`; unzip `dev/control-trajectories.zip` into `dev/`. Then run `python analyze.py --dev` and `python analyze.py` (stdlib only). For the Jolt repeat, unzip `rerun/jolt-repeat.zip` into `rerun/` and run `python repeat_check.py`. Raw CSVs are 20 Hz samples with both fingers' positions, cube height, speed, tilt, native contact flags, and maximum commanded force component. Data and methods are linked from [the interactive brief](https://rumirobotics.com/research/briefs/contact-grasp-insertion/).

## Next test
Keep the tight-opening offset as a stress case. Compare fixed lowering with a force-limited, small lateral alignment search using a separately observed opening center; evaluate final stable placement and contact forces/impact, plus a time budget and failed-grasp controls. Establish equivalent contact models or obtain independent physical fixture trials before generalizing.
