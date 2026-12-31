# How does a robot know when to let go?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**A simulated arm carried a cube 83 times but never completed a placement. Giving the model recent joint readings helped more than adding a camera tracker.**

*Simulation with controlled timing changes*

Picture a gripper a few centimeters above a tray. Is it lowering the cube into place or lifting it back out? The arm can pass through the same position in both directions. Looking at where its joints were a moment ago gives the robot a clue that a single reading leaves out.

If the arm reaches the tray but hangs on to the cube, is the problem what it can see or when it thinks it should act?

In our eight-second simulation, success required lifting the cube, carrying it to the target, and leaving it in place with the gripper open for the final 0.3 seconds.

## Does fixing the recording fix the robot?

We deliberately shifted the commands in the training recordings. The robot still executed its predictions on time. The first model could see how much time had passed in the task.

| Timing in the training examples | Placements before repair | After repair |
|---|---:|---:|
| 100 milliseconds late | 95/96 | 96/96 |
| Different offsets across recordings | 70/96 | 96/96 |
| 240 milliseconds late, follow-up | 17/96 | 96/96 |

**Our main test missed its target.** At 100 milliseconds, there was just one failure to fix. The larger effects came from other conditions. They do not justify automatically editing recordings.

## Take away the clock

Without elapsed time, the model trained on clean examples carried the cube 83 times in 96 attempts and never completed a placement. We trained separate versions with other ways to tell how far the task had progressed. All had current joint angles, the cube’s starting coordinates, and the requested turn.

| Extra information | First 96 starts | 96 new starts |
|---|---:|---:|
| None | 0 | 0 |
| Camera tracking the cube | 0 | 0 |
| Recent joint movement | 81 | 90 |
| Recent movement and camera | 78 | 88 |
| Elapsed time | 95 | 94 |

Recent motion helped on both sets. Adding a camera tracker brought no improvement here. The combined model missed our planned minimum of 80 placements on the first set. The better second result did not change that decision.

## The same delay can have a different cost

In an exploratory check, the movement-only model trained with a 100-millisecond delay completed zero of 96 placements. Correcting the examples raised that to 82. The model with a clock had already completed 95 before repair.

## What to try before buying another camera

The arm already recorded its joint angles. Giving the model a short history of those readings costs no extra camera hardware. We’d try that first, then pause the reach midway to see whether the model can adapt when the eight-second schedule changes.

## What builders can do

Count lifts, carries, and releases separately. If the arm carries the cube but never lets go, inspect the moments before release. Keep the original recordings and compare any timing repair on a copy.

## Where the evidence ends

We injected timing errors into simulations. The models knew the initial cube position, and recent motion could itself reveal elapsed time. The camera used a simple color tracker. We did no hardware trials or tests at different task speeds.

## Studies and sources

- [Timing repair and the original stopping rule](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/act_place)
- [Movement history, camera tracking and fresh starts](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/act_place/feedback)

[Read on the website](https://rumirobotics.com/research/briefs/timing-a-grasp/) · [All research briefs](README.md)
