# Robot Judge Audit — Rumi Robotics
**Research sprint · H-Brian · 24 December 2026**

## Decision
Do not use an endpoint-trained success classifier as a live stopping rule just because it scores well on complete recordings. Also include a no-image recording-length baseline whenever evaluating judges on trimmed rollouts. This is a demonstrated risk in these data, not evidence that ArmnetBench, a published policy, or a particular external reward model is faulty.

## Finding A — a surprisingly strong shortcut
We used the public, human-scored **ArmnetBench** single-arm SO-101 release. The dataset card states that some successful/suboptimal episodes with a recorded success cutoff are trimmed. Its labels are endpoint outcomes. We excluded teleoperated examples and used a fixed linear logistic classifier that sees only recording length in seconds. Each of seven policy families (ACT, Diffusion, SmolVLA, Pi0, Pi0.5, GR00T N1.7, MolmoAct 2) was held out in turn. No images, actions, joint positions, source IDs, or task labels were supplied to the duration-only model.

| Population | Correct / total | Accuracy | Balanced accuracy | AUC |
|---|---:|---:|---:|---:|
| Ring insertion and eye drops into basket (primary) | 463/495 | 93.5% | 93.1% | 0.957 |
| All eight tasks, successful/failure only (secondary) | 1811/2047 | 88.5% | 88.0% | 0.935 |
| All eight, suboptimal counted as not strictly successful (secondary) | 1844/2099 | 87.9% | 87.6% | 0.934 |

Primary results: 183/202 successes accepted, 280/293 failures correctly rejected, 13 failures accepted, 19 successes missed. Per-held-out-policy balanced accuracy ranges from 86.0% to 97.1%. In the two-task comparison the training-fold task-majority baseline scored 253/495 (51.1%); task/policy categorical logistic scored 293/495 (59.2%), with the held-out policy category unknown. A duration-plus-task model also scored 463/495. These are pooled out-of-fold scores, not a second external dataset or seven independent repetitions.

| Task | Median successful length | Median failed length |
|---|---:|---:|
| Ring insertion (82 successes, 173 failures) | 11.775 s | 24.6 s |
| Eye drops into basket (120 successes, 120 failures) | 7.8 s | 22.025 s |

**Interpretation.** Terminal labels can often be predicted without seeing the task. The authors document trimming; possibly natural time-to-completion, timeouts, and trim practices all contribute. This study does not isolate those causes, allege improperly recorded data, show that any existing judge actually uses duration, or establish leakage in a training/test split. A complete-episode duration is not available prospectively to a live judge. The matched, fixed-time visual controls below are therefore important.

## Finding B — a static endpoint model is not automatically a live judge
Before scoring, we selected three successes and three failures per task and policy family using a deterministic hash of public source IDs. Two tasks × seven policies × six episodes = 84 attempts (42 successes, 42 failures). Source IDs represent 24 task/policy/session groups. We fit task-specific fixed logistic models under the same seven leave-one-policy-family-out folds. All 84 front/top clips decoded at the expected 20 fps, with the exact native episode length and matching joint-state row indices. No duplicate initial or final two-view thumbnail hashes were detected. The companion mapping is inferred from order across releases with all 2,499 task, policy, and outcome entries matching, and selected video lengths validated. It is not an explicit native-to-source ID map.

| Predictor (each on the identical 84 held-out episodes) | Correct | Failures accepted /42 | Successes missed /42 |
|---|---:|---:|---:|
| Duration only | 78/84 (92.9%) | 1 | 5 |
| Final six joint positions | 77/84 (91.7%) | 6 | 1 |
| Final front + top images | 68/84 (81.0%) | 8 | 8 |
| Final gripper position only | 65/84 (77.4%) | 18 | 1 |
| Initial front + top images (separate model) | 43/84 (51.2%) | 16 | 25 |
| Fixed 2-second front + top images (separate model) | 37/84 (44.0%) | 23 | 24 |
| Final 3 positive 5 Hz image observations | 64/84 (76.2%) | 7 | 13 |

The sample is intentionally balanced; do not treat these errors as field prevalence. No policy type, path, timestamp, clip length, or progress ratio is provided to the camera classifier. RGB thumbnails are 32 × 32 for each view. Joint and duration baselines are standardized on training folds only; each test fold is unseen. All thresholds are 0.5; no threshold tuning. Final models are simple regularized logistic classifiers, not a modern foundation model or a released LeRobot reward classifier. Initial and 2-second predictors use the eventual endpoint labels; they are outcome-prediction controls, not labels of success at those times. Every selected attempt lasted at least 5.55 seconds, so all 84 could be compared at 2 s.

**Causal replay.** Run the frozen endpoint-image classifier at 5 Hz from frame zero, with no future images. The model registered a positive signal at some moment in 39/42 terminal failures. Requiring three consecutive positives, spanning 0.4 seconds between first and third samples, still yielded 39/42; it reduced the successful-attempt triggers from 38 to 37 out of 42. At the recording endpoint, requiring the last 3 observations to be positive corrected one failure but newly missed five successes. This shows persistence alone did not solve this model's endpoint-negative trigger problem on these recordings.

We have no independently timestamped grasp, release, reset, or final-rest annotations. A terminal failure could include a transient success, so **these 39 are warning signals on terminal failures, not 39 independently established false stops**. The study cannot establish premature-stop timing, physical safety, or reward performance of any official model. Some successful episodes are trimmed, making post-end stability unknowable. No physical robot was run.

## What a builder should do differently
1. When measuring a judge, compare against a metadata-only length baseline. Use identical fixed-time observation windows and hold out source sessions/policy families. Report complete-episode and causal performance separately.
2. Don't accept a learned score alone as a signal to stop or discard a demonstration. Separate "object lifted", "released", "fully contained/inserted" and "resting" with independently reviewed outcome evidence. Preserve the raw recording and the task stop separately.
3. Before incorporating any new Nightbench check, test a frozen published classifier on matched untrimmed footage, with independently timed outcomes, failed pickups, temporary success, and drops. Compare simple sensor/vision controls and return unknown for unresolved cases. The result supports this test, not a standalone product.
4. A future pause/recovery study can reuse the clocked and history-based SO-101 ACT policies. No new recovery simulation has been run yet.

## Provenance and methods
- [ArmnetBench paper, 27 July 2026](https://arxiv.org/abs/2607.24481), Praveen Selvaraj, Lorenzo Uttini, Ville Kuosmanen.
- [Native SO-101 release pinned to 1db69c82](https://huggingface.co/datasets/armnet/armnetbench_v01_lerobot_so101/tree/1db69c82b589c7172ee31a6b8f7ef58d1fc2c663), last updated 30 September 2026.
- [RoboMeter export pinned to 087b1d4f](https://huggingface.co/datasets/armnet/armnetbench_v01_robometer/tree/087b1d4f42a4e2df4ca79a191a943a4f756865e7), last updated 30 September 2026. Both cards declare Apache-2.0. Credit their authors; no source media or original dataset files redistributed.
- Related Rumi work: [success judge](https://github.com/H-Brian/nightbench/tree/main/experiments/success_judge), [review endpoint audit](https://github.com/H-Brian/nightbench/tree/main/experiments/review_endpoints), [reuse audit](https://github.com/H-Brian/nightbench/blob/main/experiments/bin_checks/AUDIT.md). Prior work includes [RoboReward](https://arxiv.org/abs/2601.00675) and [RoboMeter](https://github.com/robometer/robometer). The contribution here is this narrow paired control, not a novelty or superiority claim.

The initial working protocol was written and locally hashed before inspecting tables; an implementation addendum was written after schema and class/group availability inspection but before computing duration scores or decoding images. These working documents remain private. This is not external preregistration. The public methods and executable scripts describe the completed comparisons. The population and visual sample both share source cells, tasks, possible shared operators, and correlated trajectories. Policy holdout prevents same-family examples across train/test, not every possible source correlation. The logistic visual control is intentionally simple and data-starved. No independent human video relabeling or frozen public checkpoint inference was performed. No paid jobs, physical actuation, or automatic stops were performed during the experiment.

## Reproduction 
The code and derived outputs are in this directory. Larger prediction tables are losslessly gzip-compressed to keep this repository small. Start here. Quick recount (no original data or ML imports needed):

```sh
gzip -dk meta_*_predictions.csv.gz causal_trace.csv.gz
python verify_results.py
sha256sum -c predictions.sha256
```

Full rerun (Linux CPU; Python 3.12; system FFmpeg/FFprobe; about 78.1 MB public data plus temporary features):

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python fetch.py
python prepare.py
python metadata_audit.py
python download_sample.py
python features.py
python visual_audit.py
python verify_results.py
sha256sum -c predictions.sha256
```

The initial run fetched exactly 196 source files totaling 78,115,272 bytes, verifying Hub LFS SHA-256 where present. The source manifest records actual SHA-256 for every downloaded input. The sample and model scores contain derived values only. Visual and metadata model fits were each repeated, and all five prediction/trace CSV hashes matched bit for bit on this environment. Independent standard-library recount agreed with all aggregate confusion counts and both trigger sequences. Raw source footage and thumbnail arrays are not packaged. See environment.txt, sources.json, metadata_results.json, visual_results.json, verification.txt, and decode_manifest.csv. The Hub manifest snapshots contain only the pinned files used for this study; no original video or Parquet files are distributed. The repository MIT license covers our code; the two ArmnetBench dataset cards declare Apache-2.0. Derived data follows the source attribution and terms. Replays may differ slightly across library/renderer versions.

**Keep/Pivot/Stop:** keep the methodological test. Do not deploy a stopping rule, automatically modify data, or claim performance of a particular external judge. Proceed with a targeted timing-labeled independent control before any use in Inspect.
