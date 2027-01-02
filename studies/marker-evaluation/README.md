# Can a stricter check change which robot wins?

Rumi Robotics · January 2, 2027 · Analysis of public recordings

**An evaluator accepted zero recorded failures and still reversed a ranking.** Two robot control programs attempted the same 50 starting positions. The published results were 24 successes versus 23. A strict single-image check withheld six successes from the first program and four from the second. The score became 18 versus 19.

[Try the comparison](https://rumirobotics.com/research/marker-evaluation/#ranking) · [Research agenda](../../AGENDA.md#verified-autonomous-robot-improvement) · [Check the counts](verify.py)

## One comparison in detail

A policy is the software that chooses the robot’s actions. The table shows approvals for each policy on 50 attempts in Mulligan round 2, session b03. The same recorded jobs appear in every row.

| Rule | HG-DAgger + Mulligan | HiL-IDQL + Mulligan |
|---|---:|---:|
| Published successes | 24 | 23 |
| One wrist image, cutoff 70 | 24 | 23 |
| One wrist image, cutoff 95 | 18 | 19 |
| Four images, cutoff 70 | 24 | 23 |
| Check depth and release separately | 24 | 23 |
| Also require measured gripper reopening by the stop | 20 | 20 |

One job separates the policies. A paired bootstrap over the 50 starts put the reference lead between −8 and +10 jobs in the central 95% of resamples. The result shows how a choice changes on this sample. It cannot establish which controller will do better on the next batch.

## All 350 attempts

We used the three complete comparison blocks in [Mulligan R2](https://huggingface.co/datasets/mulligan/real-marker-d2-r02-eval/tree/d06a4aa79829308e5f2eef2b46f4461d44bc20a0) and [R3](https://huggingface.co/datasets/mulligan/real-marker-d2-r03-eval/tree/d0eded30bc32d1771f6884ef56342f397d98801c). The [publisher’s release](https://github.com/ankile/mulligan/blob/8634d36adcba1f374e0a59f0474a6dfe6b503dd1/arena/data/release.json) identifies the attempts. R2 b01 and b03 each cover two policies. R3 b01 covers three. Each block uses 50 matched starts. Rumi analyzed existing physical recordings offline.

| Visual check | Correct approvals out of 151 | False approvals out of 199 | Unclear out of 350 | Definite agreements |
|---|---:|---:|---:|---:|
| One image, 70 | 151 | 0 | 35 | 315 |
| One image, 95 | 128 | 0 | 58 | 292 |
| Four images, 70 | 151 | 0 | 4 | 346 |
| Four images, 95 | 150 | 0 | 5 | 345 |
| Four images, separate depth and release checks | 150 | 0 | 3 | 347 |

Three AI sessions each saw every attempt once, with the three questions rotated across matched starts. Readers saw wrist images and anonymous IDs. Policy names and reference outcomes were hidden. The 70 and 95 cutoffs use the same underlying judgments for each view. Three further sessions repeated a fixed 70-attempt subset, one question each. Both four-image approaches reproduced all 70 calls. Eleven single-image decisions at 70 changed from failure to unclear. Repeat readings add no new attempts.

The short question asked whether the robot inserted the marker into the orange holder. Readers gave a subjective score from 0 to 100. It is not a calibrated probability. Scores at or above the cutoff passed, scores at or below 30 failed and the rest stayed unclear. The detailed check required visible evidence of full seating and release with a score of at least 70. A definite no on either attribute failed. Other cases stayed unclear. The four views ended at the reviewed stop and included images 45, 20 and eight frames earlier at 15 frames per second.

We simulated perfect resolution of 30 cases per method, starting with unclear calls closest to 50. For the single-image cutoff of 95, all 30 were recorded failures. All 23 withheld successes remained unresolved. Both four-image cutoffs and the detailed check agreed with all reference labels after this hypothetical review. No method reduced false approvals beyond the simplest rule on this cohort. We kept the short four-image question at 70 as a baseline because it preserved all credited approvals and left four cases to investigate.

## What remains uncertain

- The publisher recorded 303 explicit human outcomes. The other 47 entries were marked skip and retained their original labels. The highlighted ranking reversal remains on the human-labeled subset.
- Reviewers moved the endpoint earlier on 297 of 350 attempts. The study used those endpoints. It leaves open whether software could choose the right moment on its own.
- The histories contain no human judgments of insertion depth as a separate stage. We cannot establish performance for a fully inserted marker still held by the gripper. The [published opening detector](https://github.com/ankile/mulligan/blob/8634d36adcba1f374e0a59f0474a6dfe6b503dd1/mulligan/real/stage_labeling/events.py) measures jaw motion. It cannot establish depth.
- The four-image rule has made false approvals on other recordings. These results describe agreement on this set of labels. The test does not establish physical reliability, safety or a general error rate.

## Check the arithmetic

Run from the repository root with Python 3.9 or later. No packages, account or network connection are required after checkout.

```sh
python3 studies/marker-evaluation/verify.py
```

The checker reconciles [visual decisions](methods.csv), [policy totals](policies.csv) and [reference counts](references.csv). It reconstructs the six and four withheld successes and the 20–20 tie. It checks aggregate arithmetic only. It cannot recreate the AI readings, independently label the recordings or recompute per-start uncertainty.

For a separate synthetic exercise on how camera geometry affects a marker check, see [the rotated rack](../marker-verification/).
