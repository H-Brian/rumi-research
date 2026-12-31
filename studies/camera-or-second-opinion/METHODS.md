# How the comparison works

The [plan](PLAN.md) fixes the sample, questions, and decision thresholds. Its local hash was recorded before scoring. We knew the earlier audit and the size of each group when we chose the design. This is an exploratory follow-up. There was no external preregistration.

## Recordings and labels

We used Praveen Selvaraj, Lorenzo Uttini, and Ville Kuosmanen's [ArmnetBench](https://arxiv.org/abs/2607.24481) recordings of an SO-101. The [native release](https://huggingface.co/datasets/armnet/armnetbench_v01_lerobot_so101/tree/1db69c82b589c7172ee31a6b8f7ef58d1fc2c663) provides the task, policy, number of frames, and human outcome. The [RoboMeter export](https://huggingface.co/datasets/armnet/armnetbench_v01_robometer/tree/087b1d4f42a4e2df4ca79a191a943a4f756865e7) provides the paired videos. The camera files share a source ID. As in the [earlier audit](https://github.com/H-Brian/rumi-research/tree/56eeb2921217b49c1026de5979788f8666e16040/studies/robot-judge-audit), mapping across releases relies on order and agreement on task, policy family, and outcome for all 2,499 entries. For the selected clips we also require matching lengths. This is an inferred mapping. The export's own task and outcome must agree across all views. We use the export's front and top views, both at 20 Hz. This checks frame counts, not sub-frame synchronization.

We exclude teleoperation and suboptimal outcomes. For each task, each of seven robot control model families, and each outcome, sort the source IDs by the digest in the plan. Ranks 1–3 reproduce the earlier 84. Ranks 4–5 provide 56 further attempts. Equal numbers of failures and successes make errors easy to compare. The proportions would differ in use. The two sets share tasks, hardware settings, and some sessions. Each prediction excludes the entire evaluated policy family from training and every fresh example is held out of every fit. Only previously sampled reference examples train the logistic classifiers.

Each observation is the last decoded frame of a completed attempt. Some successes end at a human-marked cutoff. We do not give the models elapsed time, total length, metadata, gripper readings, or future images. The final scene can still contain clues from trimming, arm pose, or the workspace. Human labels describe the full attempt. The final frame alone may be ambiguous. We collected no new hardware trials, injected no faults, and did no independent relabeling. These data cannot establish when a robot should stop.

## Two distinct comparisons

1. **A builder's choice.** Compare a front-image classifier, that classifier with a second reader, and a classifier trained with both cameras. Each classifier uses the original 32 × 32 RGB features, with a separate fit per task. The two-view classifier gets twice as many pixels. It can change either decision. A second reader can reject an approval but cannot reverse a rejection. Report both kinds of error. Additional controls are the overhead classifier alone, requiring both classifiers to approve, and raising the front threshold from 0.50 to 0.60.
2. **Equal work for the second reader.** Keep the front classifier fixed. Have the same model examine either the front or overhead image under either a neutral or skeptical instruction. All four combinations get one global 512 × 512 RGB image and the same token count within each task. The reader sees neither the label nor the first score. Its role is to challenge a proposed pass by looking for visible failure. No conversation or exchange of explanations is involved. Requiring agreement is a strict rule. A false approval avoided by refusing every success is a poor trade.

The visual reader is Hugging Face's [SmolVLM-256M-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct/tree/d039ab0d4b9311b617e8ffec1d06c8464364aeb3). The [500M model](https://huggingface.co/HuggingFaceTB/SmolVLM-500M-Instruct/tree/753c1752602b5e739af7a7fa6947a635051897a3) is a sensitivity check. Both use the official 8-bit ONNX files, without fine-tuning, image splitting, or sampling. Resize each frame directly to a square using Lanczos interpolation and normalize RGB to [−1,1]. A single image occupies 64 tokens. The same chat template and task question follow the two eight-token instructions. The output is the difference of the first-token logits for space-prefixed Yes and No. Positive means Yes. This forced binary score is not calibrated confidence. Compare a uniform gray image under the same questions. The prompt and resizing choices can matter. We did not audit pretraining overlap.

The CPU runtime lacks the original signed-weight ConvInteger kernel. The loader translates the single patch-convolution weight and zero point by the same 128 into unsigned storage in memory. It checks every centered weight for equality and validates the graph. This leaves the quantized convolution's integer differences intact and does not change the downloaded files. The model-specific operations are in [reader.py](reader.py).

The second reader processes every attempt, even those rejected by the front classifier. This supports a standalone diagnostic of the reader. A deployed veto could skip negative first decisions. Both role prompts reuse the exact same image features in this experiment. For a single review we charge one image encoding plus that role's decoder call. Timing covers resizing and inference after loading. Reading video, initial model loading, and training are separate. Absolute times depend on hardware and load. The cheap classifier and language reader have different compute budgets. A different model, camera, task, or scoring rule could change the outcome.

## Reproduce

A standard-library recount uses the saved predictions. It checks the labels and decisions against the previous published score columns in [reference.csv](reference.csv), plus every reported confusion table, paired change, and advancement test.

```sh
sha256sum -c PLAN.sha256
sha256sum -c outputs.sha256
python compare_previous.py
python verify.py
```

For a full run use Linux, Python 3.12, and FFmpeg/FFprobe 7.1.6. Start from this directory in a clean copy. Allow space for about 105 MB of public tables and clips, both models, decoded images, and packages. Only the downloads require network access. Use a CPU and no paid API. Times will differ and floating-point results may vary across machines.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python get_inputs.py
python decode.py
python fit.py
python compare_previous.py
python review.py 256
python review.py 500
python analyze.py
python verify.py
```

[Data](data.json) and [model](models.json) manifests pin each input by revision, byte count, and SHA-256. The code checks before using downloaded files. [Integrity checks](integrity.csv) cover clip lengths and endpoint digests. [Classifier scores](logistic.csv), [256M responses](review256.csv), and [500M responses](review500.csv) contain the per-attempt evidence for [results](results.json). [Timings](timing.json) summarize the separate cost logs. Reference columns are extracted from the [published audit predictions](https://github.com/H-Brian/rumi-research/blob/56eeb2921217b49c1026de5979788f8666e16040/studies/robot-judge-audit/visual_predictions.csv). The original dataset and model cards declare Apache-2.0. The repository license covers our code. No source media, model weights, or private data are distributed.

## Related work

[Guardian](https://openreview.net/pdf?id=wps46mtC9B) compares camera views for failure detection. [ARMOR](https://arxiv.org/abs/2602.12405) refines robot failure assessments across rounds. [DVAR](https://arxiv.org/abs/2604.16987) uses adversarial review for video authenticity. Our test asks a narrower question about the errors a small second reader adds and removes from one existing classifier. The skeptical instruction is a lightweight adaptation. We did not run those three systems or test an interactive debate.

## Implementation checks

* We checked the official chat templates, both instruction lengths, and the Yes and No token IDs on both checkpoints. The ring prompt uses 98 tokens including the image. The basket prompt uses 96.
* All data and model inputs are pinned. The source tables and clips total 105,267,342 bytes. The model files and settings total 778,283,456 bytes. Across 280 clips we decoded 102,130 frames. Both views of all 140 attempts matched their expected lengths. No exact duplicates were found within a view in the full-size endpoints or the thumbnails. This check cannot rule out similar scenes or shared backgrounds.
* A separate Python recount uses only the standard library. A synthetic test with a deliberately changed aggregate count was rejected. On the first three real images the 256M model gave identical margins with one and two inference threads. The main run used two threads, once per encoded view, and shared the resulting image representation across prompts.
* The original execution used Linux x86-64, Python 3.12.16, FFmpeg 7.1.6, and the versions in [requirements.txt](requirements.txt). For a full rerun after package installation, `sh run.sh` performs the steps above. Use `python figure.py` after the recount to regenerate the error chart. Use a clean directory for a full run because it replaces derived outputs.
