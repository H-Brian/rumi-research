# A changed light is not a finished task

H-Brian · Rumi Robotics Research · 2026-12-25

**Decision:** retain object-state cues as review evidence only. Add lighting normalization and an explicit alignment-unknown state to the next *offline* comparison, not a robot stop rule. A static camera signal can respond to lighting alone. A source-annotated stable grasp is not enough to establish a successful pickup or placement.

## A. Counterfactual camera robustness

Follow-up to [coffee vision indicator](../coffee-vision-indicator/), fixed at commit [c71adbd](https://github.com/H-Brian/rumi-research/commit/c71adbd0bef397ff7ee1fd24fa00c39ffbf13708). Use the same pinned physical SO-101 recordings ([coffee dataset](https://huggingface.co/datasets/nevertmr/so101_coffee_rollouts/tree/eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d)), first five development clips and 28 held clips across 12 runs. Held results were known from the previous study; this is a counterfactual robustness test, not a fresh external validation set. Reference labels: original sampled visual screen observed 12 lamp transitions and no transition in 16 clips. Publisher labels separately: 11 success, 16 fail, one unstable. Neither is an instrumented switch measurement.

See [plan](study/PLAN.md) and [freeze](study/STRESS_FREEZE.md). Five methods compared at 18 fixed conditions: identity, exposure, gamma, color cast, shifts, two in-plane rolls, two scales, combined geometry/exposure, two illumination steps, and a counterfactual stale-lit patch. The reference geometry is simple 2D image resampling, not 3D camera motion, lighting physics, or new occlusion. No new coffee download. All scores use only frames up to the signal; the full-episode presence counts below are retrospective, not fixed-time false-stop rates. Unknown alignment and initially bright states do not approve. No live action.

The prior fixed rule requires the target's initial red-excess score <=8 on the first ten frames and three consecutive samples >=15, from a frozen rectangle. Registered absolute adds first-frame normalized cross-correlation with a development-only grayscale template, translation-only, threshold 0.65. Registered contrast compares target with neighboring patch and initial ten-frame baseline; require initial contrast <=0.015, fresh contrast change >=0.055 on three consecutive samples. Two oracle variants align using the *known transformation*, which is not available for deployment. Use half-resolution frames sampled on a grid. Identity fixed rule matched all 28 previous binary decisions and exact confirmation frames.

| Condition | Fixed absolute (observed / 12; false / 16) | Registered contrast (observed / 12; false / 16) | Registered contrast unresolved alignment (all 28) |
|---|---:|---:|---:|
| Identity | 12; 0 | 12; 0 | 0 |
| Dim (.55 gain) | 9; 0 | 12; 0 | 0 |
| Warm cast | 0; 0 | 12; 0 | 0 |
| Cool cast | 0; 0 | 12; 0 | 0 |
| +80 px shift | 3; 0 | 12; 0 | 0 |
| +8° roll | 12; 0 | 1; 0 | 23 |
| .85 scale | see full CSV | 0; 0 | 28 |
| Combined shift/roll/dim | 0; 0 | 12; 0 | 0 |
| Sudden red cast | 12; 16 | 12; 0 | 0 |

For sudden red after frame 66, absolute color incorrectly confirmed every original no-transition clip. Registered local contrast did not; the oracle-aligned contrast missed one of 12 transitions under that cast. This means the local contrast control helped on these particular simulations, not that it eliminates false approval. All five methods withheld confirmation in all 28 synthetic stale-patch cases (initial gate). The registered contrast detector also sees the unstable publisher-labeled episode at identity, so it does not solve stability or actual actuation. Oracle contrast retained 191/192 observed-transition condition instances and 0/256 no-transition instances across the 16 nonidentity, nonstale perturbations. Registered contrast retained 158/192 with 74 alignment unknowns across all 448 condition instances. These are repeated transforms of just 28 clips, not independent trials. Fixed absolute retained 142/192 with 16 false confirmations. No confidence intervals or generalization inference from these repeated conditions.

## B. Incomplete grasp: published sensor event audit

[SoTac pinned release](https://huggingface.co/datasets/Jingyi-Z/sotac/tree/7d1afea96bfa96290d339690c5440e67baa700fc), publisher-declared Apache-2.0. Card describes SO-101 teleoperation, 30 Hz aligned observations plus ~91 Hz tactile sidecars; tactile events auto-generated and human-reviewed. Publisher metadata records 20 reviewed red-cup episodes (pick up cup and place it on top of container), 15 success, two failure, three partial. Follow the [case-control freeze](study/GRASP_FREEZE.md), two development successes, held all five non-successes and first five remaining successes. Labels used to select balanced groups, so not a prevalence estimate. All twelve time-annotated records were available. The first top-camera video range request returned HTTP 503; no video was decoded, so the visual comparison was not run. No raw force recomputation, independent lift height, instrumented placement, or new hardware trial. The annotation audit is a fallback, not independent validation of outcomes.

| Source-provided fingertip event rule | Held success (5) | Held failed/partial (5) |
|---|---:|---:|
| Any contact onset | 5 | 5 |
| Two finger contact onsets within .2 s | 4 | 3 |
| Any grasp_stable | 5 | 5 |
| Two grasp_stable tags within .2 s | 4 | 4 |
| Slip/drop tag after first grasp_stable | 5 | 5 |

Pairs are two event timestamps, not proof of simultaneous force or sustained grip. Each source label describes a whole episode, including retries. All had later slip/drop tags, which may include intended release or transient events; we do not call all successes physically dropped. Episode 95 (publisher failure) has matched stable tags by 6.856 s, slip 7.308 s, and drop 7.319 s; one illustrative sequence, not proof of actual drop timing. These observations show why stable-contact or slip presence alone cannot be interpreted as final task success. They do not measure a grasp detector's accuracy, visual failure rate, or false-stop rate.

## Reproduce

Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, Pillow 13.0.0, FFmpeg 7.1.6. First reproduce the previous study's front range fetch and exact frame decode as described in its [reproduction instructions](../coffee-vision-indicator/#reproduce). Use the same run directory layout; previous front clips, masked frame maps, front frames, sparse MP4 files, prior held comparison, and frozen visual annotation CSV are needed. Previous wrist frames are not used by this stress test.

From repo root (assuming the previous run was made under run/):

    mkdir -p run/visual-robustness/study run/visual-robustness/results
    cp studies/visual-state-robustness/study/* run/visual-robustness/study/
    cd run
    python visual-robustness/study/stress.py
    python visual-robustness/study/evaluate_stress.py
    python visual-robustness/study/fetch_annotations.py
    python visual-robustness/study/evaluate_grasp.py

The optional SoTac video attempt uses prior range-fetch utilities and source tree/episode metadata; it was blocked before decoding, so not a dependency of the measured audit. See source pin and annotation hashes in [provenance](results/provenance.json) and [manifest](results/sotac-annotation-manifest.json). Per-condition events in [compressed CSV](results/stress_events.csv.gz), [summary](results/stress_summary.csv), [full counts](results/stress_results.json), and [grasp event table](results/grasp_audit.csv). Reran both aggregators; the four aggregate CSV/JSON files were byte-identical. Did not repeat entire video decode. No raw source videos republished.

## Next decision-changing comparison; not yet performed

One or two evenings: a known-size marker on the object or target, a side view with fixed height line and separate timing, and a fixed post-release stability window. Use existing footage with independent calibrated reference if available; otherwise arrange new physical trials separately. Freeze the camera and threshold rules; compare fixed ROI vs marker-aligned local contrast, and first stable-grasp tag vs marker-confirmed lift and two-second post-release placement. Use untrimmed attempts, intended object identity, real lighting/camera shifts, wrong target, hover, already-lit, drops, partial placements, and retries. Require >=20 independently confirmed failures spanning >=10 new runs and distinct camera setups before advancing. Count false approvals, premature stops, missed confirmations, unknowns, and delay at fixed elapsed times. CPU minutes to an hour for simple marker tracking, no paid training, no auto-stop. Stop if independent outcome, timing, or target identity cannot be established. A short clip of a marker crossing a known height is not itself proof of stable placement.
