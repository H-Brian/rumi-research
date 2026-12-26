# Articulated placement in PyBullet

Use Python 3.11 on Linux, PyBullet 3.2.7 and NumPy 2.3.5. A Python 3.11 wheel avoids compiling PyBullet from source. Run from this folder.

```sh
python -m pip install pybullet==3.2.7 numpy==2.3.5
sha256sum -c frozen.sha256
python verify.py
python bullet.py repeat.csv
python verify.py repeat.csv
cmp out.csv repeat.csv
```

The recount only needs the Python standard library. A fresh execution tests all eight controls before running the remaining 344 rows with two CPU workers. The first implementation passed all eight without tuning. Each row starts in a fresh simulation. The program uses the shared [cases](../cases.csv), [feedback rule](../protocol.py) and [scoring definitions](../PLAN.md). A signed positive correction is subtracted from target X. Sensed and applied values are in millimeters, rounded only for reporting.

## Model choices

A generated URDF has a fixed base, two rotating 280 mm links, a yaw wrist, a vertical slide and two sliding fingers. The dynamics engine integrates all six joints and the free 50 g cube. The program only resets joints at initialization, checks both finger positions against forward geometry and disables default motors. Every step applies a capped spring torque or force with an additional passive damping term. Gravity compensation covers the 300 g slide. The cube moves by contact alone.

The joint gains, force limits, commanded trajectory and mass geometry follow the original MuJoCo study. To approximate the three rotary armature terms, the corresponding links receive additional isotropic inertia. Parent joints can feel those added inertias, so this differs from rotor inertia on independent coordinates. Bullet uses explicit damping feedback, 100 solver iterations and no arm self-collisions. Each body receives the square root of the nominal friction so the Bullet pair product matches the desired value. A static box represents the floor. The jaw contact check queries Bullet's contact manifold from the just-completed step. None of these settings has been calibrated against a physical fixture.

The verifier checks all IDs, control outcomes, logical implications between stages, necessary endpoint conditions, correction magnitudes and matched inputs. Recounting endpoints alone cannot verify every time window. The simulation must run again for that.

## What changed

- Main grid. All 128 trials lifted and carried. Only 93 finished. All 64 lowered attempts passed the approach check, including 24 that failed to finish.
- Narrow opening. Lowering finished 8 of 16 centered attempts and 0 of 16 aimed 3 mm to one side. High release finished 9 of 16 in the offset group.
- Fixed correction. At each tested correction of 1, 2 or 3 mm, 8 of 16 placements finished. An exploratory split by initial orientation shows all eight starts at 0° finished and all eight at 15° missed at each correction.
- Feedback. With zero initial yaw, clean position feedback improved the result from 3 to 7 of 7. A +3 mm measurement bias changed 3 to 2, with two gains and three losses. The stress suite does not establish effectiveness at 15°.

A second complete run on the same Linux x86-64 machine, CPython 3.11.18, matched every output byte across 352 rows including controls. Both output files had SHA-256 `4c00ca21e830643ea3d6b9deb5660aec990921fe71a138ca9f9d6e14097e5bdc`. Stored positions and tilts are rounded to three decimals, sensor readings and correction commands to six. This comparison checks exported fields only.
