# Does every command have the right picture?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**A wrist video opened normally but failed on 2,498 later requests. A harder problem to catch is a picture that loads perfectly and belongs to a different command.**

*Published recordings and controlled faults*

To teach a robot to pick up a pen, you pair the wrist camera’s view just before the gripper closes with the command to close. Shift the video forward and that command might appear next to a picture of the pen already in the gripper. Both records are genuine. Together they give a misleading lesson about when to close.

If the robot struggles, it’s tempting to collect more examples or try a larger model. Checking the pictures first can reveal a problem you’d carry into the next training run.

## The file opens, but later images fail

We tested six selected episodes from arash2060’s public SO-101 generalist release. The left-wrist video opened at the start. At the times requested for episodes 270 through 273, **two readers failed on the same 2,498 requests**. Both read all 911 requests in the next two episodes.

The table camera switched files at episode 270. The wrist camera switched at 274. Checking one camera’s file boundary would have missed the other. The four affected episodes were still in the two training lists we checked.

## The count is right, but the pictures have shifted

In a separate test we numbered the pictures in synthetic recordings so we could see exactly what LeRobot 0.7.1 returned.

| What we changed | Wrong pictures out of 40 commands |
|---|---:|
| Removed picture 6 | 34 |
| Removed picture 6 and repeated picture 30 | 24 |
| Paused the command and picture together | 0 |

Repeating a picture restored the count. Nightbench flagged the repetition in both the damaged file and the legitimate pause. A warning gives you a place to look.

## A merge can return a convincing wrong answer

We deliberately combined 12 public attempts whose videos used different units for measuring time. Of 2,668 command rows, 2,426 raised read errors and 241 matched the inputs. At command 2,250, the reader quietly returned both pictures from command 256.

Skipping every row with a read error would still have kept that mismatch. Keeping the videos in separate files preserved all 2,668 pairs in the same test. **Checking a merge against its original files can catch mistakes that a successful read hides.**

## What builders can do

Check each camera at the times your training code requests, especially around file changes. After a merge, compare the results with the original inputs. Investigate repeated frames before discarding a demonstration.

## Where the evidence ends

Only the wrist-camera read failures were observed in the published files as supplied. We introduced the missing pictures and constructed the mixed-clock merge. We did not run the publisher’s custom training reader or measure how often these problems occur.

## Studies and sources

- [Wrist-camera rows and source revision](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/camera_reads)
- [Eight controlled recordings](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/inspect_comparison)
- [Mixed-clock merge and controls](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/merge_intervals)

[Read on the website](https://rumirobotics.com/research/briefs/matching-pictures/) · [All research briefs](README.md)
