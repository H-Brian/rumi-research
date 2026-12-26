# Exploratory yaw and shoulder play checks

The original script remains unchanged. Running `extra.py` generates a second executable's source with one controller modification. At each step, the simulated drive transmits the nearest angle to its previous command within the interval from desired shoulder angle minus h to desired angle plus h. The initial transmitted angle equals the starting shoulder angle. The half-width h is 0.25° for play25, 0.50° for play50 and zero elsewhere. This models path-dependent command play at the shoulder only. It does not simulate gear tooth contact, impacts or measured physical backlash. Elbow and wrist keep their original setpoints. The single measurement can only request a lateral correction.

| Added comparison | No correction | Feedback |
|---|---:|---:|
| Yaw grid, 3 mm target offset | 0/16 | 12/16 |
| Zero play | 3/7 | 7/7 |
| 0.25° half-width | 3/7 | 7/7 |
| 0.50° half-width | 0/7 | 2/7 |

The four feedback failures in the yaw grid all had 15° initial yaw and nominal friction 0.8. In the largest play condition the shoulder changes more than one spatial coordinate. For example, in case 75, feedback left the cube center only 0.115 mm off in x before release, but the cube finished about 4.3 mm off in y, caught above the floor. These small controlled comparisons reuse original settings, including every zero-play pair.

## Reproduce

From this directory with the [original build prerequisites](README.md), run the following. The two generated source files are disposable. The commands write results to separate files to preserve the archived CSVs.

```sh
sha256sum -c FROZEN.sha256
python3 extra.py
cmake -S . -B build -G Ninja -DJOLT_ROOT="$PWD/JoltPhysics-5.3.0" -DCMAKE_BUILD_TYPE=Release -DCMAKE_PROJECT_scara_INCLUDE="$PWD/extra.cmake"
cmake --build build --target play_scara -j3
head -n 9 ../extra.csv | build/play_scara
build/play_scara < ../cases.csv > baseline.csv
cmp out.csv baseline.csv
build/play_scara < ../extra.csv > extra-repeat.csv
cmp extra-out.csv extra-repeat.csv
```

Both 82-row extra runs passed all eight controls and produced the same CSV. The patched program also reproduced the entire original 352-row CSV byte for byte. The 14 zero-play rows reproduced each result field of the original clean comparison, apart from the changed row ID.

```text
ae7756a79fecf887ff053e643641e706e47e06b4c28f61af9b1ab947ac272a72  ../extra.csv
6eeecbd9b4e92806b2a1a31f5a9f4121852fa680cdad61ef515fa4bad4578f9f  extra.py
24174cef216a91794e76638b6a297eedb5e5d06ab7b8e5aef2feeac8ef2437ed  extra-out.csv
```
