# Can a low-cost arm recognize its own failed attempt?

[Rumi Robotics](https://rumirobotics.com/) · H-Brian · December 25, 2026 · Exploratory CPU-only analysis of published physical robot recordings

**Decision:** Do not enable automatic success/stopping from these joint readings. Keep task-aware review simple; the fixed-time telemetry model improved failure ranking but missed the preregistered approval criterion, and did not beat a simple task/order queue at equal inspection workload. For datasets with several outcome sources, join and version the label history explicitly; do not silently prefer a stale episode-summary label.

## Source and protocol

We pinned [`nevertmr/so101_coffee_rollouts@eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d`](https://huggingface.co/datasets/nevertmr/so101_coffee_rollouts/tree/eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d), an Apache-2.0 collection of policy-generated attempts at a ten-step coffee routine using a physical SO-101. The authors describe 15 consecutive runs with retries, operator-determined ends, and 149 successes, 31 failures, four unstable completions. The primary analysis uses the published `episode_labels.csv`; these are the publisher's labels, not our independent visual confirmation. This is an independent offline analysis, not a physical trial by Rumi Robotics.

We checked every 38,718 row, all 184 episode indices, contiguity, task mapping, frame indices, timestamp spacings, six state and action channel names, finiteness, and source-run identities. No row-level joins failed. Float time error against the 30 Hz nominal clock was at most 0.90 microseconds. We downloaded about 3.4 MB of tabular metadata and telemetry, no videos or training data beyond the recorded joint data. All files and hashes are pinned in the results. The [plan](PLAN.md) was written before downloading telemetry and labels (the card's aggregate counts were known).

We held out each entire source run, fitting the scaler, one-hot task coding, and regularized logistic regression only on other runs. Two-second features use the first 60 samples: initial/final joint positions in the prefix, simple variation and motion summaries, and action-versus-state differences. No terminal frame count, future event, next instruction, run identifier, or retry order enters the motion model. The duration comparison is deliberately retrospective. A suffix corruption and prefix truncation test was repeated for every eligible attempt and horizon. Scores are not calibrated probabilities. A score ≤0.20 gives a hypothetical positive review status, ≥0.80 flags for review, otherwise unknown. All unstable episodes are kept for separate and strict-success sensitivity analyses. Do not use the hypothetical status as a stop instruction.

## Primary result (all 15 held-out runs; two seconds)

All 184 episodes had at least 60 valid samples. Failure is the positive ranking class; 180 binary labels are the primary denominator. AP is average precision (higher = stronger ranking of failures); the all-success constant has AP 0.172. Balanced accuracy reports the midpoint score threshold. The last columns refer to the separate fixed approval cutoff, not the midpoint.

| Input | Failure AP | Balanced accuracy | Failed attempts approved / 31 | Successful attempts approved / 149 |
|---|---:|---:|---:|---:|
| Always approve | .172 | .500 | 31 | 149 |
| Task step only | .377 | .723 | 6 | 36 |
| Entire recording duration only (retrospective) | .375 | .627 | 0 | 10 |
| Step + entire duration (retrospective) | .580 | .751 | 5 | 53 |
| Motion only, first 60 frames | .494 | .677 | 12 | 90 |
| Step + motion, first 60 frames | .495 | .684 | 11 | 92 |

Step+motion increased AP by 0.119. The paired run-block bootstrap (1,000 descriptive resamples of the *fixed* held-out predictions, not an independent test) has rounded 2.5th–97.5th percentiles [−0.0001, 0.211]. False approvals increased from 6 to 11 (19.4% to 35.5%); the predefined advance criterion fails, even though correct approvals increased from 36 to 92. At the 0.5 cutoff the task-only model flagged 19/31 failures, whereas step+motion flagged 17/31. In the latter selective rule, 15 failures and 12 successes are flagged for review; 5 failures and 45 successes remain unknown. In the four unstable cases not used for primary fitting, two would be approved, one flagged, one unknown. Counting unstable as failures and refitting preserves the qualitative trade-off.

A chronological check trained on runs 1–10 and tested runs 11–15: task-only and step+motion AP .530 and .566; both approved one of eight failures; correct approvals 16 and 26 of 49. This is a small sensitivity check, not an independent lab. Ninety-frame (3 s) step+motion AP .610; 150-frame (5 s) AP .719, but all 17 records too short for five seconds are successes. The common 167-record cohort gives AP .491 at 60 frames and .719 at 150, but eligibility at 150 is itself a future-based selection. Five-second evidence is not a general five-second decision rule. We do not pick a new horizon or cutoff from these results.

Within the 19 consecutive failure-to-success transitions in the same run and routine step, the primary motion+step score ranks the failure higher in 15 and the success higher in four; task-only ties all 19. This is exploratory; the retries have the same instruction but not proven identical scenes. It does not establish physical completion or prospective prediction.

## Post-hoc: review workload, not stopping

The card makes explicit that failure prompted retries. We therefore tested an **offline** inspection queue with two recordings per source run (30 reviews across 15 runs); unstable cases remain in the queue. Rank by held-out failure score, resolve exact ties by earlier episode index, and separately calculate random tie expectation. With identical workload, task-only finds 18 of 31 failures (random tie expectation 14.33), motion+step finds 16, motion-only 14, full duration + step 14, duration-only 11. At one or three reviews per run the task-only+earliest rule also finds more failures than step+motion (12 vs 9 and 20 vs 19). Neither result establishes that order is a transferable shortcut; this is one session structure and same operator. Use the simple queue when inspecting this collection; do not treat the rest as successful. All outcomes and tie handling are in `results/triage.json`.

## Post-hoc: recorded outcome label provenance

We fetched all 15 pinned raw `runs/coffee_newNN/run_meta.json` logs. They contain 200 raw records; 16 are marked deleted, and the 184 undeleted IDs match the merged file. Two rows differ in label only: merged episodes 60 and 119, source `coffee_new05/14` and `coffee_new10/6`, have `success` in both raw and converted episode summaries, but `fail` in the merged label CSV. Later raw `episode_update` entries explicitly marked `label_review` assign failure around 3.70 and 3.68 days after the episode ended. The evidence supports distinguishing label versions, not declaring either label an error. The previous summary-level label can conceal a later review. A post-hoc re-fit using the two earlier labels changes step+motion AP from .495 to .420, compared with task-only .361 on the older labels. It is not the primary result or a proposed relabeling.

Seven merged records in `coffee_new04` have ambiguous or missing exact-ID joins to a recorded `episode_end`: IDs 0–2 have two end events, IDs 15–18 have none by that ID. Matching additionally on recorded task, cycle, frame count, and timestamp within 10 ms (excluding outcome) gives exactly one distinct end event for every 184 retained record. Four source episode IDs do not equal the event ID; max time disagreement across matches is 3.22 ms. The inferred correspondence is supported by metadata, not a camera timing calibration. Do not use the event ID alone as a global join key. No frame/state/task alignment problem found in the merged parquet.

Two deliberately **unavailable-to-the-live-judge** future cues show why provenance matters:

- Following the matched recording-end event, a `task_end_button` marker appears in 31/31 failures, 38/149 successes, and 4/4 unstable cases (next event, within 0.1 s). This operator marker is not an independent sensor or a physical completion timestamp.
- Looking at the next *retained* recording in the same run (15 end-of-run unknowns), the same routine step/cycle recurs after 28/31 failures, 0/135 successes, and 0/3 unstable cases. This is a property of the stated retry protocol, not an accusation of hidden leakage in any published model. Do not include the next episode or operator-end marker in a causal progress judge. The earliest recorded positive update may trail the physical event by seconds or days.

## Reproduce

From the study directory (Python 3.12.16, numpy 2.3.5, pandas 2.2.3, pyarrow 25.0.1, scikit-learn 1.8.0):

```
python -m pip install -r requirements.txt
python fetch.py --out input
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python audit.py --input input --out results
python triage.py --results results
python fetch_logs.py --out input
python event_audit.py --input input --out results
python reconcile_events.py --input input --out results
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python label_sensitivity.py --input input --out results
python checks.py
```

`results/results.json` records all metrics and source hashes, `predictions.csv.gz` contains per-episode held-run outputs (reruns write `predictions.csv`), `episodes.csv` is minimal outcome/count metadata, `triage.json` lists selected attempt IDs, `event_audit.json` and `event_records.csv` retain direct-ID observations, `event_reconciliation.json` gives metadata-based correspondences and event label histories. All third-party records used under publisher-declared Apache-2.0; source [dataset card](https://huggingface.co/datasets/nevertmr/so101_coffee_rollouts/blob/eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d/README.md). No media, full source logs, operator memos, model weights, or original telemetry redistributed. Derived small metadata and predictions cite the original source. Code uses the research repository's license. This study runs locally on CPU with no paid jobs or policy training.

## What next

Measure object identity, contact/actuation, and stable completion separately using independently timed, untrimmed physical footage. Start with the right-machine button task (18/31 recorded failures) and compare a fixed-camera button-state or contact cue with the same task-only and motion controls. Hold out whole new sessions and camera setups; annotate actual button actuation time without seeing operator label or end event. Stop if actuation cannot be independently observed or fewer than 20 failure attempts are available. Count pre-event approvals, failures approved, successes missed, unknown, and latency; never automate stopping based on this pilot. The source offers no independent actuation timeline, so the requested new visual outcome test is still a gap.
