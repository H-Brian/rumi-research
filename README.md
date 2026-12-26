# Rumi Robotics Research

We test the recordings that train affordable robots and the rules that decide whether a task succeeded. We use public data, controlled software tests and simulation. We have yet to run our own physical trials.

[**Start the workshop**](https://rumirobotics.com/workshop/) · [Five selected studies](https://rumirobotics.com/research/highlights/) · [Run a check](REPLICATE.md) · [Lab Journal](https://rumirobotics.com/library/)

[![MuJoCo replay of a cube that catches on the rim after release](studies/scara-insertion/lower.gif)](https://rumirobotics.com/research/briefs/scara-insertion/)

*MuJoCo replay. A 40 mm cube meets a 44 mm opening. The arm aims 3 mm off center. [Change the release strategy](https://rumirobotics.com/research/briefs/scara-insertion/) or [render the recorded cases](studies/scara-insertion/REPLAY.md).*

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

## Explore the lab

- [Study index and earlier results](STUDIES.md) and [plain-English research briefs](briefs/)
- [Research agenda](AGENDA.md) and [reproduction guide](START_HERE.md)
- [Nightbench](https://github.com/H-Brian/nightbench) for checking robot demonstrations before training
- [H. Brian](https://github.com/H-Brian) and [Rumi Robotics](https://rumirobotics.com/)
