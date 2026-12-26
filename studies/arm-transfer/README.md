# Does a placement fix work across five simulators?

**A 2 mm shift saved 16 of 16 missed placements in MuJoCo. In Drake it rescued one and spoiled four.** All five simulated arms lifted and carried the cube in all 128 matched cases. They agreed on 57 successful placements and four failures. The other 67 verdicts depended on the implementation. This study has no hardware trials.

[Open the interactive matrix](https://rumirobotics.com/research/cross-simulator/#matrix) · [Inspect trial 11](https://rumirobotics.com/research/cross-simulator/#compare) · [Test feedback](https://rumirobotics.com/research/cross-simulator/#feedback) · [Read the plan](PLAN.md)

## The experiment

A four-axis SCARA arm closes its jaws around a free 40 mm cube, carries it 320 mm and releases it above an opening. The narrower opening leaves just 2 mm on each side of a straight, centered cube. We varied the opening, starting angle, pickup shift, friction, aim, release height and physics rate. In trial 11 all five cubes passed the approach check. Only the Drake cube satisfied the final placement rule.

| Simulation | Placed out of 128 | Missed after passing approach | Tight, centered | Tight, 3 mm off | After 2 mm correction |
|---|---:|---:|---:|---:|---:|
| [MuJoCo](mj/) | 109 | 16/64 | 16/16 | 0/16 | 16/16 |
| [Bullet](bullet/) | 93 | 24/64 | 8/16 | 0/16 | 8/16 |
| [Jolt](jolt/) | 98 | 20/64 | 12/16 | 0/16 | 12/16 |
| [PhysX](physx/) | 91 | 20/62 | 10/16 | 0/16 | 10/16 |
| [Drake](drake/) | 85 | 17/64 | 11/16 | 13/16 | 10/16 |

The last three columns use lowered releases at 44 mm. The last column starts 3 mm off center and uses a known direction. The original [MuJoCo study](../scara-insertion/) supplied the reference. All 128 placement rows and 64 correction rows matched the earlier exported fields, including 16 reused baselines.

### How sensitive is the comparison?

MuJoCo, Bullet, Jolt and PhysX disagreed on 28/128 placements. Adding Drake raised the count to 67/128. Increasing the physics rate from 240 to 480 Hz changed 3, 5, 4, 3 and 31 of 64 paired verdicts in table order. The [Drake sensitivity check](drake/) changed only the contact stiffness of the cube after we saw these results. Going from 2 to 0.5 MPa flipped 32 of 128 verdicts. The 10 MPa variant failed a required control and we stopped before scoring. The table retains the original 2 MPa setting.

Nominal paths, geometry, effort limits and outcome rules are shared. Motor implementation, inertia, friction laws, contacts and solver details vary. Differences between implementations do not identify the most realistic engine or isolate one cause. Counting votes cannot establish what a real cube would do.

## Can the arm find the error?

At 3.90 s the feedback rule gets one simulated lateral position reading, possibly delayed or distorted. It requests the opposite displacement, capped at 4 mm, over 3.95–4.65 s. The motion script generates the original aiming error. The rule sees only the reading. It has no image estimator, learned policy, retry or way to recover an object after release.

Each cell shows **completed without → with feedback** on the same starts. Clean and biased tests each use seven offsets with a straight cube. The follow-ups explore eight rotated starts and seven offsets with simulated play in the shoulder command.

| Simulation | Clean /7 | +3 mm bias /7 | 15° start /8 | ±0.50° play /7 |
|---|---:|---:|---:|---:|
| MuJoCo | 3 → 7 | 3 → 2 | 0 → 8 | 0 → 2 |
| Bullet | 3 → 7 | 3 → 2 | 0 → 0 | 0 → 3 |
| Jolt | 3 → 7 | 3 → 2 | 0 → 4 | 0 → 2 |
| PhysX | 3 → 7 | 3 → 2 | 0 → 2 | 0 → 2 |
| Drake | 6 → 7 | 6 → 7 | 5 → 3 | 5 → 6 |

In the first four implementations the biased reading saved the +3 and +4 mm attempts and spoiled the −1, 0 and +1 mm attempts. A 3 mm loss of corrective travel left every paired verdict unchanged. That intervention removes up to 3 mm from the correction alone. The separate shoulder model introduces direction-dependent play throughout each movement. Neither model was calibrated against a gearbox.

**A useful hardware check** would measure a centered placement, a 3 mm aiming error and a rotated start, each with feedback off and on. Use an independent view to score the resting position. Record failures as well as successes.

## Reproduce the analysis

From this folder, use Python 3.12 and the standard library. Keep assertions enabled.

```sh
sha256sum -c SHA256SUMS
python analyze.py
python check.py
python dashboard/build.py
```

Open `dashboard/Rumi-Five-Engines.html` locally. It embeds both grids. Use `paired.csv` for row-level analysis, or [summary.json](summary.json) for paired gains and losses. [Engine folders](#the-experiment) give independent simulation instructions. Reruns on this machine matched at exported precision. Different builds may change outcomes.

- [Planned grid](cases.csv) per engine contains 8 controls, 128 main rows, 48 known corrections and 168 rows in 12 paired conditions. Controls check wide alignment, open jaws, a blocked opening and a frictionless grasp at each rate. All five baseline implementations passed.
- [Exploratory grid](extra.csv) contains eight repeated controls, 32 rows varying the starting angle and 42 shoulder rows. All 40 overlapping baseline observations matched per engine. The two grids total 2,170 rows including controls and repeated starts. Sensitivity runs are separate. These rows are not independent trials.
- In the combined file, join on engine, grid and ID. X and Y are relative to the opening in mm. Z is height above the floor in mm. Tilt is measured from vertical in degrees. Positive applied displacement is subtracted from commanded X. Raw position and tilt snapshots are stored at 5.20 and 7.50 s. The engine drivers score unrounded states across time windows, which cannot be reconstructed from the two snapshots alone.
- [Protocol](protocol.py) and [follow-up](followup.py) define the inputs. Each noise level uses one shared Gaussian draw per offset. Inspect the generated data in [the dashboard](https://rumirobotics.com/research/cross-simulator/) before drawing conclusions from a small subset.

Rumi Robotics · December 26, 2026 · Controlled CPU simulation
