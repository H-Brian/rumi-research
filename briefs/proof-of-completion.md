# Every command worked. Did the robot finish the job?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**A robot can follow every instruction and leave a box empty. In one simulation archive, 1,217 of 1,578 attempts with all commands marked successful still failed the task.**

*Simulator logs, scripted cases, and staged images*

Imagine a packing station. An arm moves over a box, opens its gripper, and reports that the command worked. The part bounces out. Should the next machine seal the box?

A signal that the gripper opened is useful for diagnosing a stuck gripper. To decide whether to seal the box, you need evidence that the part stayed inside. We looked at how often those two kinds of success come apart in simulated tasks and what extra information can help a program tell the difference.

## Check the outcome separately

The EmbodiedBench team records both command status and task outcome. We recounted 1,767 published simulated attempts. Among the 1,578 in which every command had a positive status, **1,217 still failed the task**. These two labels answer different questions, and the benchmark already distinguishes them.

## Give the test a convincing near miss

We scripted 500 pairs of examples. In each pair one cube rested at the goal. The other was still held 5 millimeters up at the same horizontal position. A classifier given only horizontal distance assigned identical scores in all 500 pairs. Moving the pass threshold could never separate them.

With height and lift information, a classifier trained on difficult cases accepted 433 of 500 correct placements. It also approved 3 of 500 held cubes and 42 of 500 placements just outside the edge.

## Count the times you can’t tell

We staged 680 images in MuJoCo to test whether a puck reached a fixed spot on a table. We moved cameras, shifted reference markers, and sometimes supplied old pictures. We compared a check calibrated once with one that also checked the markers and timing.

| Check | Incorrect approvals out of 400 | Correct approvals out of 280 | Unresolved out of 680 |
|---|---:|---:|---:|
| Initial calibration | 85 | 169 | 46 |
| Extra reference and timing checks | 43 | 99 | 246 |

The extra checks cut wrong approvals by 42. They also left **200 more scenes unresolved**. If every uncertain case pauses the next machine, that trade-off matters. A builder needs to know how often someone would have to intervene as well as how often an empty box might get through.

Even a perfect overhead position measurement would leave a question open. Is the object resting on the surface or still in the gripper?

## What builders can do

Write down what counts as finished. For a placement, check release, location, and whether the object stays put. Include a held object and a near miss in the test. If the camera loses sight of the object, keep an explicit “unknown” outcome.

## Where the evidence ends

The log count, scripted pairs, and staged images are separate tests. The staged images used imposed positions with no moving robot. These deliberately difficult examples cannot establish failure rates or safety on physical arms.

## Studies and sources

- [EmbodiedBench command and task status](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/robot_agent_verification/command_status)
- [Paired examples of held and placed cubes](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/success_judge)
- [Camera references and missing evidence](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/robot_agent_verification/observation_contract)

[Read on the website](https://rumirobotics.com/research/briefs/proof-of-completion/) · [All research briefs](README.md)
