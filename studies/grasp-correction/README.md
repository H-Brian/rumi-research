# How far should a robot correct a missed grasp?

Rumi Robotics · December 31, 2026 · Simulation study · [Explore the results](https://rumirobotics.com/research/grasp-correction/)

**A simple halfway correction matched or beat our new risk limit on completed pickups.** When the robot missed a block, two estimates of where to retry could disagree. The halfway comparison split the difference in the uncertain direction. We tested whether a more selective limit could prevent large mistakes and finish more work.

[Follow-up study](FOLLOWUP.md) · On a new mix of simulated jobs, an adaptive correction gained 38 and 61 pickups over halfway. [Change the mix](https://rumirobotics.com/research/grasp-correction/#followup) to see where the gains came from.

## Main comparison

We set aside 2,048 layouts after development and ran the same layouts in each physics engine. All three methods shared the first grasp, observations, extra pictures, and retry opportunities. A job allowed at most one retry. A verified pickup required a block-center height of at least 70 mm throughout the last quarter-second of the lift and a consistent outcome report. Unknown and conflicting reports earned no credit.

| Method | Jolt pickups | Jolt extreme errors | Godot Physics pickups | Godot Physics extreme errors |
|---|---:|---:|---:|---:|
| Previous controller | 1,966 | 14 | 1,825 | 19 |
| Halfway correction | 1,978 | 5 | 1,837 | 7 |
| Risk limit | 1,978 | 4 | 1,836 | 5 |

An extreme error means the commanded retry center was at least 40 mm from the block when the retry started. Pickups count all 2,048 jobs per engine. Extreme errors count only the **895 executed retries in Jolt and 1,458 in Godot Physics**. A large aiming error can still end in a pickup.

Compared with the previous controller, the risk limit reduced extreme errors by 71% in Jolt and 74% in Godot Physics. It rescued 14 pickups and lost two in Jolt. It rescued 19 and lost eight in Godot Physics. Against halfway, the risk limit rescued three and lost three in Jolt. It rescued six and lost seven in Godot Physics.

## How certain was the gain?

We estimated pickups per hour under a shared time budget. Our model charged two seconds per first attempt, 0.12 seconds per reported miss, 0.25 seconds per extra image, 2.25 seconds per executed retry, and either three seconds per completed job or ten per unresolved job. These rates exclude decision time and depend on the assumed costs.

| Risk limit minus comparison method | Jolt pickups/hour, 95% interval | Godot Physics pickups/hour, 95% interval |
|---|---:|---:|
| Previous controller | +6.92 [2.31, 12.05] | +4.78 [0.00, 9.91] |
| Halfway correction | 0.00 [−3.52, 3.47] | −0.44 [−3.54, 2.59] |
| Best available comparison in each resample | 0.00 [−3.54, 0.58] | −0.44 [−3.56, 1.73] |

We resampled 32 paired batches of 64 jobs 10,000 times within each engine. The last row reselects the best of eight alternatives in each draw. The first table highlights two of those alternatives. The risk limit did not establish a throughput advantage over the strongest comparison in either engine. We kept it experimental.

## What if the visual landmarks move together?

**[Worked example · Can two cameras agree and both be wrong?](CAMERA_AGREEMENT.md)** [Move a block or shift the reference](https://rumirobotics.com/research/camera-agreement/) to see why two identical readings can call for different corrections. In a [separate four-engine check](../second-view/), we counted how often another image rescued a grasp or spoiled a successful one.

A camera can give a precise reading relative to a marker that has slipped. We deliberately moved a group of landmarks and tested the same 384 layouts at two distances. The direction of motion was 0°, 30°, 60°, or 90° to a seam in the tabletop. Each cell shows verified pickups out of 384.

| Engine | Landmark shift | Previous | Halfway | Risk limit |
|---|---|---:|---:|---:|
| Jolt | 30 mm | 349 | 371 | 373 |
| Jolt | 55 mm | 332 | 348 | 327 |
| Godot Physics | 30 mm | 308 | 330 | 329 |
| Godot Physics | 55 mm | 280 | 290 | 276 |

After seeing large differences at 30°, we ran a separate exploratory comparison at 55 mm on **384 new layouts per engine**. Each angle below covers 96 jobs. Relative to the risk limit, halfway finished 51 more jobs in Jolt and 92 more in Godot Physics.

| Angle to seam | Jolt halfway | Jolt risk limit | Godot Physics halfway | Godot Physics risk limit |
|---|---:|---:|---:|---:|
| 15° | 90 | 66 | 79 | 39 |
| 25° | 89 | 68 | 75 | 42 |
| 35° | 88 | 86 | 78 | 71 |
| 45° | 90 | 86 | 84 | 72 |
| **All four** | **357** | **306** | **316** | **224** |

A shift nearly parallel to the seam changes very little of the distance across it. That makes the seam a weak check on the landmark's movement along it. These selected challenges show how a result can reverse under different conditions. They do not estimate how often the problem occurs in service.

## Limits and verification

The engines share layouts and gripper software. We report them separately. In 45 main Godot Physics jobs, the simulated block center dipped below the tabletop during a scored attempt under at least one method. Jolt had none. All jobs stayed in the main analysis. Each of the three methods shown completed one of the 45 flagged jobs, so excluding them leaves the pickup differences unchanged. No physical arm, hardware safety, or production throughput was tested.

Run `python3 verify.py` with Python 3.9 or later in this directory. The [checker](verify.py) recalculates pickup changes, extreme-error reductions, modeled rates, and angle totals from [aggregate evidence](evidence.json). It checks the ordering of the reported uncertainty bounds. Reproducing the intervals or physics runs would require data beyond this public package.

[Related study on visual estimates and controller size](https://github.com/H-Brian/rumi-research/tree/main/studies/efficient-recovery)
