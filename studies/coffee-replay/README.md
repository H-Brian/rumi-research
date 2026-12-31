# When should the camera check the coffee pod?

H-Brian · Rumi Robotics · December 30, 2026 · CPU simulation

[Original Coffee study](../coffee-lid/) · [Readings](evidence.csv) · [Recount](#recount-all-96-attempts) · [Simulator replay](#repeat-the-simulation)

**The extra 0.8 seconds changed 16 decisions.** In each case a pod that looked seated at 1.20 seconds was moved immediately after that image. Moving the check to 2.00 seconds changed the verdict from approval to review. At two seconds the lid was still open, around 120°. We staged the timing of those moves. This example tests the limits of a camera check. It does not establish a universal waiting time.

**Can the later check still be fooled? Yes.** In a separate simulation on layout 7201000 we moved the pod just after the two-second image. The lid then closed normally over the empty holder. The check approved the task. The simulator recorded a failure. This new case is outside the original table.

| Same layout | Pod reading at 2.00 s | Final lid estimate | Camera decision | Simulator result |
| --- | --- | ---: | --- | --- |
| Pod stays seated | Seated | 5.76° | Approve | Success |
| Pod moved just after 1.20 s | Too few points | 5.76° | Review | Failure |
| Pod moved just after 2.00 s | Seated | 4.60° | Approve | Failure |

The later image helps if the pod has already moved. If it can move again before the lid closes, a builder still needs evidence that covers that interval. A single staged counterexample demonstrates a blind spot. It cannot establish how often the problem occurs.

## Recount all 96 attempts

Download this folder or clone [Rumi Research](https://github.com/H-Brian/rumi-research) and open `studies/coffee-replay/`. The recount runs offline with Python 3.10 or newer and the standard library. The [simulator replay](#repeat-the-simulation) below is optional.

```sh
python3 -I -B recount.py
python3 -E -s -B -m unittest -v test_recount
```

[The readings](evidence.csv) cover 16 layouts, each with one successful placement and five staged failures. Rows within a layout share the same commands. Use the counts to compare checks on the same attempts. They do not estimate how often a real robot fails.

| Camera check | Good attempts approved / 16 | Failures approved / 80 | Failures rejected | Failures sent to review |
| --- | ---: | ---: | ---: | ---: |
| Final lid alone | 16 | 64 | 8 | 8 |
| Pod at 0.50 s and final lid | 10 | 20 | 40 | 20 |
| Pod at 1.20 s and final lid | 16 | 16 | 16 | 48 |
| Pod at 2.00 s and final lid | 16 | 0 | 16 | 64 |

The earliest check also rejected six successful attempts. At two seconds, 64 of 96 attempts still needed review. We chose that additional time after looking at development runs, specifically to follow the last staged shift. The original comparison used earlier views.

## What the camera knew

The clock starts with the first command to reopen the gripper. The simulation runs at 20 control steps per second. Each pod check combines color and depth readings from two fixed cameras. S means enough points at an acceptable height. H means a height outside the accepted range. U means too few suitable points. The [published insertion check](https://github.com/YolandaXZhu/ARISE-harness/blob/25321016ead8a3d607062a7c2409e2833707318a/programs/mimicgen/coffee_d1/workflow/scripts/insert_pod/verify_insert.py) supplies the signal.

The final lid check uses the [published tilt estimator](https://github.com/H-Brian/rumi-research/blob/79fc1203840797f1ac1fb51e2a40566b44d160c1/studies/coffee-lid/lid_angle.py) after one extra second of waiting at the end of the routine. A blank tilt or an estimate from 14.5° through 15.5° requires review. A larger tilt indicates open and a smaller tilt indicates closed. An open lid or H rejects. Otherwise, U or an uncertain lid goes to review. Remaining cases pass. A height alarm can come from an obstruction, so the rejection alone does not establish its cause.

The scorer uses only the coded view and estimated tilt. The simulator independently records the pod check and final hinge angle. Its [task condition](https://github.com/NVlabs/mimicgen/blob/c0fbff22ba40060f05a917a80817f3f5c20731e7/mimicgen/envs/robosuite/coffee.py#L593-L650) requires the pod check to pass and the hinge to be below 15°. The recount checks those labels and the trial list. Rerendering the camera measurements requires the simulator.

| Column | Meaning |
| --- | --- |
| seed, case, actions | Starting layout, intervention and SHA-256 digest of the recorded action array |
| view_10, view_24, view_40 | Pooled insertion signals at 0.50, 1.20 and 2.00 seconds |
| hinge_40 | Simulator angle at two seconds, for auditing only |
| tilt_deg, lid | Final camera estimate and its guarded verdict |
| pod, hinge_deg, success | Simulator pod check, final angle and final task outcome |

## Repeat the simulation

Use a separate Linux directory for the [pinned public Coffee study](https://github.com/H-Brian/rumi-research/tree/79fc1203840797f1ac1fb51e2a40566b44d160c1/studies/coffee-lid). Follow its [setup](https://github.com/H-Brian/rumi-research/blob/79fc1203840797f1ac1fb51e2a40566b44d160c1/studies/coffee-lid/REPRODUCE.md) through fetching the pinned dependencies. The example uses a CPU, Python 3.10, MuJoCo 2.3.2, and Mesa EGL. Allow several GB for dependencies and temporary files. Respect the [MimicGen research and evaluation restriction](https://github.com/NVlabs/mimicgen/blob/c0fbff22ba40060f05a917a80817f3f5c20731e7/LICENSE). Run only in simulation.

In Bash, start in this folder and set `SIM` to the absolute path of the prepared public study. The commands below generate one layout from scratch, check all six cases, and run the separate challenge.

```bash
set -eu
CHECK="$PWD"
OUT=$(mktemp -d)
cd "${SIM:?Set SIM to the prepared coffee-lid directory}"
. ./runenv
export PYTHONPATH="$PWD:$PYTHONPATH"
python collect.py src/arise "$OUT/starts" 7201000
LP_NUM_THREADS=1 python "$CHECK/verify_layout.py" "$OUT/starts/7201000.json" --all-cases --challenge
```

The replay resets each branch and runs the controller with recorded actions. It checks the action digest and initial state, the ordinary terminal state, camera codes, numerical estimates at the stored precision, and final simulator outcomes. If a check differs, investigate the versions, renderer, and commands. Preserve discrepancies. Repeat with seeds 7201001 through 7201015 to rerun the remaining layouts. The original 0.50 and 1.20 s reads and the supplementary 2.00 s read came from matched runs. This script reads them in one run per branch.

The ordinary case follows the original motion. The absent and beside conditions move the pod out of the scene or above a different part of the table after step 8. The shallow condition raises the holder floor by 16 mm as the fingers start opening. All 16 raised pods met the simulator's pod criterion but held the lid open. Shift and late move the pod after steps 15 and 24. These are interventions followed by simulated physics.

We regenerated the commands for seed 7201000 with the public harness and matched all six original cases from fresh resets. The remaining 15 layouts were checked from recorded measurements in this audit. The optional challenge moves the pod immediately after step 40. It tests whether a loss after the final pod image can still pass. Keep that extra case outside the original 96.
