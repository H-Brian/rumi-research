# Independent follow-on physics in Bullet

H-Brian · December 29, 2026 · Independent CPU study

## Scope and frozen setup

The hand and recorded motion come from CyberStudio by CyberOrigin. Only the receiving station is replayed in a second simulator. The program reads the fixed poses and velocities from `cases.csv` and the original mesh and target from the pinned local XML and reference data. It does not read camera scores, MuJoCo push outcomes or decision labels. Each eligible starting state receives both pushes regardless of any image decision.

The nominal integration step is 1 ms. The paired sensitivity check uses 0.5 ms. Both settings were fixed before running the study. The six control poses were run in each lane at each time step. One control at 1 ms failed. The standing disk with its axis along the push direction cleared the tall opening but reached 29.32 mm/s in the closing 250 ms, above the 20 mm/s limit. At 0.5 ms the corresponding peak was 16.96 mm/s. We retained the 1 ms measurements with this warning and gave the finer run priority for interpretation. We only added a dedicated alert to the control check so this discrepancy remains visible. The model and scoring criteria stayed fixed.

### Shared design

- Staging translation, rotation, linear velocity and local angular velocity are taken from the transferred pose. Bullet accepts world angular velocity, so the script rotates the initial angular velocity into the world frame. No new centering or settling step is inserted.
- The 50 g piece uses a convex hull of the supplied 98 vertices. The physical inertia about the symmetry axis is 2.09638221 × 10⁻⁵ kg m². The two transverse components start at 1.28819111 × 10⁻⁵ kg m², with the parallel mass distribution term adjusted by 0.05 × (thickness² − 0.024²) / 12 in SI units. Synthetic thickness changes preserve the diameter, mass and circular cross section.
- The table, roof, backstop and blade use the dimensions in the first simulation. A 100 g carriage slides on a prismatic joint. A torque-mode joint command applies the same position spring and velocity damper at each step. The applied force is limited to ±2 N. The blade advances under physics and stalls under load. The command rises 250 mm in 2.5 s, pauses, returns, and allows the same 0.5 s settling period.
- Gravity is 9.81 m/s². All surfaces receive sliding friction √0.8 to produce a Bullet pair coefficient of 0.8. The per-body spinning coefficient is 0.005 / (2√0.8) to target the original torsional coefficient using Bullet's pair combination. Rolling friction, restitution, and added body damping are zero. Bullet uses its native cone friction solver with 50 iterations and a residual target of 10⁻¹⁰. Its contact response and discrete position control are distinct from MuJoCo's implicit solution.
- The dynamic disk uses zero added collision margin. Bullet's mesh query returned 96 extreme vertices. Each was within 0.008 mm of a nearest supplied vertex across all 12 tested thicknesses. The two omitted vertices are the face centers. Bullet's boxes keep their internal 1 mm shape margin, with outer bounds at the intended dimensions. Edge rounding and solver differences matter near clearance limits.
- All contacts are checked at each physics step. Engagement requires a positive contact force or nonpositive contact separation, excluding residual cached contact points that are separated and unloaded. We record the largest reported overlap and any extra vertical intrusion of the raw mesh through the table. Overlap greater than 1 mm makes a trial a numerical failure. The field `passed_without_depth_check` is a sensitivity indicator only. It preserves every other test.
- The independent scorer transforms the original vertices every 5 ms. The whole disk must stay within ±120 mm laterally and avoid passing over the roof. Its rear edge must remain past 112 mm and its center speed must be at most 20 mm/s with its lowest point within 1 mm of the table for the final 250 ms. Crossing alone does not imply settling or lateral containment. Blank event times mean the event was not observed.

## Reproduction

We used CPython 3.11.18, PyBullet 3.2.7 in DIRECT mode and NumPy 1.26.4 on Linux x86-64. Use a dedicated Python 3.11 environment to keep the compiled dependencies separate from the image analysis environment. Place the original model and reference under `../inputs/pinch/`. Run the following in the directory containing this script and `cases.csv`.

```sh
python -m pip install numpy==1.26.4 pybullet==3.2.7
python bullet_station.py --workers 5
python bullet_station.py --workers 5 --half-step
```

The two invocations regenerate `bullet.csv` and `bullet_half.csv` with companion control files. Each row carries the starting UID and opening height in millimeters. To export a specific case for display add `--trace 239` to one invocation. The two NPZ files contain times, centers, rotation matrices, blade front, trailing edge, speed, contact flags and force. The two contact flags summarize each preceding 5 ms interval. Positions are in metres and time is in seconds. Results can vary across platforms and solver builds.

Source geometry and reference credit to [CyberStudio, by CyberOrigin](https://github.com/CyberOrigin2077/CyberStudio/tree/a2e99a60cf0aef9705c2c4a3762cd70fcf099c88/CyberAgent/cyberstudio/play/levels/pinch). The simulation uses a separate receiving fixture and also tests disks scaled along their local axis. See the source [notice](https://github.com/CyberOrigin2077/CyberStudio/blob/a2e99a60cf0aef9705c2c4a3762cd70fcf099c88/NOTICE).

## Run checks

Both tables contain 381 paired starting poses at each opening height, for 762 rows per step size. No numerical failures exceeded 1 mm. Maximum reported overlap was 0.123325 mm. The motor never exceeded its 2 N limit. A direct replay of UID 239 at both heights and both step sizes matched every field in the corresponding CSV rows.

| Poses and opening | 1 ms completed | 0.5 ms completed |
| --- | ---: | ---: |
| Prior transfers, 32 mm | 66/201 | 66/201 |
| Prior transfers, 70 mm | 164/201 | 150/201 |
| Thickness sweep, 32 mm | 120/180 | 120/180 |
| Thickness sweep, 70 mm | 180/180 | 180/180 |

All prior transfers crossed the tall opening at both steps. In the finer simulation 17 subsequently left the lane and 34 were classified as unsettled. Of 201 tall trials, 50 changed their completion verdict between the two Bullet step sizes, illustrating why counts alone can understate sensitivity. No low-opening verdict changed. The disk with thickness equal to the low gap completed in all 15 Bullet cases at each step size. This is a zero-clearance numerical condition. A physical build should allow a measured clearance margin.

Local run times including controls were about 65 seconds at 1 ms and 103 seconds at 0.5 ms using five CPU workers. The timing is hardware dependent.
