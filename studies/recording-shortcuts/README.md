# Would a robot judge learn the recording schedule?

**Rumi Robotics · 31 December 2026 · Offline study of published SO-101 attempts**

A judge saw only how long a recording lasted. It had no images, joint positions, actions, or task names. On 2,047 ArmnetBench attempts, its balanced accuracy was **87.6%** when it learned the timing rule from other ArmnetBench policies. It fell to **53.5%** when it learned from a second collection of SO-101 coffee attempts. We held the test recordings and number of training examples fixed.

For anyone evaluating an automated judge, add a recording-length control and test the same system on separately collected attempts. A strong score inside one collection can depend on timing information that disappears elsewhere. Duration becomes available only after the attempt has ended, so this rule cannot tell a robot when to stop.

## What changed with the training source?

Each training sample contained 24 successes and 24 failures. The rule predicts success when the duration is at or below the midpoint of the two class medians. Each cell pools 200 draws per test fold. Balanced accuracy averages the fraction of successes accepted and the fraction of failures rejected. A constant answer scores 50%.

| Fixed test recordings | Trained on ArmnetBench | Trained on coffee |
|---|---:|---:|
| ArmnetBench, 2,047 attempts | **87.61%** | 53.46% |
| Coffee, 180 attempts | 50.62% | **63.08%** |

On ArmnetBench, each of seven policy families formed one test fold. On coffee, each of 15 complete runs including retries formed one test fold. Same-source training draws used the other folds only. Cross-source training draws used the other dataset. Draws were without replacement within each class, with reuse between draws. The same target rows appear repeatedly, so 200 draws measure training-sample sensitivity and do not multiply the size of the test set. We pooled confusion counts across all draws, with no majority vote.

## Does the score survive a different mix of sessions?

We also trained the same rule on **all** available examples outside each fold of its own dataset. This version accepted 111 of 1,532 failures on ArmnetBench and 13 of 31 coffee failures. Cutoffs ranged from 17.35 to 18.00 seconds for ArmnetBench and 6.65 to 7.28 seconds for coffee. To change only the mix at evaluation time we froze those out-of-fold predictions and resampled entire recording sessions 5,000 times with replacement.

| Test set | Balanced accuracy | Middle 90% of resampled scores |
|---|---:|---:|
| ArmnetBench | 87.93% | 86.77%–89.06% |
| Coffee | 63.26% | 55.14%–71.13% |

ArmnetBench resampling retained the number of sessions per task and policy across 56 combinations. Of those, 23 had just one session and could never change. For coffee we drew 15 whole runs with replacement. These are descriptive sensitivity ranges conditional on the released sessions and frozen predictions. We did not generate fresh scenes, refit per replay, or estimate real-world confidence intervals.

## How far the result goes

The exercise adapts the shortcut, sample sensitivity, and data-source questions from [Jiang et al.](https://arxiv.org/abs/2606.04233v1) to **outcome classification**. It extends [our previous duration audit](../robot-judge-audit/) with a simple threshold and a second dataset. It does not replicate the paper's manipulation-policy experiments or establish creeping overfitting. Training collections differ in task, endpoint rules, labels, camera timing, operator choices, and duration distribution. Which factor drives the drop remains open. ArmnetBench documents trimming some successful episodes. Natural completion times and time limits can also carry information.

These are publisher labels on physical recordings from other groups. Rumi did no new hardware runs or independent relabeling. No deployed judge was evaluated. For a cleaner test, collect the same task and policies under two recording protocols, retain complete footage, and score several fixed observation windows with the outcome labels hidden.

## Reproduce

We used the public results from [ArmnetBench](../robot-judge-audit/README.md) and [the SO-101 coffee study](../coffee-outcome-review/README.md) at [this Rumi commit](https://github.com/H-Brian/rumi-research/tree/253eaa9dc8a7a0debbf31aa7ce3e4b6f76d85118/studies). Source links, licensing, and label provenance are documented there. We used the eight-task successful/failure subset for ArmnetBench, excluding teleoperation and suboptimal episodes. Coffee uses 149 successes and 31 failures, excluding four unstable outcomes. We converted ArmnetBench duration in seconds and coffee frame counts at 30 Hz to a common integer clock. No prior model predictions were used. This is exploratory work on data whose earlier results were known.

Run with the Python standard library from this folder. Tested on CPython 3.12.16, CPU only.

```sh
python3 -B probes.py
python3 -B -m unittest -v test_probes
```

The first command reads the two sibling studies and checks both file digests. For a standalone copy, use `python3 -B probes.py --online` to read the same pinned files from GitHub. Tests can also recount the saved results offline without those studies. [Results](results.json) include seed, fold cutoffs, and percentiles. [ArmnetBench rows](armnet.csv) and [coffee rows](coffee.csv) include source episode IDs, binary labels, the full-training held-out prediction, and the number of positive predictions out of 200 for each training source.
