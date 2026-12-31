# Passive square-hole insertion: three physics backends
December 25, 2026 · Controlled exploratory simulation. No physical trials, learned policy, or robotic arm; no claim of real-world accuracy.

## Decision
Before choosing a contact-rich controller solely by simulation score, test clearance and physics time step. A change in total can hide a different set of individual successes, even with unchanged totals.

## Method
See the frozen [plan](PLAN.md). 40 mm, 50 g cube released from rest 200 mm above floor; aperture plate spans z=100–120 mm. Four square apertures, four yaw angles, and four lateral offsets, 64 paired cases, each at 240 and 480 Hz. All three CPU physics backends used nominal friction 0.5 and zero bounce. The solvers, margins, material-combination laws, and default friction details are not calibrated to equivalent physical contact. Godot/Jolt is a general-purpose game physics backend. The same start is tested in each backend; Godot uses separated cells (0.5 m spacing). No grasp attachment. At final six 20 Hz samples, pass requires center below 75 mm, horizontal distance <100 mm, and speed <30 mm/s in every sample. This is a passive insertion component, not a policy score.

## Results
| Backend | 240 Hz | 480 Hz | Individual verdicts changed |
|---|---:|---:|---:|
| Bullet 3.2.7 | 32/64 | 21/64 | 11 |
| MuJoCo 3.3.7 | 38/64 | 37/64 | 3 |
| Godot 4.8 / Jolt | 20/64 | 20/64 | 2 |

All six engine/rate configurations blocked the centered aligned 38 mm aperture and passed the centered aligned 60 mm one. All 16 undersized starts failed in all configurations. At 240 Hz pair disagreements: Bullet/MuJoCo 6, Bullet/Jolt 12, MuJoCo/Jolt 18. At 480 Hz: 16, 3, 17. An identical local rerun reproduced all six trajectory CSV files byte-for-byte; that is repeatability on this machine, not an independent replication. No physical reference. No attempt to tune after seeing results.

## Reproduce (CPU)
Use Python 3.12 with a virtual environment and installed Godot 4.8 stable (Jolt built in; [official Jolt docs](https://docs.godotengine.org/en/4.7/tutorials/physics/using_jolt_physics.html)). From this study directory:
```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
mkdir -p results
python pilot.py
for hz in 240 480; do
  godot --headless --path godot --fixed-fps "$hz" --script run.gd -- "$hz"
done
python analyze.py
```
The six full-precision trajectory CSVs from the run are in `results/trajectories.zip`. Extract into `results/` to score without simulating; running the commands above regenerates the files. The results table and individual verdicts are in `results/summary.txt` and `results/outcomes.csv`. The repeatability check is `results/rerun-check.txt`. Godot version string: 4.8.stable.official.6b1d9928d; Python 3.12.16. All calculations were local; no paid jobs used.

## Next test
Calibrate contact margins/friction against a common simple drop/slide control, then repeat the aperture sweep with independently specified margins and an active insertion fixture. A physical experiment with known aperture clearance and lift/drop times is needed before preferring any engine.
