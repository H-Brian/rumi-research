# Can a gripper learn from a miss?

**Rumi Adaptive Grasp · December 31, 2026 · Simulation only**

A robot gets two chances to lift a block. If it nudges the block on the first reach, can it choose a better second move? We built a controller that plans for a possible retry and uses measurements from the first grasp. We trained it in Jolt and ran it unchanged in Godot Physics.

**The gains were small, and the harder test changed the winner.** The controller missed the targets for completions and resets in both engines. We are holding the proposed hardware comparison. No physical jobs have run.

[Explore all eight methods](https://rumirobotics.com/research/adaptive-grasp/) · [Study plan](PLAN.md) · [Primary outcomes](outcomes.csv) · [Stress outcomes](stress.csv) · [SO-101 proposal](PILOT.md)

## What changed on 512 matched starts?

Every method could try twice without resetting the block. We compared the controller with the strongest of five baselines in each engine. The two variations on the controller help explain the result and were excluded from baseline selection.

| Primary test | Jolt | Godot Physics |
|---|---:|---:|
| Best baseline | Fixed pair | Geometric rule |
| Baseline first lifts + rescues | 459 + 30 = 489 | 366 + 51 = 417 |
| Adaptive first lifts + rescues | 461 + 31 = 492 | 364 + 60 = 424 |
| Completed by adaptive alone / baseline alone | 5 / 2 | 14 / 7 |
| Completion gain in percentage points | +0.59 | +1.37 |
| Descriptive paired 95% interval in points | −0.39 to +1.56 | −0.39 to +3.13 |
| Final resets, baseline → adaptive | 23 → 20 (13.0% fewer) | 95 → 88 (7.4% fewer) |
| Modeled lifts per hour, baseline → adaptive | 619.8 → 629.3 | 422.5 → 435.0 |

The target required at least 10 percentage points more completions, at least 20% fewer final resets, and higher modeled throughput in **both** engines. Only the throughput condition passed. Both intervals for the completion gain include zero. Each one holds the selected baseline fixed and omits uncertainty from training and selection. The engines share starts, geometry, and control logic. Their results are dependent.

**A weak comparison would have changed the story.** The repeated straight grasp finished just 390 jobs in Jolt. A fixed pair that lined up with the block twice finished 489. Our apparent gain shrank from 102 pickups to three. With 489 already complete, even a perfect score could add only 4.49 points. We kept the original target.

**Did the first grasp teach the controller anything?** With the same opening moves and a fresh position estimate, omitting first-grasp history yielded 489 jobs in Jolt and 425 in Godot Physics. The full controller gained three and lost one, respectively. The experiment gives little evidence for a consistent benefit from the history itself. Prioritizing the first lift yielded 491 and 421. See [all methods and size groups](summary.json).

## Separate stress test

A simple strategy approached the ceiling in early training. Before scoring the held-out tests we added thinner blocks, more position error, and a separate set of varied training examples. We kept these 512 stress starts per engine separate from the primary decision.

| Stress test | Jolt | Godot Physics |
|---|---:|---:|
| Geometric rule | 365 / 512 | 244 / 512 |
| Adaptive | 398 / 512 | 228 / 512 |
| Completed by adaptive alone / rule alone | 44 / 11 | 21 / 37 |
| Difference in jobs | +33 | −16 |
| Difference in points (paired 95% interval) | +6.45 (+3.71 to +9.38) | −3.13 (−6.05 to −0.20) |
| Modeled lifts per hour, rule → adaptive | 316.0 → 370.8 | 167.0 → 152.6 |

The same rule won in one simulator and lost in the other. Jolt accounted for every training layout. These data cannot tell us which simulation better predicts a physical gripper. [Stress scores by method and block size](stress_summary.json)

### How much room was there to improve?

After scoring, we asked how many starts **any** pair of available motions could solve with perfect hindsight. This diagnostic looks at all outcomes and cannot run as a controller.

| Layouts with at least one successful pair | Jolt | Godot Physics |
|---|---:|---:|
| Primary | 502 / 512 | 478 / 512 |
| Stress | 456 / 512 | 315 / 512 |

In Jolt, even perfect selection could add only 13 primary jobs over the fixed pair. On 197 stress starts in Godot Physics, every pair failed. The next useful experiment is to add a movement that can rescue such starts, then evaluate it on fresh layouts in both engines. The retrospective counts come from [ceiling.py](ceiling.py).

## Five sessions

1. **Extend the gripper.** We reran the [earlier re-aiming experiment](../recovery-after-miss/) and matched the published trial file. We added a menu that varies approach angle, closing gap, closing time, lift speed, and retry center. The gripper consists of two idealized servo pads. It has no arm joints.
2. **Vary the task.** We simulated 768 standard training layouts, 512 more varied training layouts, and 256 development layouts in Jolt. Each of the two tests used 512 new layouts repeated in both engines. This makes 2,560 distinct starts and 3,584 engine/layout combinations. Four opening actions and five possible continuations generated 71,680 simulated branches. The branches share starts and first attempts. The unit of comparison is one job per layout, method, and engine.
3. **Develop and freeze the controller.** It chooses a first move with a possible retry in mind. A retry can use a new estimate of the block’s position and angle, plus noisy finger separation measurements from the first grasp. It sees no true pose, material parameters, future outcomes, or engine label. **Every method gets a perfect first-miss signal from simulation.** No camera images or physical sensors were used. We locked the code and model locally before held-out scoring.
4. **Compare five alternatives.** Repeat reaches straight for the original point. Fresh center re-aims straight. The fixed pair came from 20 candidate pairs. A search over 160 rules selected a width-based choice of orientation. A small neural network with one hidden layer of 20 units selects a pair before the first move. The two diagnostic variations prioritize an immediate lift or omit the first grasp’s history.
5. **Check transfer.** We used the same choices of model, time assumptions, and evaluation rules in Godot Physics. Each engine ran the same test layouts. We prepared a [48-job follow-up](pilot.csv) with no commands for a physical robot. It remains on hold. The earlier 72-job sensing pilot is separate.

Each attempt lasts two seconds at 240 Hz. The block center has to stay at least 70 mm above the table for the final 60 ticks. An escape fails the job. All layouts remained in the test envelope. We checked that every continuation for the same first action began from a matching measured state. A successful first attempt ends the job. A retry costs an additional 2.25 seconds including turnaround. We add three seconds to restock after a success or ten seconds to reset after a failed job. Reset counts are proxies for human work. We did not measure wall-clock throughput, training costs, assistance time, or field reliability.

## Check the evidence

Each CSV contains 8,192 rows. Match by engine, layout ID, and method within a file. IDs restart in the other test. Half the layouts have dimensions seen in training. The other half use new dimensions. The first and recovered columns are mutually exclusive. Two zeroes indicate a final reset. The seconds column includes modeled overhead. Outcomes for the controller and its two variations are supplied as observations. Their implementation, parameters, and action traces remain private. You can recompute every published score and run all five public baselines. You cannot independently regenerate the three private policies’ choices from this release.

We used Linux x86-64, Python 3.12.16, and Godot 4.8 stable (6b1d9928d). Run from this folder with the versions in [requirements.txt](requirements.txt). Scoring needs only NumPy.

```sh
sha256sum -c SHA256SUMS
python -m pip install -r requirements.txt
python -m unittest -v test_score
python score.py outcomes.csv > primary.rebuilt.json
python score.py stress.csv > stress.rebuilt.json
diff -u summary.json primary.rebuilt.json
diff -u stress_summary.json stress.rebuilt.json
```

To regenerate the public baselines and the hindsight check, place Godot on PATH as godot. Use a fresh output directory. The runner reuses previously completed batches. The builtin project selects Godot Physics. Differences between machines or physics releases can change contact outcomes.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for split in train vartrain dev test stress
do
  python simulate.py jolt "$split" runs --workers 7
done
for split in test stress
do
  python simulate.py builtin "$split" runs --workers 7
done
python verify_baselines.py runs
python ceiling.py runs
```

The scoring tests check malformed rows, paired comparisons, and threshold decisions. In the study environment, refitting the baselines reproduced all 10,240 public baseline rows. We also checked the 16,384 held-out policy outcomes against the selected simulated branches before release.
