# Can a clear view confirm the coffee pod is in place?

H-Brian · Rumi Robotics · December 29, 2026 · Independent CPU simulation

**Check the pod before the lid hides it.** At a closed hinge, each of 11 simulated layouts gave exactly the same filtered 3D points with and without a pod. The lid check could be correct in both images while the task failed in one. This result applies to the points selected by these two methods. Other pixels or earlier frames may contain useful evidence.

[Interactive camera comparison](https://rumirobotics.com/coffee-lid/) · [Reproduce the comparisons](REPRODUCE.md) · [All attempted starts](starts.csv) · [Angle estimator](lid_angle.py) · [Research agenda](https://github.com/H-Brian/rumi-research/blob/main/AGENDA.md#verifying-generated-routines)

## Why move the gripper?

The [released ARISE Coffee_D1 workflow](https://github.com/YolandaXZhu/ARISE-harness/tree/25321016ead8a3d607062a7c2409e2833707318a/programs/mimicgen/coffee_d1) uses a simulated Panda to put a pod in a machine and close the lid. Its [visual check](https://github.com/YolandaXZhu/ARISE-harness/blob/25321016ead8a3d607062a7c2409e2833707318a/programs/mimicgen/coffee_d1/workflow/scripts/close_lid/verify_lid.py) selects pale points near the machine in two calibrated color and depth views. It calls the lid closed when their 95th percentile height is under 50 mm above the estimated rim. Parts of the gripper can enter that measurement. [MimicGen](https://github.com/NVlabs/mimicgen/blob/c0fbff22ba40060f05a917a80817f3f5c20731e7/mimicgen/envs/robosuite/coffee.py#L593-L635) checks the pod position and requires a hinge opening strictly below 15°.

In the [first comparison](rechecks.csv), we replayed the same recorded commands to the same end state and then either waited six seconds or lifted and turned the wrist for six seconds. The gripper disappeared from both full camera images after withdrawal. Segmentation only audited visibility. The camera tests received no object IDs or simulator state.

| Earlier comparison | Wait, called closed | Withdraw, called closed |
| --- | ---: | ---: |
| Good placement | 1/14 | 14/14 |
| Simulated stop, lid still open about 15.81° | 0/5 | 5/5 |

That movement removed 13 false alarms. It also hid a problem with the height rule. After withdrawal the obstructed lids measured only 44.7–45.3 mm. We used a soft hinge travel limit for every third planned scene after a 16° still exposed the risk. These five probes are exploratory. A correct open call while waiting might be caused by the hand.

## Can depth distinguish a small opening?

We [fixed the test](PLAN.md) and [fit settings](METHOD.md) before scoring another 12 starts. Eleven reached a completed placement. Using the same filtered points as the height check, we fit a plane and measured its tilt from horizontal. The guarded version defers if the estimate is within half a degree of 15° or if the fit fails its quality checks. This margin is a decision rule. It has no statistical confidence interpretation.

Each layout contributes eight [fixed-angle views](observations.csv) after withdrawal at 0°, 10°, 14°, 15°, 16°, 20°, 30°, and 60°. These are paired stills with the pod seated. No physics step occurs after setting the hinge. There are 55 open and 33 closed cases per depth setting. A review counts as undecided.

| Camera check | Open called closed | Closed called open | Sent to review |
| --- | ---: | ---: | ---: |
| Height | 22/55 | 0/33 | 0/88 |
| Tilt | 0/55 | 1/33 | 6/88 |
| Tilt with review band | 0/55 | 0/33 | 15/88 |
| Height, depth rounded to 1 mm | 22/55 | 0/33 | 0/88 |
| Tilt, depth rounded to 1 mm | 0/55 | 1/33 | 6/88 |
| Tilt with review band, depth rounded to 1 mm | 0/55 | 0/33 | 16/88 |

The height check accepted every 15° and 16° opening. The guarded check caught all 11 at 16°. It decided 73 of 88 original views and deferred one at 14°, eight at 15°, and six at 60°. Rounding the same images is a sensitivity check. Real depth cameras have other errors. Even a level lid read as 2.9° to 4.7° on original depth, so the fit has a bias.

Separately, all three rules called all 11 natural endings closed. For the missing-pod control, we set the hinge to 0° and moved the pod outside the scene without advancing physics. All 11 lid calls were still closed and the simulator rejected all 11 tasks. The filtered point hashes matched the seated 0° counterparts at both depth precisions.

## Did moving the gripper help the tilt check?

**A one-second wait gave the same tilt decisions as the six-second withdrawal.** In an [exploratory follow-up](FOLLOWUP.md) we replayed the original action streams on the same 11 layouts, first with ordinary physics and again with the 16° hinge limit in place throughout. We compared waiting against withdrawing after each replay. The lid settled at about 15.81° on the stopped runs. The controller could not replan around the stop. This tests resistance at the hinge without adding a visible obstacle.

| New layouts, counted as closed | Wait 1 s | Lift 1 s | Wait 6 s | Withdraw 6 s |
| --- | ---: | ---: | ---: | ---: |
| Height, good placement | 1/11 | 11/11 | 1/11 | 11/11 |
| Height, obstructed lid | 4/11 | 11/11 | 4/11 | 11/11 |
| Guarded tilt, good placement | 11/11 | 11/11 | 11/11 | 11/11 |
| Guarded tilt, obstructed lid | 0/11 | 0/11 | 0/11 | 0/11 |

There were no deferrals in these [timed checks](paired.csv). The gripper remained visible in every waiting view pair and one-second lift pair. At six seconds the moving branch had zero gripper pixels in both views. Pod and lid status stayed as intended at 20 Hz during all four branches. The one-second lift is a frame during motion. The high withdrawal is specific to a simulated Panda and should not be copied onto a physical arm.

Use the one-second stationary view as the next control. These observations give no reason to add the large withdrawal for tilt alone. They do not establish the minimum waiting time or show that a real robot can diagnose closure reliably.

## What counted

- The [authors’ table](https://github.com/YolandaXZhu/ARISE-harness/blob/25321016ead8a3d607062a7c2409e2833707318a/programs/mimicgen/coffee_d1/heldout.json) reports 493 successes in 500. Our selected replays test the camera decisions. They cannot estimate a replacement success rate.
- The first group used seven previous examples and the first eight published starts. The second used seeds 7100020–7100031, new to this comparison. Published outcomes were already known. Development used 7000000. Seeds 7100007 and 7100029 were published passes but stopped before motion locally because machine orientation was ambiguous. Neither was replaced. Four further completed runs in the second group differed in step count. The reasons remain unresolved.
- Before intervention the workflow exited through failure on 13 of 14 and 10 of 11 local simulator passes, respectively. On scene 7100035, for example, the camera said open while the hinge and pod satisfied the simulator. [ARISE pull request #1](https://github.com/YolandaXZhu/ARISE-harness/pull/1) proposes an optional display of these disagreements. It leaves the benchmark scores unchanged.
- The repeated stills, rounded depths, and follow-up replays share layouts. They are paired probes. In particular, the six-second ordinary withdrawal reproduces the filtered points used for the natural ending of each static series.

**Next test.** Compare a final lid reading alone with an additional view immediately after release, while the pod is visible. Include absent, offset, and subsequently displaced pods. Score against the final simulator state. Keep missing evidence as unknown and count any false declaration of success. A lid reading alone should never trigger a retry or certify the whole task.
