# Four evenly spaced examples matched a plan that first looked for failures

In a camera-guided SO-101 simulation, four evenly spaced demonstrations and four chosen after probing for misses each produced **944 lifts in 960 starts**. The extra probes doubled the simulated motion time needed to collect the four additions. Four random additions gave 901 lifts.

**Start with even spacing for this task.** The failure-guided method fixed four of the checklist’s misses but lost four of its successes. At a 98.3% success rate, this task left little room for a better plan to distinguish itself. A harder task or a different teacher could change the answer.

## The 8 + 4 camera test

| Additions after eight examples | Extra motions | Simulated motion time | Successful lifts / 960 | Held for 0.2 s / 960 |
|---|---:|---:|---:|---:|
| None | 0 | 0.00 s | 871 (90.7%) | 866 |
| Four random | 4 | 18.08 s | 901 (93.9%) | 898 |
| Four evenly spaced | 4 | 18.08 s | 944 (98.3%) | 942 |
| Four to fill gaps | 4 | 18.08 s | 943 (98.2%) | 941 |
| Four after probing for misses | 8 | 36.16 s | 944 (98.3%) | 942 |
| Eight evenly spaced | 8 | 36.16 s | 944 (98.3%) | 942 |

**Does targeting misses help?** Compared with four evenly spaced additions, the failure-guided plan had a net advantage of 0.00 percentage points (95% interval −0.625 to +0.521). Across 24 starter sets, it won three, tied 19, and lost two. Against filling gaps without probes, the difference was +0.10 percentage points (95% interval −0.21 to +0.42). Against eight evenly spaced additions with the same motion budget, it was 0.00 percentage points (95% interval −0.42 to +0.52). Four evenly spaced additions beat four random additions by 4.48 percentage points (95% interval +2.92 to +6.35).

The original student missed 37 of 96 probes. We requested demonstrations at 36 of those missed starts. The teacher missed 9 of its 591 distinct attempts. Median camera error was 0.69 mm, with detections on all 960 test placements.

### What if the camera calibration shifts?

On the first eight test positions per group, we added a fixed horizontal offset of two pixels to the estimated location only during deployment. That amounts to 10.625 mm in this setup. With four evenly spaced additions, **187 of 192** lifts worked under the original calibration and **157 of 192** worked with the offset. All 30 changes were losses. The estimated change was −15.625 percentage points (95% interval −20.83 to −10.42). The unshifted runs reproduced the original run lengths on all 192 starts.

That finding gives a practical reason to check camera alignment before collecting more examples. The shift was deliberately imposed. Its size here tells us nothing about how often real cameras drift.

## What changed from the earlier experiment?

The [original Nightbench Next experiment](https://github.com/H-Brian/nightbench/tree/78653514212b7d66b42ad4a8415e18068451cf63/experiments/so101-next) gave its controller the cube's position. Here the student sees one 128 × 128 RGB image rendered at the start. It finds the center of the red pixels and maps them through the overhead camera calibration. The same detector reads training and test images. Local quadratic regression learns joint commands as a function of estimated distance and uses the estimated bearing to rotate the base. Once motion begins the controller receives no further pictures.

We kept the original 24 groups of eight starting placements. The student learned from a simulated teacher fitted to [John Sutor’s 50 public simulated demonstrations](https://huggingface.co/datasets/johnsutor/MuJoCoPickLift-Black-Arm/tree/cec436ea9b8d585769331aeb5d25ff062767164b). The teacher can access the cube’s coordinates. Placement planning uses measured distances in the original bank of possible starts. These are advantages worth remembering when comparing the setup with a physical arm.

Every policy in a group encountered the same 40 new test starts. We included the entire test range. A successful lift requires a pinch verified by the simulator and a height gain above 5 cm at the same step. We also checked for ten consecutive qualifying steps (0.2 s). Shared teaching attempts were simulated once and charged to each plan that used them. All attempts counted, including failed teaching motions.

### How we spent the budget

- **Random** uses the next four eligible simulator resets from the original pool. They tend to land near the middle of the range.
- **Even spacing** aims at 16.0, 23.8, 31.7, and 39.5 cm. The eight-addition version spreads eight targets over the same interval.
- **Fill gaps** chooses the distance farthest from existing and already planned distances on a 1 mm grid. Each target is matched to the nearest unused placement in the group.
- **Failure first** runs the original student once at each of the four evenly spaced positions. It requests demonstrations at up to two failed starts in near-to-far order, then fills gaps. The dedicated probes stay separate from the final test. Each demonstration and each probe occupies 226 × 0.02 seconds of simulated motion. If failure logs already exist, the cost of collecting them may be sunk.

The last approach adapts [Ankile et al., Mulligan, §3.1](https://mulligan.page/assets/paper.pdf#page=5). Their work also studies human intervention, later learning rounds, and a value model. We tested the public sampling idea on one easy task with a single round and a distance-only coverage rule. The findings here apply to that narrow adaptation.

## How to check this result

The [plan](PLAN.md) records the main comparison. The [stress check](SENSITIVITY.md) was added separately. The intervals resample 24 whole matched starter groups with replacement 20,000 times. Each group includes its eight starting examples, the fitted controllers, and 40 shared tests. Comparisons beyond the main one are exploratory, without multiplicity adjustment. The groups share a teacher, renderer, task, and physics engine. The 5,760 policy evaluations cover 960 different placements. We checked for exact position overlap with the placement bank and found none. A separate replay with freshly downloaded inputs reproduced all 240 outcomes in the first group.

[trials.csv](trials.csv) contains the longest qualifying run in steps for each method at each start, together with the initial camera localization error in millimeters. A zero means the attempt missed. [collection.json](collection.json) records each starter list, four probe pairs (seed, longest run), the additions per method, and all teacher run lengths by seed. [stress.csv](stress.csv) stores the paired runs for the bias check. [summary.json](summary.json) reports the counts, changes in percentage points, intervals, and wins or losses by group.

### Audit the stored evidence

Run these commands inside this directory. The audit only requires Python and NumPy.

```sh
sha256sum -c PLAN.sha256
sha256sum -c SHA256SUMS
python score.py
```

### Rerun the simulations

Use a clean copy because a complete rerun writes new trial logs. We used Linux x86-64, Python 3.12.16, an Intel Xeon Platinum 8573C CPU, and EGL rendering. The simulation requires an OpenGL context. Rendering and contact dynamics can vary across systems. [fetch.py](fetch.py) verifies the original data, placement bank, and two source files from the pinned repositories before use. No hardware connection is needed.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export MUJOCO_GL=egl PYOPENGL_PLATFORM=egl
python fetch.py
python run.py --jobs 4
python stress.py
python check_positions.py
python score.py > new-summary.json
python -m unittest -v test_study
diff -u summary.json new-summary.json
```

An implementation check caught a mismatch in how a draft calculated later coverage targets. The run stopped at the placement assertion. The corrected implementation uses the requested target for subsequent spacing, matching the original planner. All 24 groups passed the check before the complete run.

### Where this can break

One red cube on gray, a known fixed camera, a smooth teacher from the same model family, and a repeatable reset make this a favorable case. The visual front end is a color rule. The learner fits motor commands using the detected position. A cluttered scene, an occlusion, camera movement, or inconsistent human demonstrations could change the comparison. A physical test would need to count resets, annotation, and operator attention in addition to motion time. This study supplies no direct hardware evidence.
