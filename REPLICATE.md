# Try to change a result

Choose one question. Work in a fresh checkout and record the commit with `git rev-parse HEAD`. Start with the linked study's dependencies. Some commands recount saved data while others rerun a simulator.

| Question | Where to start | First check |
|---|---|---|
| Can shorter clips make a robot look faster? | [Measuring progress](studies/robot-progress/) | Run `python3 verify.py` inside the study folder. Compare original and reviewed time with all 151 successes held fixed. The checker verifies the arithmetic only. |
| Can an evaluator miss the better result? | [Marker evaluation](studies/marker-evaluation/) | Run `python3 verify.py` in the study folder. Compare the 24–23 recorded lead with 18–19 under a stricter cutoff. |
| When are reference marks worth the time? | [Marker placement](studies/marker-verification/) | Run `python3 check.py` in the study folder. Compare the three assumed workloads using the aggregate counts and elapsed seconds. |
| Does preventing a large aiming error guarantee more pickups? | [Grasp correction](studies/grasp-correction/) | Run `python3 verify.py` in the study folder. Compare the main pickup totals with the separate 55 mm test. The checker uses aggregate counts. |
| Can two visible marks catch parts that will jam? | [Camera clearance](studies/camera-clearance/) | Run `python verify.py` in the study folder. Compare the two camera rules at each tilt and inspect the 15 exact fits separately. |
| Does weight compensation help on the way down? | [B601 controller](studies/b601-controller/) | Run `python recount.py` in the study folder. Split the 72 pairs by weight estimate and direction. |
| Does an aligned approach guarantee insertion? | [SCARA](studies/scara-insertion/) | Run `python verify.py` on the CSVs. For a new simulation, follow the study instructions. |
| Could a clock guess success? | [ArmnetBench](studies/robot-judge-audit/) | Run `python verify_results.py` in the study directory. Compare the two-task subset with all eight tasks. |
| Which image goes with a command? | [Nightbench video boundary](https://github.com/H-Brian/nightbench/tree/main/experiments/video_boundary) | Run `python recount.py` there. Separate the forced drop from the public metadata screen. |
| Does an open gripper prove success? | [Shelf experiment](studies/completion-audit/physics/) | Install the study requirements and run `python checks.py` there. |
| Can a video model reject absent robot events? | [GAM timing](studies/gam-robot-timing/) | Run `python recount.py` on saved counts. For inference use the frozen fixture package; no weights bundled. |
| Can relative motion distinguish released objects from lowering? | [Drop timing](studies/gripper-drop-timing/) | `python recount.py results/summary.json`; see the frozen Godot CPU runner. |
| Can a second marker recover falls during a brief cover? | [Two gripper markers](studies/two-gripper-markers/) | Run `python recount.py --prior ../gripper-drop-timing/results/summary.json` for saved decisions or `bash rerun.sh` for both CPU simulations. |
| Does changing the time step affect release strategy? | [Three engines](studies/contact-grasp-insertion/) | Extract the trajectory archives as documented before running `python analyze.py`. |

## Share a result

[Open a GitHub issue](https://github.com/H-Brian/rumi-research/issues/new) with the study name, code revision, OS, package versions, exact command, input revision, expected count, and observed count. Describe what changed. Include the smallest shareable example and any skipped checks. Keep private recordings, identifying details, credentials, and machine paths out of the issue.

Use **recount** for existing rows, **rerun** for new execution of the same code, or **independent implementation** for a separate method. Say whether the evidence came from simulation, public recordings, or physical hardware. A result on a second simulation engine does not establish hardware performance. A mismatch is as useful as a match.
