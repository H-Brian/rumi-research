# Does the two-marker placement check transfer to another simulator?
December 25, 2026 · H-Brian / Rumi Robotics · Cross-engine scripted simulation, CPU only.

## Findings
Paired the 100 original Stage B [MuJoCo 3.3.7 attempts](../marker-placement-check/) with 100 new PyBullet 3.2.7 DIRECT/TinyRenderer attempts. Identical seeds, command trajectory, camera configurations, marker geometry, 2ms physics / 10Hz RGB, and 7.5s horizon; distinct contact, constraint, integration, and renderer implementations. Native reference uses the prior lift, actual attachment, pad contact, pose, speed, and stability criteria. All 100 binary final truth labels agree: 30 successful (normal, recovery, occluded), 70 not. This does not establish equivalence of dynamics or real grasps.

| Engine / RGB | Control: object-only correct /30 | Control: object-only incorrect /70 | Extra wait correct /30 | Extra wait incorrect /70 | Two-marker correct /30 | Two-marker incorrect /70 | Two-marker provisional incorrect later revoked |
|---|---:|---:|---:|---:|---:|---:|---:|
| Archived MuJoCo / MuJoCo | 16 | 8 | 16 | 8 | 16 | 0 | 7 |
| New Bullet / TinyRenderer | 6 | 4 | 6 | 4 | 6 | 0 | 3 |
| **Same Bullet states / MuJoCo RGB only** | 14 | 8 | 14 | 8 | 14 | 0 | 5 |

The frozen two-marker rule removes the four Bullet final false approvals (all stuck grasps) without losing any of the six correct approvals relative to controls. However, 24/30 successes remain unconfirmed. The same Bullet trajectories rerendered using MuJoCo (no dynamic steps; identical sampled pose transforms, gripper motion, occluder, and configured camera transforms) recover eight correct approvals, without restoring false final approvals under the two-marker rule. That is evidence that the renderer/appearance setup is a major contributor to missed approvals, not evidence that minor physics differences are irrelevant. Rendering implementations and settings, including light model, differ; this is not a controlled test of lighting alone. The three two-marker provisional wrong approvals in new Bullet trials were late-disturbance cases subsequently revoked. No automatic stopping.

## Methods and caveats
One normal development smoke run and one renderer replay verified wiring; planned second dev config not run; no detector or threshold tuning. Frozen scorer is imported directly from earlier study. Native Bullet built from pinned source using GCC/G++ (Python 3.12); TinyRenderer CPU, 50 solver iterations, fixed constraint with maxForce 500; mark surfaces visual-only and transformed from the parent at each frame, gripper collision-free. Actual contact independent of RGB. Replayed object quaternions/positions, decoy, gripper, command, and screen in MuJoCo, using original virtual camera/light definitions. MuJoCo rendering control does not change Bullet truth. A single camera error, shared scripted constraints, repeated scenario types, different lighting model, and no real fingers or physical validation limit generalization. No training, no paid jobs.

## Reproduce
From repo root create a clean run directory and install dependencies described in prior study plus PyBullet==3.2.7. On Python 3.12 Linux a compiler may be required.
    mkdir -p run/marker-lift/study run/cross-simulator/study run/cross-simulator/results
    cp studies/marker-placement-check/study/*.py run/marker-lift/study/
    cp studies/cross-simulator-placement/study/*.py run/cross-simulator/study/
    cd run
    python marker-lift/study/unpack_logs.py ../studies/marker-placement-check/logs
    export PYTHONPATH=marker-lift/study
    python cross-simulator/study/unpack_logs.py ../studies/cross-simulator-placement/logs
    python cross-simulator/study/compare.py --split held

Or rerun native physics and renderer control in a fresh directory with the earlier MuJoCo reference logs unpacked:
    python cross-simulator/study/bullet_run.py --split dev --case normal --limit 1 --workers 1
    python cross-simulator/study/bullet_run.py --split held --workers 8
    MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=1 python cross-simulator/study/replay_render.py --split held --workers 8
    python cross-simulator/study/compare.py --split held

The raw archive includes native Bullet 2ms-derived outcome samples at 10Hz and pixel corners from Bullet and renderer-only replay; exact dense state path is simulated, not archived at every physics step. [Paired outcomes](results/held_pairs.csv), [summary](results/held_summary.csv), [decisions](results/held_decisions.csv), [raw logs](logs/manifest.json). Official [Bullet Quickstart](https://github.com/bulletphysics/bullet3/blob/master/docs/pybullet_quickstart_guide/PyBulletQuickstartGuide.md.html).

## Next
Fix calibration robustness before training or real automatic stops. Compare original 3-anchor calibration against a measured rigid multi-marker board with extra markers; measure true object/gripper position independently with ruler and synchronized side camera. Test real lighting and low resolution in held runs, report both false approvals and missed successes with no threshold tuning on held cases. Then test on contact-rich finger grasps, lifting, recovery, and insertion with independent support/contact checks; not a safety gate.
