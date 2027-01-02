# Start here: reproduce a practical robot-learning result
[Rumi Robotics](https://rumirobotics.com/) studies how software can expand what robots learn, where they work, and how they help people. Pick a question below to reproduce a result. [Nightbench](https://github.com/H-Brian/nightbench) is our first product. The experiments here explore ideas that may never become toolkit features.

## Pick a decision
| Decision | Practical starting point | Evidence and limitation |
|---|---|---|
| Did the robot really speed up? | Run `python3 studies/robot-progress/verify.py` from the repository root. | [Check the counts and time budgets](studies/robot-progress/) for 350 attempts. These totals cannot establish output per shift. |
| Can stricter scoring reverse a ranking? | Run `python3 studies/marker-evaluation/verify.py` from the repository root. | [Recount approvals](studies/marker-evaluation/) across 350 recorded attempts. The script checks aggregate arithmetic. |
| Can rotation fool a placement check? | Run `python3 studies/marker-verification/check.py` from the repository root. | [Check the geometry and weighted rates](studies/marker-verification/). The images are synthetic and the clock is modeled. |
| When does an extra image help a retry? | Run `python3 studies/second-view/check.py` from the repository root. | [Matched changes](studies/second-view/) in four simulations. This checks the published arithmetic only. |
| Can two cameras share a positioning error? | Run `python3 studies/grasp-correction/camera_agreement.py` from the repository root. | [Four worked examples](studies/grasp-correction/CAMERA_AGREEMENT.md). One-dimensional arithmetic with a fixed or moving reference mark. |
| How far should the gripper move after a miss? | [Compare the two engines](https://rumirobotics.com/research/grasp-correction/) and [check the counts](studies/grasp-correction/). | Two simulations. Sliding landmarks can change which correction works best. |
| Does the workload matter? | [Move the slider](https://rumirobotics.com/primer/#workload-lab) then [recount the trials](studies/so101-workload/). | 625 published physical attempts. The timing assumptions are illustrative. |
| How much practice clears a target? | [Run the replay and separate checker](studies/useful-performance/). | Archived simulated collection time. Full time to a useful policy remains open. |
| Would a simulator change my choice of controller? | Run `cd studies/so101-ranking && python3 analyze.py` from the repository root. | [Fifty comparisons](studies/so101-ranking/). Published family counts leave uncertainty about the paired outcomes. |
| Will a correction survive a change of simulator? | [Compare five engines](https://rumirobotics.com/research/cross-simulator/) or run `python studies/arm-transfer/analyze.py` and `python studies/arm-transfer/check.py` from the root. | The five implementations split on 67 of 128 placements. Both commands use saved simulation outputs and the Python standard library. |
| Can I trust the pictures in my demonstrations? | [Nightbench Inspect demo](https://github.com/H-Brian/nightbench#run-nightbench-inspect) and [camera-read reproduction](https://github.com/H-Brian/nightbench/tree/main/experiments/camera_reads/) | Synthetic demo and public recording reads; not proof of task success. |
| Did the robot really release the object? | [Completion audit](studies/completion-audit/) and [marker placement check](studies/marker-placement-check/) | Engineered simulation; independent simulator state, not physical validation. |
| Does a new camera calibration generalize? | [Fixture calibration](studies/fixture-calibration/) | Archived and fresh paired simulation paths; improvement did not generalize consistently. |
| Does the simulator change the verdict? | [Benchmark time steps](studies/benchmark-deadlines/) and [passive insertion](studies/passive-insertion/) | Paired CPU simulator experiments; no claim of which engine best matches a physical robot. |
| How can I catch a near miss? | [Articulated arm and alignment](studies/scara-insertion/) | Check settled position after release across 128 simulated attempts. |
| Does lifting mean insertion will succeed? | [Contact-based grasp and insertion](studies/contact-grasp-insertion/) | 384 matched contact trials; clearance and release method matter; three engines, no hardware or learned policy. |
| Can a simple visual cue verify a button press? | [Coffee indicator](studies/coffee-vision-indicator/) | Published physical SO-101 recordings with publisher labels; not our own hardware test. |

## Reproduce in one evening
- **Browser, no downloads:** [interactive evidence](https://rumirobotics.com/research/interactive/) and [dataset diagnostic](https://rumirobotics.com/diagnose/). Inspect a result; do not interpret a clear report as proof a policy worked.
- **CPU, small installation:** [passive insertion](studies/passive-insertion/) — rerun the scorer on archived trajectory CSVs without installing physics engines, or run all three. It reports per-start outcomes, sanity controls, and time-step changes.
- **Existing LeRobot dataset:** [Nightbench Inspect](https://github.com/H-Brian/nightbench/blob/main/INSPECT.md) — run the synthetic demo first, then sample your own recordings. Do not remove flagged data before inspecting it.
- **Research method:** preserve the baseline, exact revision, inputs, thresholds, and per-attempt outcomes. Hold out fresh starts. Record misses and negative results.

Evidence labels: controlled simulation, published physical recordings (other teams' data), independent rerun tied to a specific artifact, or hypothesis. Repeatability on the same machine is not independent replication. No own physical robot trials have been claimed. [Curated highlights](https://rumirobotics.com/research/highlights/) · [Primer](https://rumirobotics.com/primer/) · [Research agenda](AGENDA.md)
