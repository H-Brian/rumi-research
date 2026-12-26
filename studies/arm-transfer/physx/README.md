# Articulated placement with PhysX

This adapter uses SAPIEN 3.0.3 with the CPU solver. The installed build reports `105.1-physx-5.3.1.patch0`. We ran on x86-64 Linux with Python 3.12.16. There is no renderer, policy training, or physical robot.

## Reproduce

From this directory, with [the shared input file](../cases.csv) and [feedback function](../protocol.py) one level up, run these commands in a fresh Python virtual environment.

```sh
python -m pip install -r requirements.txt
sha256sum -c FROZEN.sha256
python simulate.py
python simulate.py --output repeat.csv
python verify.py repeat.csv
cmp out.csv repeat.csv
```

The first simulator invocation runs the eight development controls. The second repeats them, checks the lift, carry and final flags, and proceeds to the full grid only if they pass. Use `python simulate.py --debug` for control traces. For a standalone recount, `python verify.py` needs only standard Python and the published files. The CSV contains selected checkpoints, not the full trajectory. The verifier checks inputs, stage logic, feedback, control expectations and endpoint consistency. It cannot reconstruct all scoring windows from the CSV. The simulator rerun performs those checks on fresh trajectories.

## Implementation

The fixed root supports a six-joint reduced-coordinate articulation. Two 280 mm links and a rotary wrist carry a vertical slide and two independently driven jaws. All actuated links move under native PhysX dynamics. After initial placement, only drive targets change. Gravity compensation applies to the slide body. The free 50 g cube has no joint, attachment or commanded motion. Self collision within the arm is disabled. A 2 m square floor replaces the infinite ground. The plate top is 120 mm. Box dimensions, nominal inertias from box mass, joint armatures, drive gains, damping coefficients and effort limit inputs follow the [reference](../../scara-insertion/). The solver uses implicit force drives, so how damping and limits combine differs from MuJoCo. Rotations have ±π limits and slides have ±1 m limits, outside the commanded travel.

The dynamic solver uses TGS at the specified step with 16 position and four velocity iterations for both the arm and the cube. Sleep thresholds are zero. All boxes use the same nominal static and dynamic friction, zero restitution, a 0.4 mm contact offset and zero rest offset. PhysX friction patches, contact generation and numerical precision differ from other engines. The settings are uncalibrated. We kept the first working setup that passed all eight controls. During development we specified nonzero joint ranges to avoid locked joints and fixed API usage. We did not retune on the comparison cases.

The [shared plan](../PLAN.md) defines the grid and timing. At the requested sample step we use simulated cube X in millimeters and add the specified sensor errors. A feedback trial subtracts that capped, potentially attenuated reading from its X target via the shared time ramp. A fixed trial uses its supplied correction instead. For scoring, cube position, linear speed, orientation and jaw contact come from the native simulation at 20 Hz. Any jaw contact pair with at least one reported point counts as touching. We evaluate stage flags before rounding the displayed readings.

See [the pre-run predictions](PREDICTION.md), [case outputs](out.csv) and [checks](CHECKS.txt). The file hashes document the local freeze before the grid. They are not an external preregistration.

## Observations

All eight controls passed. The 128 main attempts all lifted and carried the cube, 91 placed it, and 20 passed the approach check despite failing final placement. On the 44 mm lowered subset, centered aim finished 10/16 versus 0/16 with a 3 mm offset. A known 2 mm correction recovered 10/16. Both directional predictions held in this setup.

On the separate seven-pair clean sensor test, feedback raised completion from 3/7 to 7/7. With a +3 mm measurement bias it dropped from 3/7 to 2/7, with two rescues and three newly failed placements. With 3 mm of lost corrective travel it stayed at 3/7. The same computer reproduced all 352 rows byte for byte in a separate process. This does not estimate a success probability for hardware.
