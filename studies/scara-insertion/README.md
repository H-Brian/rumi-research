# Can a robot look lined up and still miss?
26 December 2026 · Rumi Robotics · MuJoCo simulation

A 40 mm cube has just 2 mm of room per side in a 44 mm opening. We aimed a simulated SCARA arm 3 mm off center. In all 16 lowered attempts the cube looked close, level, and low enough before release. Every one stayed caught at the opening. The center finished 126–129 mm above the floor. A successful placement would sit at about 20 mm.

**Check the object after release.** Measure both height and distance from the target. In one follow-up trial the cube reached floor height but ended 42 mm sideways, outside the scoring area.

| Opening and target | High release | Lower first |
|---|---:|---:|
|60 mm, both offsets|32/32|32/32|
|44 mm, centered|16/16|16/16|
|44 mm, 3 mm off, 240 Hz|5/8|0/8|
|44 mm, 3 mm off, 480 Hz|8/8|0/8|

All 128 lifted and carried. 109 finished. Of 64 matched pairs, 51 tied and 13 favored high release. Three high-release verdicts changed with physics rate. A high drop is sensitive to the simulator and is no hardware recommendation.

## Can a small correction help?
After the main run we tested a scripted correction toward center during descent, keeping the same 7.5 seconds. The 16 difficult starts scored 0/16 at zero correction, 15/16 at 1 mm, 16/16 at 2 mm, and 16/16 at 3 mm. The zero rows repeat the main baseline. These are 48 additional settings. The arm knows the direction of error in advance. No sensing, learned policy, or automatic recovery was tested.

## Method and replication
The [earlier rig](../contact-grasp-insertion/) supplied the factors. This is a new model and scoring implementation. Two 280 mm rotating links, a rotary wrist, and vertical slide move two independently driven jaws. Joint servos have force or torque limits. A 50 g free cube moves by contact alone. Link geometry is simplified and contact settings are uncalibrated. No SO-101, physical trial, or second engine here. The deterministic counts describe this grid only.

Each physics rate crosses width 44/60 mm, starting yaw 0/15 degrees, source x shift 0/4 mm, friction 0.35/0.8, commanded x offset 0/3 mm, and high/lowered release. At 20 Hz we require lift above 170 mm, carry within 30 mm of target above 170 mm, then six final samples below 65 mm, within 30 mm horizontally, speed under 20 mm/s, and clear of both jaws. The separate approach check uses three samples through 5.2 seconds with height below 140 mm, tilt below 10 degrees, and distance under 30 mm. CSV coordinates are mm relative to target in x/y and floor in z, tilt in degrees. pre is at 5.2 s and end at 7.5 s.

Python 3.12 on Linux. Install with pip install mujoco==3.3.7 numpy==2.3.5 then run the following in this directory.

```sh
python run.py results.csv
python recovery.py
python verify.py
sha256sum -c SHA256SUMS
```

The main script was hashed before the grid. All eight controls passed (wide, open jaws, blocked opening, and zero friction at both rates). Both CSVs reproduced byte for byte locally. Other platforms may differ. The verifier checks aggregate counts and endpoint consistency. It does not reconstruct the six-sample windows from endpoints.

[Main results](results.csv) · [Correction results](recovery.csv) · [Model and scorer](run.py)
