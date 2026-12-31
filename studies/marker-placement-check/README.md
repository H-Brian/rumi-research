# Can a marker tell a robot that it has lifted, released and placed the right object?

H-Brian · Rumi Robotics Research · December 25, 2026

**Decision: advance marker-based measurement to a controlled physical pilot, not automatic stopping.** A high-contrast fiducial can locate a known object without a learned model, but a marker alone cannot distinguish a placed object from one still attached to a gripper. A second marker measuring visible gripper clearance prevented eight false final approvals in a fresh simulation comparison. The same checker also withheld 14 successful placements and gave seven provisional approvals that later had to be revoked.

This is new original CPU-based **scripted simulation**, not an SO-101 or trained-policy trial. It follows [Visual-state robustness](../visual-state-robustness/). The reuse audit already documents completion checks, geometry, and near misses; detecting a fiducial or solving camera pose is not novel. We used standard [OpenCV ArUco methods](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html) and [MuJoCo 3.3.7](https://pypi.org/project/mujoco/3.3.7/). No paid model jobs or live Nightbench changes.

## What was independent

The renderer generated actual RGB images of white/black marker cells on the object's face and three fixed reference planes; OpenCV receives pixels, tag dimensions, and known anchor layout. It does not receive the simulated object or camera pose. We know camera intrinsics because a simulated pinhole camera with 42° vertical field of view was specified; a real camera must be calibrated. Marker ID 5 is the instructed cube; a visually similar decoy has ID 6. 

The independent reference is **native simulated state**, not a human video label, marker projection, scripted case name, or reward based on the detector. Physics integrates contacts/gravity at 2ms; a scripted mocap-weld constraint models attachment. The constraint is a deliberate grasp surrogate, **not** contact-based finger dynamics or a real grasp mechanism. For example, the stuck-grasp case commands an opening but keeps the simulated constraint active. This is an engineered observability failure, not a measurement of a real SO-101 fault. The cube can be at rest height with an active constraint. On actual release, contacts and free-body dynamics determine outcome. We measure intended object lift above 0.12m for 0.2s, then native support contact, position, orientation, speeds, and constraint inactive for two consecutive seconds. Reference status at 7.5s is the final label, even if an earlier status was valid. See [plan](study/PLAN.md) and [freeze](study/FREEZE.md).

Fixed nominal camera uses a pixel-estimated D0 pose; moving camera recalibrates per frame from >=2 static known anchors using SQPnP/LM, no hidden extrinsics. Marker pose uses known tag size, IPPE square with reprojection/physical-range gates, and known marker-to-body center offset. RGB is sampled at 10Hz. Visual lift threshold .125m for three frames, then the commanded-open bit and geometric target tolerances. Dwell requires 21 consecutive valid samples spanning 2s plus positional spread <=.020m. Unknown alignment/marker signal resets. An "actual release" gate uses the simulator constraint state **only as a diagnostic oracle**, not as a deployable signal.

## Stage A — single marker plus static references

Two development configs (20 attempts), then ten held configurations (100 attempts), one randomized start per scene paired across ten scripted case types. Camera position, real rendered angle, roll, lighting, and some mid-episode camera/light changes vary, not independent physical trials. Held truth: 30 successful (10 normal, 10 recovery, 10 intentionally occluded) and 70 non-successful (10 each wrong object, short lift, hover, near miss, high/off-target release, stuck grasp, late disturbance). Late disturbance at 6.05s pushes a previously stable cube away after some confirmations. Development-only modifications ensured actual screen occlusion and clear late disturbance; thresholds frozen before held.

| Method | Ever approved successes /30 | Ever approved non-successes /70 | Final approved successes /30 | Final approved non-successes /70 |
|---|---:|---:|---:|---:|
| Grasp command alone | 30 | 70 | 30 | 70 |
| Open command alone | 30 | 60 | 30 | 60 |
| Fixed camera snapshot | 10 | 9 | 4 | 4 |
| Fixed camera dwell | 4 | 6 | 4 | 4 |
| Recalibrated camera snapshot | 20 | 20 | 18 | 10 |
| Recalibrated camera dwell | 18 | 19 | 18 | 10 |
| Recalibrated dwell + actual-release oracle | 18 | 9 | 18 | 0 |

Among 7,600 held frames, fixed camera position was estimable in 7,088 and recalibrated position in 7,152. Conditional on estimates, median absolute height errors were 29.5mm and 5.3mm; median horizontal Euclidean errors 48.4mm and 9.9mm, respectively. Different available frame sets, not matched-error claim; both have misses and planar-pose ambiguity. All ten stuck cases achieved board-aligned visual dwell yet never actually released; all ten occluded real successes in the simulator remained unconfirmed. Nine late-disturbance cases were initially approved by recalibrated dwell then withdrawn. The actual-release oracle removes stuck confirmations but does not guarantee later stability. The difference between a first confirmation and final decision is essential; no automatic-stop claim.

## Stage B — visible gripper retreat against an extra-wait control

Adaptive **separate follow-up** after Stage A results. A second marker ID 7 on the gripper crossbar provides a directly observed clearance measurement: gripper marker center at least 0.14m above intended object's estimated center, throughout the same 2s dwell. This tests visible withdrawal, not actual supporting contact or gripping force. The threshold was fixed before held Stage B, on two fresh development configurations. Compare on *identical* Stage B RGB images: original board-aligned dwell, simple elapsed wait of 0.5s after open command before beginning dwell, and observed clearance. The Stage B scene has changed (another tag), 10 fresh camera setups, new randomized seeds, and the same ten case types; do not pool the two studies as independent physical trials. [Follow-up plan and freeze](study/RETREAT_PLAN.md).

| Method | Ever approved successes /30 | Ever approved non-successes /70 | Final approved successes /30 | Final approved non-successes /70 | Median first approval delay on confirmed successes vs first true stable |
|---|---:|---:|---:|---:|---:|
| Object marker dwell | 16 | 16 | 16 | 8 | 0.178s |
| Extra wait + dwell | 16 | 8 | 16 | 8 | 0.478s |
| Object + gripper clearance dwell | 16 | 7 | 16 | 0 | 0.278s |

All 8 paired final changes from original to clearance are stuck-grasp non-successes becoming unconfirmed; **the 16 approved successes are exactly the same episodes**. Eight normal and eight recovery attempts confirmed; ten simulated occluded successes and four other successes remained unconfirmed. In the ten stuck cases, end-frame estimated clearance ranged ~51–98mm, compared with ~258–310mm in the nine normal cases with both tags visible. Across all frames 6,473/7,600 clearance estimates available. At the end, two-tag method had 26/100 missing-pose unknowns vs 17/100 for object-only (includes deliberately occluded successes and missing gripper in high drops); other withheld cases are not necessarily failures. 

Seven late-disturbance non-successes received provisional clearance confirmation while the cube was actually stable and later had it revoked. The extra wait happened to avoid triggering before this particular scripted disturbance but still approved eight stuck grasps. Thus the marker adds evidence beyond delay, yet longer observation remains relevant. A delayed disturbance can occur after any predetermined interval. No statistical claims about field failure rates or perfect accuracy.

Development example, same task and time (5 sec), rendered RGB:
 
| Normal placement with gripper away | Stuck-grasp proxy: cube appears placed, gripper remains |
|---|---|
| ![Normal](images/Gdev0-normal-5.0.png) | ![Stuck grasp](images/Gdev0-stuck_grasp-5.0.png) |

## Reproduce and inspect

Python 3.12.16; tested MuJoCo 3.3.7, OpenCV contrib headless 4.12.0.88, NumPy 2.3.5, pandas 2.2.3, Pillow 13.0.0; CPU Mesa llvmpipe (LLVM 19.1.7, Mesa 25.0.7). OpenCV wheel metadata requests NumPy <2.3; tested environment already had 2.3.5 and the wheel worked. A compatible NumPy 2.2.x is preferable for a fresh install; exact byte identity is only expected on matching versions and renderer. Use a clean environment with MuJoCo, OpenCV contrib headless, NumPy, pandas, Pillow, and EGL/Mesa (or adapt to supported renderer). No GPU or training. Each stage rendered 9,120 images including development (480x360). Used three independent CPU rendering processes; 100 held runs in about one minute of wall time per stage in this environment, hardware dependent. Exact raw per-frame observations (pixel corners and reference state) are gzip JSONL, partitioned by configs in [logs](logs/manifest.json), no raw input footage needed.

From repository root, use an empty run directory:

    mkdir -p run/marker-lift/study
    cp studies/marker-placement-check/study/*.py run/marker-lift/study/
    cd run
    python marker-lift/study/unpack_logs.py ../studies/marker-placement-check/logs
    python marker-lift/study/evaluate.py --split dev
    python marker-lift/study/evaluate.py --split held
    python marker-lift/study/retreat_evaluate.py --split dev
    python marker-lift/study/retreat_evaluate.py --split held

For fresh end-to-end native simulation in another run directory instead of unpacking, execute in order:

    MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python marker-lift/study/run.py --split dev --workers 3
    MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python marker-lift/study/run.py --split held --workers 3
    MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python marker-lift/study/retreat_run.py --split dev --workers 3
    MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python marker-lift/study/retreat_run.py --split held --workers 3

Then score. Scripts write the results under the run directory; see [Stage A](results/held_summary.csv), [Stage B](results/retreat_held_summary.csv), marked raw per-episode decisions, and source logs. Four representative native renders/observations rechecked end to end and all four per-split aggregate sets rescored (see [replay](results/sample_replay.json) and [hashes](results/aggregate-hashes.txt)). Camera validation only applies to the engineered renderer, lighting, simple objects, and known markers; no independent human/physical device evidence.

## Next decision-changing pilot on real hardware (not performed)

Print standard markers at known size on a rigid test cube, gripper, and reference board; calibrate a real camera or two, using measured anchor positions. Use a separate side-view height reference and synchronized target-pad switch/scale or independent support sensor to verify lift, intended object fully released and supported. Collect untrimmed recordings with explicit correct-object labels, deliberate near misses, wrong-object pickup, low lift, caught/partially held object, recovery, and post-release disturbance; vary actual lighting/camera pose, including obscured tags. Keep motion and stop logic unchanged. Freeze marker and delay rules with development data. Hold >=10 distinct physical runs and >=20 independently verified failures, compare one-marker, extra wait, two-marker (and independent support cue) at fixed elapsed times. Log initial and revoked approvals, time until verified stability, misses, and unknowns. CPU minutes to an hour of offline tracking per small batch. Stop if synchronization, target identity, or independent outcome is unobservable. Zero false final approvals in a scripted simulation is not sufficient evidence for live automatic stopping.
