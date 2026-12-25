# Did the robot ignore you, or was it still slowing down?

*Rumi Robotics · December 25, 2026 · Learned controller in simulation*

We asked a moving robot arm to switch targets. In all 192 immediate switches, the fingertip moved farther from the new target for the first 20 milliseconds. The software had already switched every command.

## Why the first movement matters

Imagine watching a robot reach toward red. You ask for blue, and the next picture shows it even closer to red. Should you collect better training examples? Should you look for old commands waiting in the software? The arm may simply need time to slow down.

We trained a small neural network to control a simulated two-joint arm. It knew both target locations, its joint angles and speeds, and which color we wanted. We gave it two fixed choices, “reach red” and “reach blue.” We tested 32 layouts in both directions with three versions of the network trained from different starting weights.

## One command, two starting speeds

When the software switched immediately, the fingertip moved a median 2.43 mm farther from the new target in 20 milliseconds. We copied each arm at the instant of the change, set its joint speeds to zero and replayed the very same motor command. All 192 copies moved toward the new target, by a median 3.24 mm.

The moving arm also turned back. After 160 milliseconds it was closer to the new target in every case. We checked each case by asking for the original color from exactly the same position and speed. Changing the color made a measurable difference every time.

## When old commands really did get through

We ran each reach twice. In one run we changed the target just before LeRobot accepted the next batch of movements. In the other we changed it just after. No movement took place between those two points. The later change let eight old commands through, consuming 160 milliseconds.

We counted a reach once the fingertip stayed within 15 mm for three readings in a row. The table shows how many reaches met two different deadlines after the request changed.

| Old commands | By 640 ms | By 960 ms |
|---|---:|---:|
| None | 192/192 | 192/192 |
| Eight | 166/192 | 192/192 |

![Distance to the new target in the first example](../studies/learned-redirection/distance.svg)

*In the first simulation, the fingertip was 90 mm from the new target after 160 ms with immediate replacement and 185 mm away with eight old commands.*

## What the deadlines tell us

The extra commands cost a median 180 milliseconds to reach the new target. At the shorter deadline, 26 reaches missed in the later runs. Those misses came from 11 of the 32 layouts. All caught up by the longer deadline.

We had decided to pursue timing further only if the difference was at least 15 percentage points in each training run. The gaps were 15.6, 7.8 and 17.2 points. The second run fell short.

## What this leaves open

We also trained three networks using only examples that requested the nearer target. Their first fresh predictions still helped in every pair. We did not reproduce a model ignoring the correction.

The targets were deliberately placed to make the arm reverse. We used exact coordinates and simulated motion. A physical arm that has to find objects in camera images and interpret ordinary speech could behave differently.

## What builders can do

Record when you changed the instruction, when the software accepted each prediction, which command actually ran and how fast the joints were moving. Check several samples before deciding to retrain.

[Study and code](../studies/learned-redirection/) · [All pairs](../studies/learned-redirection/pairs.csv) · [Earlier scripted test](instruction-changes.md) · [All briefs](README.md)
