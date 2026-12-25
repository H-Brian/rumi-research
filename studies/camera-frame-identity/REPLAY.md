# When two camera frames have one timestamp

Rumi Robotics • Reproduction guide • 25 December 2026

This is a selected case study of Onol's NERO Cup Policy archive. The publisher flagged a repeated wrist timestamp and supplied a clock correction for episode 007. The prior Nightbench experiment stopped at the time index. This follow-up tests which picture reaches the model, and whether it changes predicted robot commands. The [study](README.md) reports the outcome. No upstream change, robot run or publisher training run is implied.

## What to reproduce

Run from a fresh unpacked copy on Linux with Python 3.12, an FFmpeg installation with shared libraries compatible with TorchCodec 0.10, and about 10 GB free. The test used CPU wheels, PyTorch 2.10.0, LeRobot 0.4.4, PyAV 15.1.0, TorchCodec 0.10.0 and the archive's versions of the required export dependencies. The Linux host provided libavcodec 61. A full rebuild needs network access for setup and several minutes of CPU time. On the test host the saved-image conversion took about six minutes, the streaming and adjusted paths about a minute each, and the other 19 recordings about four minutes together. Some runs overlapped, so these are approximate wall times, not a speed comparison. No paid API, token or robot connection is needed. Do not use optimized Python mode because it skips the assertions.

To check the included evidence offline, use Python with NumPy installed.

```sh
sha256sum -c bundle.sha256
python tests.py -v
```

To repeat the full experiment, inspect the scripts, then run the following in a fresh folder.

```sh
sh setup.sh
# Review the pinned publisher scripts in work/pipeline before executing them.
sh rebuild.sh
```

The setup downloads a 3.10 GB set of MCAP recordings plus metadata and the relevant source snapshot. The downloader checks all 77 file digests. The rebuild calls the retrieved publisher alignment, writer and verification code locally with Hugging Face offline mode. It creates large temporary and derived files under work/ and replaces the result JSON in the working copy. Keep that folder private. Keep the original revision for comparison. The package excludes source recordings, individual images, camera identifiers, model weights and third-party code. If the revision becomes unavailable, do not substitute another snapshot silently.

## What each step checks

1. **Order.** order.py recomputes the publisher's 71 wrist correction keys from the hardware metadata. It tests whether record order and the closest recorder receipt agree with the header join on 498 unique timestamps. Both tests support the order of the disputed pair. The two header values alone cannot establish the mapping.
2. **Production paths.** launch.sh calls the archive's convert_session.py on the whole selected episode, once with the default saved PNG path and once with --stream-images. Both use the published selection's ros1_nearest mode and 80 ms tolerance, 30 Hz, 30 ms state gap and minimum 30 rows. This intentionally overrides the CLI's default causal alignment mode. Nearest matching can use later samples. This is an offline prediction test.
3. **Alternative.** alternate.py applies the supplied correction map, starting at zero-based wrist position 429, to an in-memory message view on both passes. It removes that already-applied map from the second lookup. The original header at position 428 is left alone. No source file or other camera changes. An initial attempt that projected only position 429 mixed raw and corrected lookup keys and tripped the stream reader's ordering check. It contributed no results. Projecting the full post-jump wrist sequence kept the same aligned times and avoided that inconsistency. This is a diagnostic alternative, not a general-purpose repair.
4. **Readback.** verify_writer.py runs Onol's verify_export.py with LeRobot and TorchCodec against each route's own reference. observe.py checks all 501 numerical rows against the alignment, hashes the 500 distinct source pictures after preprocessing, recovers the identity used at each step and checks a separate H.264 encoding against the actual wrist video at every frame. Re-encoding matters because a lossy frame can be closer in RGB error to the wrong source. readback.py additionally calls the training dataset by index on rows 430–433, checks both action and state, and compares the pixels to sequential PyAV decoding. compare.py checks other views and labels across routes.
5. **Other episodes.** background.py uses the same publisher stream loader, alignment, validity rules and image preprocessing on the other 19 recordings. Their wrist headers are unique. It writes just the wrist videos using the LeRobot H.264 settings (GOP 2, CRF 30, YUV420P) and keeps the aligned state, action and image features locally. This shortcut was checked against all three complete episode 007 exports. The other 19 episodes were not repackaged as full three-camera LeRobot datasets.
6. **Learning.** learn.py uses all 54 joint positions and a 16 × 12 grayscale wrist picture to predict the command 200 ms ahead as a change from current position. For each holdout it trains on the other 18 comparison recordings plus one version of episode 007. The three fits differ only in the image data from that episode. No clock, source ID or future input is given to the learner. The fixed ridge penalty is 1 on the sum of squared errors, with an unpenalized intercept. The primary score averages absolute error over joints, time, then recordings, giving each recording equal weight. Positive reduction means the alternative did better. validate_fit.py checks a full fold by a separate least-squares solve.
7. **Sensitivity.** Repeat before compression and with episode 007 alone for training. The descriptive second model in retrieve.py finds the closest wrist picture and follows its recorded command six steps later. Its exact command selections test whether the changed observations actually win a lookup. It cannot overturn the primary decision.

## Catch the disagreement directly

After rebuilding, run the regression check below on the two traces of the same recording. These traces use the exact source pixel identities from before video encoding. They remain under work/ and are not distributed.

```sh
python identity_guard.py work/saved/private.json work/stream/private.json
```

The archived version intentionally produces exit code 1 on this check, with rows 431 and 432. Comparing either trace to itself exits 0. Treat a differing grid or unresolved source as a separate error. A general implementation should store the camera and original record position in the audit and use that identity when reading pixels, independent of the timestamp used for alignment.

## Evidence and limits

The advance rules are in PLAN.md. SECONDARY.md dates the added retrieval analysis relative to the exports. Their checksums document local versions, not public preregistration. The tests share one affected recording and the folds overlap. The observations cannot support population-wide confidence intervals, natural failure rates, claims about larger policies or changes in physical task success. The decision threshold is an engineering filter. A null result cannot rule out other effects.

- results/order.json contains the post hoc hardware and order checks.
- results/export.json gives record positions, reuse, timing, verifier results and decoded-frame comparisons.
- results/learning.json gives all four ridge comparisons and the per-recording errors in radians.
- results/retrieval.json gives the image-only model's decision counts. All position numbers start at zero.

## Sources

[Onol NERO archive](https://huggingface.co/datasets/Onol/nero-raw-cup-policy) · [LeRobot v3 format](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) · [LeRobot 0.4.4](https://pypi.org/project/lerobot/0.4.4/)

Pinned Onol revision `9425d89deaa40a610833f997dd2734285fa272a7`

- [Training selection](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/training_selection.json) and [recording hashes](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/nero_archive_manifest.json)
- [Episode warning](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/raw/episode_007/metadata.json) and [corrections](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/raw/episode_007/camera_clock_corrections.json)
- [Clock fitting](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/pipeline/data_pipeline/camera_clock.py) and [time lookup](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/pipeline/data_pipeline/align_episode.py#L29)
- [Equal-time replacement](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/pipeline/data_pipeline/alignment.py#L19), [PNG selection](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/pipeline/data_pipeline/align_episode.py#L122) and [stream cache](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/pipeline/data_pipeline/mcap_io.py#L91)
- [Dataset writer](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/pipeline/data_pipeline/export_lerobot.py) and [publisher verification](https://huggingface.co/datasets/Onol/nero-raw-cup-policy/blob/9425d89deaa40a610833f997dd2734285fa272a7/archives/20261021T091102Z-34ffb8c160/pipeline/data_pipeline/verify_export.py)
