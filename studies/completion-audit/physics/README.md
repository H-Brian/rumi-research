# Release and stability — Rumi Robotics
Published independently by H-Brian · 25 December 2026

## Decision
Do not use reopening, an object reaching a pose, or a single affirmative success signal to stop a robot. A review-only state machine that can revoke a provisional placement is useful, but semantics matter: the right object and acceptable release process must also be verified.

## Experiment A — a different simulator
MuJoCo 3.3.7, CPU-only, simplified three-axis translational gripper with physical free cube, two independently driven parallel fingers, real contact physics, and a target platform. This is NOT a full articulated arm or SO-101 simulation. Twenty matched seeds (100–119) in eight engineered conditions. Development seed 1 excluded. Ground truth comes from an actual prior lifted cube touching both fingers and the final 30 samples (one second) of continuous platform support, no finger/floor contact, and full footprint inside the platform. The candidate signals cannot see that final window; no outcome assigned from intervention name. Normal and high releases can succeed, boundary releases vary, and the delayed external force can cause a late failure. All 160 have full outcome windows (57 successes, 103 failures). Observations are 30 Hz, physics runs 240 Hz. Pose radius 30 mm and height band 15 mm are chosen test thresholds, not universal settings. The low-motion version also requires speed <=50 mm/s. 
   
| Rule | Correct approvals / 57 | False approvals / 103 |
|---|---:|---:|
| Reopen from command | 57 | 83 |
| Measured reopen | 57 | 83 |
| Measured reopen + wait 8 samples | 57 | 83 |
| Pose only | 52 | 39 |
| Five pose + measured reopened | 52 | 19 |
| Five pose + reopened + low motion | 52 | 19 |
| Privileged physical contact check | 52 | 19 |

No approval is an abstention, not proof of failure. The pose plus release rule withheld five actual successes and 84 failures; it caught every intentionally missed grasp, early drop, obvious off-target release, and retained object. All 19 incorrect approvals came from the delayed-disturbance condition. Measured reopening plus an arbitrary wait did not help; recorded low speed or privileged contact did not improve the binary result over the simpler five-sample pose+release in this test.

**Exploratory (post hoc) revocable status:** five invalid samples revoke a prior provisional positive. All 19 late failures were revoked, after median 0.933 seconds from their first approval (0.933–0.967). One of the 52 initially approved successes was also temporarily revoked and became valid again. A status based on the final five observed decision-prefix samples (before the last one-second withheld outcome) was active on 52/57 successes and 0/103 failures. The fixed endpoint was known from the simulation schedule; this is not a safe future-proof stopping guarantee. It demonstrates a monitoring strategy, not a general error rate. Uncalibrated pose measurements matter: a +5 mm horizontal-x bias withheld 16 of 57 successes versus five unbiased; a -10 mm x bias allowed 21 false approvals rather than 19.

**Sampling correction:** first fixed run yielded 62 actual successes, 98 failures, 78 reopening false approvals, and 14 pose+release false approvals. We then refreshed kinematics/contact forces at each post-integration logged sample and recomputed model constants after randomized object mass/inertia initialization. The corrected results above use identical seeds, scenario design, and thresholds, and differ because physics/measurement initialization changed. Preserve the first summary as `results/initial_unaligned_summary.json` for audit, not as an independent study. The corrected run was repeated; all 160 episode records and decompressed traces were identical. The saved hashes allow a full reproduction check. Three unit tests passed including a future-window perturbation that changes the outcome without changing the trigger.

## Experiment B — external developer's annotated VR sample
Pinned ExylosAi/pick_and_place_sample, c28315b295edc0cc2a61bf1b39b72eed4a88a849; publisher describes human-in-VR seeded and procedurally varied virtual Panda sequences, not physical robots. 50 episodes, 21,412 frames, 30 publisher episode-level successes, 20 failures (6 slip/drop and 14 operator abort). Only the released state/action and publisher outcome/phase annotations were used for the 50-episode telemetry comparison. The finger names and range support using the sum of the two finger joint readings as a gap proxy; carried the simulator thresholds to this source (close <=.055, reopen >=.068). This is a telemetry baseline, not proof of whether an object was grasped or released. Both state- and action-based reopening approve 30/30 positives and 16/20 failures; waiting 8 samples does not reduce false approvals. All six slip/drop and ten abort episodes reopen; four aborts do not. Every action row except the final row exactly matches the next observed state row (21,362/21,362), so command and measurement columns do not provide independent evidence in this dataset. No object pose stream is present. Fourteen out of 30 successes first reopen more than a second before the first publisher-annotated successful correct-object place phase (e.g., episode 12, 9.70 s); those phase boundaries are authors' annotations, not independently timed exact releases.

**Important label-level difference:** episodes 25, 42, and 43 have terminal next.success=true but episode-level success=false; all three are categorized slip/drop and the place annotations say drop_from_height. Not proof that either label is incorrect. They may encode different criteria.

**Separate picture-only review:** 12 clips selected reproducibly (four each from success, slip/drop, abort categories, randomized opaque identifiers). Reviewed five time samples from each of two cameras in contact sheets before consulting their per-clip label mapping. This is a single AI visual review, not a blinded human study; reviewer knew the dataset description and sample composition. Question: is an object visibly deposited in the container at the end, not whether all task semantic/process requirements were met? Four publisher successes show visible deposition. Five publisher failures show the object outside/empty container (all five had reopening triggers), while three publisher failures visibly show something in the container. The latter are:
- episode 30 (B02): bottles in container, publisher says wrong object.
- episode 31 (B07): grey object inside bin, publisher says wrong object.
- episode 25 (B11): red block placed in bin, publisher says dropped from height (and raw terminal success true).
This is consistent with a narrower visual terminal criterion than the annotation criterion, not a human verification of the failure reason or proof of exact release timing. The team should check identity, acceptable transport/release, and stable final placement separately. Sparse frames cannot settle every dynamic event; no physical-world accuracy claim.

## Reproduce
Tested Python 3.12, 3.3.7 MuJoCo, NumPy 2.5.5, PyArrow 25.0.1. Example:
```sh
python -m pip install -r requirements.txt
python checks.py
python simulate.py --out results
python followup.py
python fetch_external.py
python external_state.py
# optional: regenerate 12 two-camera picture sheets (~76 MB video download; ffmpeg/ffprobe required)
python sample_external.py
# existing judgments in external_review/blind_judgments.csv; do not read key before making new judgments
python merge_external_review.py
python external_summary.py
```
Results JSON, all 160 decompressed-trace digests, and eight representative synthetic traces (seed 100) are included. Re-run simulate.py to regenerate all 160. Original external clips, parquet files, and review-sheet images are not redistributed; the sample script regenerates the sheets from pinned inputs, with attribution to Exylos (dataset card declares Apache 2.0). External source pins and hashes in results/external_summary.json and external_state.json. The simulated gripper model and experiment scripts are original. Timing: corrected simulation ~19 CPU seconds excluding package setup. External data 50 parquet files (~3 MB), two video streams for 12 sampled episodes (~76 MB). No online training or paid jobs.
   
## Sources and excluded alternatives
- MuJoCo engine: https://github.com/google-deepmind/mujoco/tree/3.3.7 (installed package 3.3.7); https://mujoco.readthedocs.io/en/3.3.7/
- Exylos data card and files: https://huggingface.co/datasets/ExylosAi/pick_and_place_sample/tree/c28315b295edc0cc2a61bf1b39b72eed4a88a849
- Exylos annotations: https://huggingface.co/datasets/ExylosAi/pick_and_place_sample/blob/c28315b295edc0cc2a61bf1b39b72eed4a88a849/annotations.json
- Real robot book-placement dataset (Thoduka, Gall, Plöger, 2021): https://zenodo.org/records/4578539. Test tarball 4.38 GB, not downloaded. Strong candidate when resource budget permits; labels include camera occlusion and disturbance, not all task failures. REBOOT https://nanayawoa.github.io/REBOOT/ was reviewed; one task's parquet parts ~0.54 GB each, not downloaded. PyBullet installation attempted but source build unavailable (clang++ missing); switched to MuJoCo. Do not describe this as a PyBullet experiment.

## Next priority
A narrow state-machine prototype for offline review in Nightbench: track intended object; actual grasp/lift; transport; acceptable release height; destination membership; tail stability and potential revocation. Provide unknown and evidence timestamps, not automatic stop. Validate a task-specific lightweight video/geometry baseline plus one small local vision model on a fresh group of attempts, stratifying correct placement, wrong object, dropped-from-height, and never placed. Use independent annotated outcome and, if possible, fixed camera geometry or object tracking. Report false approvals and abstention, with release timing and distinct task criteria; stop if independent reference labels or sufficient after-release samples are missing. No real-robot generalization or learned-policy gains established. 
