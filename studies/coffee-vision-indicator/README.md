# Can a small robot see whether the button did something?

[Rumi Robotics](https://rumirobotics.com/) · H-Brian · December 25, 2026 · CPU-only visual-evidence feasibility study

**Decision: advance a target-specific visible-state check as an exploratory review signal, not an automatic success or stop rule.** A front-camera color cue can corroborate a right-machine indicator transition in this one setup. Even a perfectly recognized indicator does not prove stable, correct completion: it also turns on during one operator-labeled unstable attempt. A two-second window ends too early. Use a correctly identified, initially-off target, a time-to-confirm budget, and an explicit unresolved state. Test with independently instrumented new runs before promotion.

## Source and independent evidence

This follows [Coffee outcome review](../coffee-outcome-review/), which used publisher-labeled joint telemetry. Source: [nevertmr/so101_coffee_rollouts at eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d](https://huggingface.co/datasets/nevertmr/so101_coffee_rollouts/tree/eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d), publisher-declared Apache-2.0; physical SO-101 footage, operator-ended and labeled. No Rumi hardware trial. The card describes the right-blue-button instruction, but does not document the lamp electronics or guarantee that light equals a successful task.

We chose every right-coffee-machine blue-button attempt (step 6): 33 attempts, 15 recorded runs, 14 published successes, 18 failures, one unstable. Aggregate counts were already known. We did not use individual labels or telemetry during masked video assessment. Development: first three chronological runs, five attempts. Held-out: remaining 12 runs, 28 attempts (11 success, 16 fail, one unstable after unmasking). Camera and environment are shared across runs.

Read the [initial plan](study/PLAN.md) and the [development freeze](study/DEV_FREEZE.md). Development clips showed a white panel on the right machine becoming a bright white/red halo after apparent approach/contact. It remains visible after arm withdrawal. We froze a rectangle x=355:478, y=30:112 in 640×480 front-camera frames. Score is mean R-(G+B)/2 in 8-bit RGB. Require first ten frames at <=8 (initial OFF), then three consecutive frames at >=15 (ON). The third ON is the first time the rule can approve. If initial OFF is absent or no three-ON run occurs, there is no evidence-based approval. No training, future frames, duration signal, operator-end marker, retry status, or joints used. Threshold/ROI chosen on development imagery.

An assistant reviewed masked held-run lamp crops at 0.5 s intervals (also frame 59 and last recorded frame), recorded last sampled OFF and first sampled ON, and froze the [visual annotations](study/visual_annotations.csv) before joining labels or numeric cue scores. This is a second readout of the **same footage**, not a separate instrument or blinded human rater. Absent visual evidence is unresolved, not proof no actuation happened.

## Results (held-out 28)

| Fixed prefix | Evidence | Success approved / 11 | Fail approved / 16 | Unstable approved / 1 |
|---|---|---:|---:|---:|
| 2 s (60 frames) | Task identity | 0 | 0 | 0 |
| 2 s | Task + joint motion | 1 | 1 | 0 |
| 2 s | Right indicator transition | 0 | 0 | 0 |
| 3 s (90 frames) | Task identity | 0 | 0 | 0 |
| 3 s | Task + joint motion | 5 | 2 | 0 |
| 3 s | Right indicator transition | 6 | 0 | 0 |
| 4 s (120 frames) | Right indicator transition | 10 | 0 | 1 |
| Entire recorded episode (retrospective) | Right indicator transition | 11 | 0 | 1 |

Previous task/motion models use leave-one-run-out training on other runs with prior failure score <=0.20 as the approval cutoff; preexisting controls, **not** a matched training split. All 28 held attempts survive 120 frames. No prior pipeline score at 120 frames. Four seconds was selected on development images; 2 and 3 s align with the prior study. Nonapprovals are unknown for the lamp rule; at 3 s, 5 successes, 16 failures, 1 unstable lack confirmation. This is not failure classification or policy performance.

Masked visual screen and deterministic detector both found 12 right-machine transitions; agreed on whether one was observed in 28/28 clips. Every detected first-ON frame lay within the reviewer's sampled onset interval (12/12). Confirmation ranged 2.10–5.57 s from clip start; median 2.95 s. No held clip starts with right lamp lit, so the right-lamp no-baseline ablation makes no difference here. Wrong-machine control: allowing a currently-lit left lamp without OFF prerequisite approves 11/16 right-button failures and the unstable clip by two seconds. Requiring a fresh transition on that wrong lamp approves none; not proof of cross-camera robustness.

All 11 successes and none of 16 failures show the right light over their recorded episodes; the unstable attempt does. If strict success treats unstable as non-success, the full and 4-second rules approve 1/17 non-successes. Full-duration operator-trimmed footage is retrospective, not a deployable fixed time. Across all 33 (including five development examples), 14/14 successes, 0/18 failures, 1/1 unstable show the cue. No generalization claim based on the combined figures.

### Review examples

- Masked V07 (episode 179): both camera views show the right-machine indicator turn on after a second approach; left indicator already lit. Right lamp first crosses threshold at frame 100 (3.333 s), confirmed at 102 (3.4 s). Publisher labels it unstable. Evidence of machine-state signal, not that the operator erred or the task was fully successful. Reason for unstable label unknown.
- V19 has onset at frame 165, confirmation 167 (5.567 s), outside both 3- and 4-second windows. Early cutoff must distinguish not-yet-confirmed from failed.
- Other held clips never display that halo in the sampled/numeric record. A hand passing near a button is not sufficient.

## Data integrity and cost

We fetched requested ranges (HTTP 206) from three pinned merged MP4 files, 94,029,123 bytes total, not the ~411 MB complete merged videos (includes small index/probe ranges). Each range SHA-256 and source path recorded. Parsed MP4 video sample tables and 30 Hz presentation order; extracted only target episodes plus adjacent GOP samples into valid H.264 elementary streams. All 33 clips per camera decode without errors; 7,529 intended episode frames per camera, 7,562 decoded samples including GOP edges. Extracted 580 time-indexed image samples per view, matching clip metadata. No alignment inference from labels. Checks rehash all ranges and sampled JPGs, and compare first three full RGB frames of one clip per view to separate native FFmpeg MP4 seek: byte-identical in both. Initial sparse MP4 direct decode read ahead into unavailable bytes; replaced with exact-sample decoding, not treated as footage.

Numeric score and evaluation rerun yielded byte-identical event, frame-score, held-comparison, and results files. No paid jobs, policy training, or large model downloads. No source media, images, logs, or weights redistributed; retrieve directly from pinned source. Small derived evidence and masked IDs published.

## Reproduce

Python 3.12, pandas 2.2.3, NumPy 2.3.5, pyarrow 25.0.1, Pillow 13.0.0, and FFmpeg (version in results/environment.txt). Previous study's pinned tabular source and derived scores serve as controls. From repo root, choose an empty scratch directory for run:

    mkdir -p run/coffee-audit/study/results run/coffee-vision/study run/coffee-vision/input
    python studies/coffee-outcome-review/fetch.py --out run/coffee-audit/input
    cp studies/coffee-outcome-review/results/episodes.csv run/coffee-audit/study/results/
    gzip -dc studies/coffee-outcome-review/results/predictions.csv.gz > run/coffee-audit/study/results/predictions.csv
    cp studies/coffee-vision-indicator/study/* run/coffee-vision/study/
    cd run
    python coffee-vision/study/range_fetch.py --camera front
    python coffee-vision/study/range_fetch.py --camera wrist
    python coffee-vision/study/decode.py --camera front
    python coffee-vision/study/decode.py --camera wrist
    python coffee-vision/study/sheets.py
    python coffee-vision/study/score.py
    python coffee-vision/study/evaluate.py
    python coffee-vision/study/checks.py

Existing annotation CSV is frozen; to independently review, generate masked sheets and make another annotation set without consulting ours. Range fetch limits each camera to 50 MB requested, checks HTTP ranges, verifies 30 Hz sample ordering, and records hashes. Intermediates are sparse files; do not play as complete videos. Results JSON contains raw counts by horizon and scope; held comparison CSV has masked annotations, prior scores, and times. Frame scores compressed CSV and compressed decoded manifests hold per-frame scores and sample image hashes. Exact hashes depend on matching software versions.

## Next practical comparison

Use a cheap independently timed button-switch event logger or separate visible marker whose relationship to pressing is checked from hardware. Collect at least 20 independently confirmed failures, distinct camera positions and lighting, normal/near-miss/wrong-target/unstable presses plus already-lit states. Use untrimmed recordings. Compare fixed ROI vs simple marker tracking and a no-vision/contact baseline at matched elapsed times; record actual electrical/physical event, correct target, confirmation time, unstable completion, missed/false approvals, unknowns, and false early stops. CPU, no need for large model training. Stop if independent outcome unobservable or marker position/lighting ambiguous. Do not let the arm determine truth by ending the recording. This source has only 18 failures, so cannot meet prespecified advancement criterion. Keep review-only.
