# Native Jolt arm transfer

A 40 mm cube can look aligned but catch on the rim. Jolt completed 98 of 128 main trials. The approach check passed in 64, of which 20 failed placement. In the 44 mm opening, lowering finished 12 of 16 centered attempts and none of the 16 aimed 3 mm to the side. The higher release managed 10 of those 16 offset attempts. Increasing the physics rate from 240 to 480 Hz changed four of 64 paired outcomes from passes to failures.

## Corrections

- In the fixed comparison, moving 2 mm toward center restored 12 of 16 placements. Moving 1 or 3 mm also yielded 12 of 16 each. All 12 misses across the three corrections occurred at 15° starting yaw with friction 0.8. This is an exploratory observation, with only two source offsets and two step rates per correction at those settings.
- Across 84 paired stress cases, feedback converted 37 failures to successes and lost four successes. Completion rose from 36 to 69. The clean comparison went from 3/7 to 7/7. With +3 mm measurement bias it went from 3/7 to 2/7.
- Several stress conditions repeat identical underlying trials, particularly in the uncorrected arm. These counts describe the designed comparison. They do not estimate real-world probabilities.

## Implementation

This run uses **native Jolt Physics 5.3.0** in C++, separate from the Godot integration used for earlier two-finger experiments. It simulates six dynamic arm bodies connected by three hinge and three slider constraints. Position motors follow the common inverse kinematics and timing. Shoulder, elbow and wrist torque ceilings are 35, 25 and 5 Nm, with a 40 N vertical and 8 N per-jaw ceiling. The crossbar receives gravity compensation. All other bodies experience gravity. The free cube interacts through contact alone. The arm has no self-collision. Arm contacts with the plate, floor and cube remain enabled.

The solver uses 10 length units per meter, scaling gravity, mass moments, servo gains and limits accordingly. The scale keeps small lengths away from numerical tolerances. We use a 0.05 mm box rounding radius, 0.05 mm penetration slop, 0.5 mm speculative distance, 40 velocity iterations and eight position iterations. Sleeping and body-pair contact caching are off. The source model's hinge armature terms are approximated by adding the corresponding inertias to the three principal axes of each hinged link. These absolute link inertias differ from relative joint armatures. Jolt's motor solver, contact laws and position correction differ from MuJoCo's. The two sets of contacts have no physical calibration.

Each trial uses a fresh physics world, one solver step per command and 20 Hz evaluation samples. The touch check queries Jolt's contact pairs for the preceding step, which may include speculative contact. Sensor feedback uses a single noisy or biased measurement of simulated cube x at the specified time, with no access to future outcomes. This is a simulated state measurement, without an image-based estimator.

## Reproduction

From this directory, on x86-64 Linux with GCC, CMake and Ninja, use a CPU supporting the Jolt default build features including AVX2 and FMA. This run used GCC 14.2.0, CMake 4.5.1, Release mode and a single-threaded Jolt job system.

```sh
sha256sum -c FROZEN.sha256
curl -fsSL https://codeload.github.com/jrouwe/JoltPhysics/tar.gz/refs/tags/v5.3.0 | tar xz
cmake -S . -B build -G Ninja -DJOLT_ROOT="$PWD/JoltPhysics-5.3.0" -DCMAKE_BUILD_TYPE=Release
cmake --build build --target scara -j3
head -n 9 ../cases.csv | build/scara
build/scara < ../cases.csv > repeat.csv
cmp out.csv repeat.csv
```

Use the shared input file in its original order. The executable refuses to score the held trials unless all eight controls ran and passed. An optional argument prints the first control's cube and fingertip positions to standard error. The published CSV records per-trial verdicts, sampled x measurement and correction in millimeters, and two sampled poses. The pre-release and endpoint poses use millimeters relative to the target in x/y, millimeters above the floor in z and degrees of tilt from vertical. Solver decisions use unrounded states. A same-machine repeat tests only the reported CSV precision. Other builds can give different outcomes.
