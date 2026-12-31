# Does adding four calibration reference markers improve the placement judge?
December 25, 2026 · H-Brian / Rumi Robotics · Paired image replays; CPU only.

## Decision: do not adopt the seven-marker fixture yet
Camera-center estimates improve, but recognition of real simulated placements is not reliably better. We kept the [prior two-marker clearance rule](../cross-simulator-placement/) and camera pose solver, intrinsics, and rejection thresholds unchanged. The expanded stepped fixture adds four known 64mm markers to the three original fixed references, all with -Y-facing normal. These are ideal, visual-only plates, not a physically built or calibrated board. See [frozen plan](study/PLAN.md). Multi-marker boards are established technique ([OpenCV documentation](https://docs.opencv.org/4.13.0/db/da9/tutorial_aruco_board_detection.html)); our question is the downstream decision, not a novel pose solver.

### Final two-marker object/gripper-clearance approvals
Both renderers receive the same Bullet trajectories. MuJoCo here is a renderer-only control; its dynamics do not run. Archived results reproduce the old Bullet and MuJoCo-RGB baselines exactly. Fresh result from 40 new native Bullet trials (4 new camera configs, distinct start seeds, same 10 scenario types) is separate, not pooled.

| Set | Renderer | Correct / successes, 3 → 7 anchors | Incorrect final / non-successes, 3 → 7 | Incorrect provisional later withdrawn, 3 → 7 |
|---|---|---:|---:|---:|
| 100 archived | Bullet | 6 → 12 / 30 | 0 → 0 / 70 | 3 → 4 |
| 100 archived | MuJoCo RGB | 14 → 14 / 30 | 0 → 0 / 70 | 5 → 5 |
| 40 fresh | Bullet | 6 → 4 / 12 | 0 → 0 / 28 | 2 → 1 |
| 40 fresh | MuJoCo RGB | 6 → 6 / 12 | 0 → 0 / 28 | 3 → 3 |

Scoring just original three references on the expanded images exactly matches the original board's final decisions in both sets/renderers. All six archived new Bullet correct approvals are normal/recovery in G2/G3/G6 (no losses). Both fresh lost approvals are F2-normal and F2-recovery. Occluded successes remain unconfirmed (ten archived, four fresh). No incorrect final approvals in either configuration with withdrawal requirement; provisional wrong approvals still happen, including under the expanded board. Small scenario count and shared cameras/trajectories mean this is not a real-world error-rate estimate. The control using object-only or half-second wait continues to approve incorrect placements; consult full decisions.

### Camera position is a surrogate, not the task outcome
Median Euclidean camera-center errors on matched frames where both methods have valid estimates (not independently sampled frames):

| Set | Renderer | Matched frames | 3 anchors → 7 anchors (mm) | Object-center error (matched, mm) |
|---|---|---:|---:|---:|
| archived | Bullet | 6221 | 36.34 → 8.08 | 26.97 → 24.59 |
| archived | MuJoCo RGB | 7201 | 17.87 → 4.91 | 16.50 → 19.16 |
| fresh | Bullet | 2460 | 30.60 → 12.10 | 24.87 → 27.73 |
| fresh | MuJoCo RGB | 3032 | 21.04 → 4.00 | 17.99 → 20.12 |

Object-error pairs may not be the same frames as camera-error pairs (see matched errors CSV for denominators). Fresh Bullet camera-valid frames fell from 2701 to 2461 of 3040, despite improved matched-frame median error. Exploratory same-image rejection diagnostic: 241 originally valid camera fits exceeded the unchanged 1.5px reprojection limit after adding markers, one invalid became valid. The lost final approvals were not missing camera fits: F2 final y estimates shift from ~0.065m to ~0.069m (target .030m, visual tolerance .036m). Native placements were within target. The frozen gate rejects the latter estimate. No thresholds changed.

### Exploratory diagnostic (after frozen primary result)
Substitute exact configured camera extrinsics only while using the same detected cube/gripper corners, not native cube location. Non-deployable oracle, not a new candidate. Fresh Bullet correct final approvals remain 4/12 on either original/expanded images, with zero incorrect final and two provisional wrong approvals. Fresh MuJoCo-RGB remains 6/12 with zero incorrect final. For F2 normal and recovery, exact-camera final estimated y=.067014m, z=.021228m, outside the .036m y tolerance around .030m. This is evidence the single-tag object pose estimates can be biased even with an exact camera. Original camera error happened to put these two estimates inside the gate; better camera location did not guarantee a better endpoint. Next test: compare a larger or multi-face known object marker layout and simple stereo/second side-view baseline with independent measured cube center/support check. Do not tune on the 140 prior paths; freeze and evaluate on new camera/lighting configurations. For actual contact-rich lift and insertion, remove the scripted weld proxy, compare real finger contact/support and controlled failure modes. No physical hardware trial yet, automatic stopping, or policy training.

## Reproduce
The previous [cross-simulator placement study](../cross-simulator-placement/) supplies native Bullet archived state and original corners; its [preceding marker placement study](../marker-placement-check/) supplies frozen scorer and renderer geometry. Install Python 3.12, MuJoCo 3.3.7, PyBullet 3.2.7, OpenCV contrib headless 4.12.0.88, NumPy, pandas, Pillow. CPU rendering used TinyRenderer, EGL Mesa llvmpipe (LP_NUM_THREADS=1), 480x360, 10Hz, 7.5s. 2ms native fresh Bullet physics. No purchased compute. Absolute camera intrinsics and marker positions are exactly known in simulator. Real-world boards/camera intrinsics require independent measurement; camera lens distortion, shadows, print size error, sensor noise, and actual grasp dynamics not tested.

From repository root in a clean environment:
```sh
mkdir -p run/marker-lift/study run/cross-simulator/study run/fixture-calibration/study run/fixture-calibration/results
cp studies/marker-placement-check/study/*.py run/marker-lift/study/
cp studies/cross-simulator-placement/study/*.py run/cross-simulator/study/
cp studies/fixture-calibration/study/*.py run/fixture-calibration/study/
cd run
python cross-simulator/study/unpack_logs.py ../studies/cross-simulator-placement/logs
export PYTHONPATH=fixture-calibration/study:marker-lift/study
export OPENBLAS_NUM_THREADS=1 MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=1
python fixture-calibration/study/unpack.py ../studies/fixture-calibration/logs
python fixture-calibration/study/evaluate_fixture.py --split archived --workers 8
python fixture-calibration/study/evaluate_fixture.py --split fresh --workers 8
python fixture-calibration/study/oracle_diagnostic.py --split fresh
python fixture-calibration/study/rejection_diagnostic.py
```
For native fresh trajectories and render reruns in a separate clean run directory, unpack previous archive, run `fresh.py`, then `render.py --split fresh --workers 8` and `render.py --split archived --workers 8`, then score. Scripts use the same solver and scorer, only board corners changed. Result archive stores new raw pixels' detected corners (not whole RGB movies) and fresh native state samples, links old originals. Round-tripped all 280 scoring inputs from compact archives exactly.

[Archived summaries](results/archived_summary.csv) · [Fresh summaries](results/fresh_summary.csv) · [Fresh matched errors](results/fresh_matched_errors.csv) · [Archived matched errors](results/archived_matched_errors.csv) · [Fresh oracle](results/fresh_oracle.csv) · [Raw corner logs](logs/manifest.json).

Images from the same F0-normal Bullet state at 5s:
| Original 3 reference markers | Expanded 7 reference markers |
|---|---|
| ![3 anchors](images/F0-normal-bullet-original.png) | ![7 anchors](images/F0-normal-bullet-expanded.png) |
