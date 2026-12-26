# Did the robot really succeed?

A 60-minute Rumi Robotics workshop for builders. Use a browser or open the offline kit before a meetup. Participants need no robot or account. Votes stay on individual devices.

[Start the blind vote](https://rumirobotics.com/workshop/) · [Instructor guide and answer key](https://rumirobotics.com/workshop/instructor.html) · [Offline kit](https://rumirobotics.com/workshop/Rumi-Workshop.zip) · [Slides](https://rumirobotics.com/workshop/Rumi-Workshop.pdf) · [PowerPoint with notes](https://rumirobotics.com/workshop/Rumi-Workshop.pptx)

| Minutes | Activity | Evidence |
|---|---|---|
| 0–5 | [Vote before the reveal](https://rumirobotics.com/workshop/#vote) | MuJoCo replay |
| 5–15 | [Decide when a block is on a shelf](https://rumirobotics.com/workshop/#finish) | 160 simulated attempts |
| 15–25 | [Predict the accuracy of a duration-only judge](https://rumirobotics.com/workshop/#shortcut) | 495 public ArmnetBench recordings |
| 25–35 | [Find the first wrong image](https://rumirobotics.com/workshop/#frames) | Controlled recording error |
| 35–45 | [Change the clearance and physics rate](https://rumirobotics.com/workshop/#compare) | 128 arm trials plus 48 additional correction settings |
| 45–55 | [Build a completion rule](https://rumirobotics.com/workshop/#rule) | Saved endpoint data |
| 55–60 | [Save a checklist](https://rumirobotics.com/workshop/#debrief) | A test to try on your next recording |

## Optional Python lab

From this folder, use Python 3 with no extra dependencies.

```sh
python audit.py
python audit.py --height 65 --radius 30
python audit.py --height 65 --radius 10
```

First try height alone. Find the failed trial that reached the floor. Add a distance limit and look for good placements that the stricter limit rejects. The reference also uses height and distance, so matching every label on these examples cannot independently validate a stopping rule.

The CSVs are identical to the [published arm study](../../studies/scara-insertion/). The 16 zero corrections repeat baseline settings. [Render the clips](../../studies/scara-insertion/REPLAY.md) or [report a replication](../../REPLICATE.md).
