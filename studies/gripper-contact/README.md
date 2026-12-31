# Can the gripper tell when both fingers are pressing?

**December 25, 2026 · Published SO-101 recordings · Offline prediction**

[Plain-English brief](../../briefs/gripper-contact.md) · [Decision rule](PLAN.md) · [Scoring code](study.py) · [All results](results.json) · [Fingertip checks](raw.json)

A simple rule based on how far the gripper closed scored **91.1% balanced accuracy**. Neither the difference between requested and actual opening nor the small learned model improved on that average. The position rule still falsely signaled two-pad load in 1,657 of 6,633 negative cup frames. Treat it as a way to find footage for review. It cannot confirm a secure grasp, a release, or safe pressure.

## Why this test

[ExTra](https://arxiv.org/abs/2612.24864) uses joint motion and motor effort to estimate contact-related corrections. We tested a cheaper signal available in ordinary motion logs. This is a different method and endpoint. We did not train a robot policy, replicate ExTra, or run our own hardware. Physical fingertip pads were on the original robot. Removing their readings from a model cannot establish what a bare gripper would do.

We used [SoTac](https://huggingface.co/datasets/Jingyi-Z/sotac/tree/7d1afea96bfa96290d339690c5440e67baa700fc), collected by Jingming Zhang, Jingyi Zou, and Yuzhou Wang. The [publisher](https://huggingface.co/datasets/Jingyi-Z/sotac/blob/7d1afea96bfa96290d339690c5440e67baa700fc/README.md) describes curation and removed faults. We verified the [annotation file](https://huggingface.co/datasets/Jingyi-Z/sotac/blob/7d1afea96bfa96290d339690c5440e67baa700fc/annotations/episode_annotations.json) and the mapping of 163 unique raw IDs. Of 63 reviewed recordings, 57 were labeled successful, three failed, and three partial. One hundred lacked reviewed outcomes. We used episode 0 for setup and excluded it from every fit and test. All remaining recordings have sensor data. The 62 remaining reviewed examples are a sensitivity check. No outcome or event annotations enter the predictor.

## How we scored contact

For each pad, sum the 52 normal-axis values, retaining the original stored scale. Define a positive row when **both** sums reach 1.0 at that row and the previous one. Other rows are negative even if one finger touches, the signal is weaker, or contact just began. We make no conversion to physical force. These are independent sensor readings relative to motion inputs, with an operational threshold chosen for this study. They are not human judgments of secure contact.

At 30 Hz we excluded the first four rows of each recording to build histories. Hold out one complete object family at a time, including both rubber colors together. Fit only on the other two families. Score 54,338 rows, with 13,741 positives and 40,597 negatives. Balanced accuracy averages the proportion of positives detected and the proportion of negatives rejected. The last column weights the three families equally.

| Rule | Foam, 70 recordings | Rubber, 72 | Cup, 20 | Mean |
|---|---:|---:|---:|---:|
| Always negative | 50.0% | 50.0% | 50.0% | 50.0% |
| Measured opening | 93.2% | 93.4% | 86.6% | **91.1%** |
| Previous requested opening | 93.8% | 92.6% | 85.5% | 90.6% |
| Measured minus requested | 91.0% | 82.9% | 85.1% | 86.3% |
| Trees using measured motion | 88.7% | 90.7% | 76.1% | 85.2% |
| Trees using motion and commands | 92.4% | 87.9% | 87.4% | 89.2% |

The three simple scores use the median of three readings. The requested opening is lagged one row in each comparison. Choose the threshold maximizing training balanced accuracy, grouping ties. The additional models use 64 extremely randomized trees, minimum leaf 25, balanced class weights, and seed 25. They see five measured positions and changes, with four earlier commands, changes, and gaps added to the second model. No current or future command, camera, task, outcome label, clock, or touch reading is an input. We did not measure hardware response latency or establish that one row is the ideal lag.

**Advance rule missed.** Neither candidate added five percentage points over the strongest baseline. The gap and combined model respectively called 24.0% and 23.6% of negative cup rows positive, above the 10% ceiling. Across all frames, the combined model reduced false positives from 4,428 to 3,458 compared with position, but increased missed positives from 656 to 1,756. Changing the reference cutoff to 0.5 or 2.0 did not reverse their pooled ranking. On reviewed episodes alone the position rule had 86.2% pooled balanced accuracy, compared with 92.2% pooled across all episodes. Review coverage differs by object and session.

## Holding is easier to score than changes

Match predicted and reference changes of the same type within six nominal frames (200 ms), closest first, one to one. The position rule matched **146/299 onsets** and **133/299 releases**. It emitted 38 extra onsets and 59 extra releases. Among matches the median signed offset was one frame early for onset and one late for release. Median absolute difference was two frames for each. The timing refers to the recorded load rule.

[Additional checks](SECONDARY.md) · [Results](secondary.json). Short threshold crossings add difficulty. Of 299 complete intervals, 49 lasted a single scored row. Looking only at the longest complete interval of at least half a second per recording left 156 recordings. Both boundaries matched in **88/156**, with 117 starts and 115 ends matched separately. This analysis followed the primary results.

For 123 negative frames across 35 recordings the previous requested opening was at most 5. Position still called 113 positive. Even more than six frames away from any positive row within the scored sequence, it called 38/39 of these frames positive. This small subset is a stress test, not an estimated empty-grasp rate.

## Can motion distinguish higher loads?

Among true positive rows only, predict whether the smaller pad sum reaches the upper quartile from the training families. The combined tree model scored 66.1% on foam and 67.8% on cup. With rubber held out, none of the 6,366 positive rows reached the training cutoff of 11.2, so balanced accuracy was undefined. The 70% rule with both classes present in each family failed. Relative load is different from excessive force. The data do not establish damage limits, slip, failed pickups, or whether an automatic stop would help.

## Verification and reproduction

We compared four evenly spaced recordings per task, including the setup example, with the publisher’s faster raw stream. All 4,549 nonzero pad arrays matched all 156 components at recorded precision in their own stream within 100 ms of nominal time. All could also be matched in nondecreasing order allowing repeated readings. Only 708 arrays had a unique raw match. This checks consistency across two representations of the same sensors. It cannot establish exact event time or independent physical truth. [Raw check](raw_check.py)

From this directory use Python 3.12 on Linux with the pinned packages. Run in a clean copy and keep assertions enabled.

```sh
python3.12 -m venv work/venv
. work/venv/bin/activate
python -m pip install -r requirements.txt
python check.py -v
sh reproduce.sh
```

The final command checks the plan digest, downloads and verifies 52 [pinned inputs](sources.json) (32.8 MB), reruns all fits, checks the raw arrays, independently recounts the simple classifiers, and compares all three result files byte for byte. It takes about a minute of CPU wall time with cached inputs here. No credentials, camera footage, weights, or robot are needed. Do not set SOTAC_ROOT unless reusing a local cache. Source data retain the publisher’s terms. Only aggregates and source references are included.

The holdouts share a robot, and operators or collection conditions can overlap. Consecutive rows are correlated. The published set is selected and has only three object families. These comparisons do not establish a population error rate. A useful next test would include blinded empty closures and actual object holds at matched openings with separate load measurements.
