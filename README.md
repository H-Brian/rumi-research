# Rumi Robotics Research

[Rumi Robotics](https://rumirobotics.com/) is an independent research lab led by [H. Brian](https://github.com/H-Brian). We turn ideas from mathematics, computer science and engineering into software for affordable robots. Our evidence comes from simulations, controlled software tests and public recordings. We have yet to run our own hardware trials.

**[Robotics research, explained](FIELD_GUIDE.md)** Explore twelve open questions and the studies behind them, from how a robot finds its way to how people react when it gives bad advice. [Open the illustrated field guide](https://rumirobotics.com/field-guide/).

**[What can the same arm do with better software?](AGENDA.md#research-program)** We study how robots learn from fewer examples, move under imperfect conditions, recover after a miss and check their work. We compare each idea with something a builder could try today.

**[Next sprint · Which four pickups should we demonstrate?](AGENDA.md#four-more-demonstrations)** Compare ways to choose practice examples when an arm must locate the cube on camera. Keep the training budget fixed and score unassisted lifts. [Try the primer exercise](https://rumirobotics.com/primer/#borrowed-ideas) · [Read the papers behind the plan](READING.md).

- **Learning.** [When does keeping a correction help?](https://rumirobotics.com/pickup-handoffs/)
- **Control.** [Predict a moving target or take another look?](AGENDA.md#predict-or-look-again)
- **Recovery.** [When is a retry worth the time?](AGENDA.md#retry-or-reset)
- **Verification.** [Rumi Judge](AGENDA.md#rumi-judge) studies how to tell whether an attempt succeeded. [Try three placements](https://rumirobotics.com/primer/#did-it-work).

**[Is a second camera worth it?](AGENDA.md#minimum-evidence)** We look for failures a robot counts as successes, then test the least expensive way to catch them. Our SO-101 pilot compares waiting for a clearer view with checking another angle. [Try the illustrated ring example](https://rumirobotics.com/primer/#minimum-evidence).

**[Can a robot learn to fool its own judge?](AGENDA.md#testing-robot-rewards)** Our simulation tests whether practice earns more points while leaving fewer cubes in the right place. [Try three scoring rules](https://rumirobotics.com/primer/#reward-lab).

**[Replay the Coffee camera checks](studies/coffee-replay/)** Recount 96 simulated attempts offline, then try a case where the pod moves just after the last image. The camera approves an empty machine.

**[Can a closed lid fool a robot?](https://rumirobotics.com/coffee-lid/)** In 11 simulated layouts, measuring lid tilt after a one-second wait caught all 11 obstructed lids. Moving the gripper away for six seconds gave the same calls. With the lid shut, the filtered camera points were identical with and without a pod. [Code and results](studies/coffee-lid/)

**[Can a robot act on an old picture?](https://rumirobotics.com/clock-check/)** In 50 simulated insertions, a moving target and a 200 ms delay cut successful placements from 34 to 11. Estimating where the target would be recovered 22 placements, with higher peak acceleration. These are model results. No physical placements were tested. [Reproduce on CPU](studies/observation-age/) · [Research direction](AGENDA.md#verifying-generated-routines)

**[Can a camera tell when a part will fit?](studies/camera-clearance/)** With a simulated camera tilted up half a degree, two reference marks avoided 44 jams that a fixed line allowed. They also skipped six useful pushes. The test set aside 15 exact fits where MuJoCo and Bullet disagreed. [Try the replay](https://rumirobotics.com/research/briefs/camera-clearance/replay/).

**[Does a robot lift straighter when it knows the weight?](studies/b601-controller/)** In 144 simulated moves, changing when the arm compensated for a load reduced sideways drift on all 36 matched lifts. When the estimate was 20% low, the change helped on only 5 of 12 descents. [Explore the results](https://rumirobotics.com/research/briefs/b601-controller/) · [Check the numbers](studies/b601-controller/recount.py)

**[Can we trust robot code written by AI?](https://rumirobotics.com/research/agentic-robotics/)** Imagine a gripper that opens over a shelf. The program reports success. A moment later the cube falls. Our [proposed agentic robotics study](programs/agentic-robotics/) asks whether a fix still works on unfamiliar starting positions. We plan to compare the original code, a revision and a hand-written routine, then check independently whether the cube stayed on the shelf.

[**Start the workshop**](https://rumirobotics.com/workshop/) · [Five selected studies](https://rumirobotics.com/research/highlights/) · [Run a check](REPLICATE.md) · [Lab Journal](https://rumirobotics.com/library/)

[![MuJoCo replay of a cube that catches on the rim after release](studies/scara-insertion/lower.gif)](https://rumirobotics.com/research/briefs/scara-insertion/)

*MuJoCo replay. A 40 mm cube meets a 44 mm opening. The arm aims 3 mm off center. [Change the release strategy](https://rumirobotics.com/research/briefs/scara-insertion/) or [render the recorded cases](studies/scara-insertion/REPLAY.md).*

**[Do five simulators agree?](https://rumirobotics.com/research/cross-simulator/)** Every arm lifted and carried the cube in every case. The five implementations disagreed on 67 of 128 final placements. With a clean position reading all five placed 7/7. A 3 mm sensor bias dropped four to 2/7. [Inspect the matched trials](https://rumirobotics.com/research/cross-simulator/#compare) · [Reproduce the comparison](studies/arm-transfer/)

**[Can AI identify robot events?](studies/gam-robot-timing/)** On 12 authored MuJoCo clips, every one of 22 absent-event queries triggered GAM under four sampling/resolution settings; RGB triggered 2. No configuration cleared the frozen gate. A local positive benchmark subset ran successfully, but it did not test absent events. [Recount and protocol](studies/gam-robot-timing/). No physical validation.

**[Does a second gripper marker catch more falls?](studies/two-gripper-markers/)** On fresh simulations with one marker briefly covered and a small distractor, the backup raised in-flight detections from 0/32 to 32/32 per engine. Neither method flagged a retained load. Both already caught 32/32 with a clear view. With two similar orange objects, the guarded rule returned unknown in all 64 cases per engine. Timing errors remain. No physical trials.

**[Can a gripper marker distinguish a fall from lowering?](studies/gripper-drop-timing/)** A causal relative-motion rule caught 20/24 falls and triggered on 0/24 negatives in each of two Godot physics backends (96 scored episodes, matched seeds). The preset episode gate passed; the same four marker/distractor cases were missed, and exact interval matching was worse than acceleration. Research-only, stylized camera projections and support jaws; no physical validation.

## Cross-simulator evidence matrix

| Experiment | MuJoCo | Bullet | Jolt | PhysX | Drake | Hardware |
|---|---:|---:|---:|---:|---:|---:|
| [Passive insertion](studies/passive-insertion/) | 128 | 128 | 128 | — | — | — |
| [Two-finger grasp](studies/contact-grasp-insertion/) | 128 | 128 | 128 | — | — | — |
| [Articulated arm](studies/arm-transfer/) | 128 | 128 | 128 | 128 | 128 | — |
| [Known correction](https://rumirobotics.com/research/cross-simulator/#repair) | 48 | 48 | 48 | 48 | 48 | — |
| [Feedback and stress tests](https://rumirobotics.com/research/cross-simulator/#feedback) | 168 | 168 | 168 | 168 | 168 | — |
| [Rotation follow-up](studies/arm-transfer/extra.csv) | 32 | 32 | 32 | 32 | 32 | — |
| [Shoulder play follow-up](studies/arm-transfer/followup.py) | 42 | 42 | 42 | 42 | 42 | — |
| [Camera clearance and follow-on push](studies/camera-clearance/) | 1,524 | 1,524 | — | — | — | — |

Cells count scored rows. Dashes mark untested combinations. Paired tests include both settings and reuse some baselines. The earlier studies used Jolt through Godot. The arm study uses native Jolt and runs PhysX through SAPIEN. Each of the five arm configurations passed eight controls.

The [camera study](studies/camera-clearance/) used 381 poses at two openings and two time steps per engine. Only the push was rerun in Bullet. At the taller opening all 107 successful hand placements cleared the roof, but only 32 stayed in the lane and settled in all four settings.

## Five questions you can test

| Question and demonstration | What we observed | Evidence and code |
|---|---|---|
| [Can an arm look lined up and miss?](https://rumirobotics.com/workshop/#compare) | All 16 lowered attempts with a tight opening and 3 mm offset passed the approach check. None finished. | [MuJoCo simulation](studies/scara-insertion/) |
| [Can video length give away the result?](https://rumirobotics.com/workshop/#shortcut) | Duration alone matched 463 of 495 human verdicts on two tasks. This shows a possible shortcut. | [Public SO-101 recordings](studies/robot-judge-audit/) |
| [What if one image goes missing?](https://rumirobotics.com/workshop/#frames) | A forced drop mispaired 9 of 40 commands. A separate public metadata screen found no matching pattern in 6,681 boundaries. | [Controlled reproduction](https://github.com/H-Brian/nightbench/tree/main/experiments/video_boundary) |
| [Does an open gripper mean success?](https://rumirobotics.com/workshop/#finish) | Checking for open fingers approved 83 of 103 failed shelf attempts. Position and release checks cut that to 19. | [Simulation](studies/completion-audit/physics/) |
| [Do simulators agree?](https://rumirobotics.com/research/briefs/contact-grasp-insertion/#compare) | Changing physics rate reversed which release method scored higher in Bullet. | [Three-engine comparison](studies/contact-grasp-insertion/) |

## Run a test in two minutes

From a checkout with Python 3, compare a height-only test with a rule that also checks distance. These commands read saved results and need no dependencies.

```sh
python workshops/robot-success/audit.py
python workshops/robot-success/audit.py --height 65 --radius 30
```

One cube landed at floor height but 42 mm off target. Which test caught it? [Try stricter rules in the workshop](workshops/robot-success/) or [share an independent result](REPLICATE.md).

## What we want to help builders decide

- **What should my robot learn from?** Check demonstrations and recording integrity; investigate data selection and corrective examples at matched budgets.
- **Why did it fail?** Compare competing explanations through measured, reproducible software tests and simulation.
- **Did it improve?** Count the failures a [code change](programs/agentic-robotics/) fixes and the successes it breaks on the same starts. [Adaptive test selection](studies/test-selection/) did not beat simple controls on the primary five-simulator replay; a four-simulator sensitivity check was promising. Recovery coverage and continuous policy regression testing remain research directions, not shipped features. [Research agenda](AGENDA.md) · [Reading notes](READING.md).

## Explore the lab

- [Study index and earlier results](STUDIES.md) and [plain-English research briefs](briefs/)
- [Research agenda](AGENDA.md) and [reproduction guide](START_HERE.md)
- [Nightbench](https://github.com/H-Brian/nightbench) for checking robot demonstrations before training
- [H. Brian](https://github.com/H-Brian) and [Rumi Robotics](https://rumirobotics.com/)
