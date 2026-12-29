# Can a side camera tell when the next push will work?

H-Brian · Rumi Robotics · Nightbench NB-018 · Independent simulation study · December 29, 2026

**Try two reference marks before buying a better camera.** In this simulation a small upward tilt made a fixed line in the picture unreliable. A line drawn between two visible marks caught every oversize disk, at the cost of skipping six useful pushes. The marks could help screen out jams. They could not guarantee the intended 2 mm of space.

[Read the brief](https://rumirobotics.com/research/briefs/camera-clearance/) · [Explore six replays](https://rumirobotics.com/research/briefs/camera-clearance/replay/) · [Download the offline package](https://rumirobotics.com/research/briefs/camera-clearance/Nightbench-Camera-Clearance.zip)

The zip includes **vision/Nightbench-Camera-Replay.html** for offline viewing. In example 1, switch between level and tilted views. Example 3 shows an exact fit. Examples 5 and 6 show why two simulators can disagree even after the part clears the opening. Choose 70 mm and try both time steps. The examples were selected after scoring to illustrate these effects.

## The decision at the 32 mm opening

A side camera looks at a staged orange disk. Both cyan reference marks sit at 30 mm above the table. If the top edge appears at or below the marks, the rule allows a push. The rule withholds a push when a mark or the orange edge is missing. The fixed-line comparison uses the original middle of the image. A third rule estimates height by counting orange rows and assuming the object is at the center depth.

We tested 180 new flat placements with 12 thicknesses and 15 positions per thickness. For the 105 thinner than the opening, both engines completed every push. All 60 thicker disks stopped at the opening. We report the 15 disks exactly 32 mm thick as a separate boundary check. MuJoCo stopped all 15 and Bullet passed all 15 at both time steps. The marker rule withheld all of them. **Avoid depending on zero clearance.**

The table uses the 165 placements with a definite gap or a definite obstruction. Each row is a new camera view of those same 165 placements. Counts are identical in both engines at both time steps. Each cell gives successful attempts, failed attempts and successful pushes skipped, in that order.

| 320 × 180 view | Fixed image line | Two visible marks | Exact height ≤ 30 mm | Center ruler |
| --- | ---: | ---: | ---: | ---: |
| Tilt down 0.5° | 15 / 0 / 90 | 60 / 0 / 45 | 60 / 0 / 45 | 29 / 0 / 76 |
| Level | 73 / 0 / 32 | 73 / 0 / 32 | 60 / 0 / 45 | 28 / 0 / 77 |
| Tilt up 0.5° | 105 / 44 / 0 | 99 / 0 / 6 | 60 / 0 / 45 | 33 / 0 / 72 |

**The useful result comes with a warning.** Of the 99 attempts allowed by the marks with the upward tilt, 39 exceeded the target height. These were all 15 disks at 30.5 mm, all 15 at 31 mm and nine at 31.5 mm. They passed with less than 2 mm to spare. At 640 × 360, the same tilted view let only 45 useful placements through and rejected all 15 at 30 mm. The extra pixels tracked the cutoff more closely overall but reduced throughput. The image method is sensitive to pixel rounding and rendering.

Including all 180, the upward tilt let the fixed line attempt 164. It failed 59 times in MuJoCo and 44 times in Bullet. The markers attempted 99 and missed 6 and 21 usable placements respectively. The entire difference comes from the 15 exact fits. The marked camera produced an unknown decision in all 381 gray-part trials and all 381 trials with a missing mark. Those are separate controls.

## Does the result survive a change of simulator?

We reused 201 staged endpoints from 686 earlier simulated hand trials. These include 107 successful lift, carry and placement trials. The other 94 usable endpoints came from failed upstream trials. A later successful push does not fix that earlier failure. Only the push was independently implemented in Bullet. Both engines started the push from the same disk poses and velocities recorded after the MuJoCo hand simulation.

At 32 mm both simulators agreed on every prior placement at both time steps. **66 of 201** finished, including **3 of the 107** that passed the original task. The two marks and fixed line both identified the 66 in all six ordinary camera settings. Most original poses were easy to distinguish because a flat disk was about 24 mm high and an upright one about 58 mm. The harder clearance set above is why the marker comparison matters.

At 70 mm every one of the original 107 passed through. To finish, each also had to stay in the lane and settle. The table compares the same 107 at each setting.

| Integration step | MuJoCo finished | Bullet finished | Both finished | Only MuJoCo | Only Bullet | Neither |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 ms | 68 | 72 | 56 | 12 | 16 | 23 |
| 0.5 ms | 74 | 60 | 48 | 26 | 12 | 21 |

Only **32 of 107** finished in all four configurations at 70 mm. That intersection describes consistency across these simulations. It cannot estimate physical success. In the 35 original passes from the earlier held-out starts, both engines finished 22 at the nominal time step but only 18 were the same placements. At the low opening they finished the same one of those 35.

For all 201 staged endpoints, halving the time step changed 10 tall-opening verdicts in MuJoCo and 50 in Bullet. The engines disagreed on 32 placements at 1 ms and 42 at 0.5 ms. The low-opening results were stable. Use the two tests separately. Clearance is a reasonable screening question here. Predicting where a rolling part will stop needs stronger evidence.

## How the study was run

- We froze the plan and camera rules locally. The two original plan files retain their dated “Private” labels to preserve their checksums from before public release. There was no external registration. Prior MuJoCo outcomes were known. The earlier held-out starts are reused evidence. Multiple renderings, friction settings and movements from one task are correlated.
- The camera takes a synthetic JPEG from 500 mm away at 30 mm height. It uses a 60° horizontal field of view, mild blur, color noise and JPEG compression. Only image pixels and fixed constants reach the decision rule. Each of 381 poses gets two resolutions and three pitch settings plus two image controls, totaling 3,048 images. See vision/CAMERA.md.
- A separate simulated pusher attempts every placement, even when a rule would skip it. The 381 poses, two opening heights, two time steps and two engines give 3,048 scored pushes. We repeated the 804 previous MuJoCo rows for staged poses and matched their recorded measurements.
- The part weighs 50 g. The pusher is capped at 2 N. The 4.55 s stroke includes a return. The roof spans 80 to 110 mm along the lane and the stop begins at 225 mm. Contact is required. The entire disk must stay within ±120 mm sideways. During the final 250 ms its rear edge must remain beyond 112 mm, its lowest point within 1 mm of the table and its center speed at or below 20 mm/s. Scoring samples are 5 ms apart. The replay displays every fifth sample.
- Solver settings stayed fixed. Peak overlap was 0.284284 mm in MuJoCo and 0.123325 mm in Bullet on the scored poses. Two control conditions warrant caution. At 1 ms the upright crosswise Bullet control cleared 70 mm but reached 29.32 mm/s during the settling window. At 0.5 ms the tilted MuJoCo control reached 1.003576 mm overlap in both lanes, just above the 1 mm limit. We recorded both failures and retained the original thresholds. Separate control tables contain all 48 runs. See vision/BULLET.md for differences in contact modeling.
- All images and movement traces are simulated. The camera assumes an already staged, visible, high-contrast part with the hand clear. It cannot check these prerequisites. The test omits camera roll, lens distortion, changing lights, vibration and real contact materials. The study used CPU simulation. No robot, model training or paid jobs were involved.

## One evening with a webcam

Use a borrowed phone or webcam, two marks measured at 30 mm, a 32 mm slot and orange samples independently measured at 24, 30, 31, 31.5, 32.5 and 34 mm. Record each at three distances, level and tilted about half a degree in each direction. Use the same 54 images for both rules. Record predictions before a second pass with calipers and a gentle manual fit check. Count attempted obstructions, usable parts skipped, unknown readings and accepted parts with less than 2 mm of measured clearance. The manual fit test checks clearance only.

Stop if the markers accept a confirmed obstruction or fail to improve on the fixed line. If preserving 2 mm is essential, stop at the first accepted sample above 30 mm. An ordinary CPU can process the stills. No powered robot, GPU or paid service is needed.

## Reproduce the study

Start in this study folder or at the root of the extracted zip. **python verify.py** uses only the Python standard library and works offline. It checks file hashes, recounts the main comparisons from individual results and, when the generated viewer is present, verifies all six examples. GitHub includes the template, generation code and measurements. The zip also includes the generated viewer. The archive includes the derived tables. The optional full simulation downloads four pinned public data files totaling about 0.94 MB. Existing files are checked by SHA-256. No upstream program is executed.

Use a separate extracted copy to regenerate outputs. Tested on Linux x86-64 with CPython 3.12.16 for camera and MuJoCo and 3.11.18 for Bullet. The compiled libraries use different NumPy versions. On the test host the two Bullet runs took about 65 and 103 seconds with five CPU workers. Allow several minutes after installing packages. Platform and solver differences can affect exact replays.

```sh
python3.12 -m venv main-env
python3.11 -m venv bullet-env
main-env/bin/python -m pip install -r vision/requirements.txt
bullet-env/bin/python -m pip install -r vision/requirements-bullet.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
main-env/bin/python vision/get_inputs.py
main-env/bin/python vision/prepare.py
main-env/bin/python vision/camera.py
main-env/bin/python vision/mujoco_station.py
bullet-env/bin/python vision/bullet_station.py --workers 5
bullet-env/bin/python vision/bullet_station.py --workers 5 --half-step
main-env/bin/python vision/score.py
main-env/bin/python vision/make_view.py bullet-env/bin/python
```

To recalculate the tables from the included records alone, run vision/score.py in the main environment. To regenerate the original hand states as well, run the following after fetching the pinned inputs and before preparing the camera cases.

```sh
main-env/bin/python sprint/states.py -o sprint/states.csv
main-env/bin/python sprint/states.py --holdout -o sprint/holdout_states.csv
```

## Reading the files

- **vision/PLAN.md** and **vision/CAMERA.md** record the local protocol. The companion hashes identify the versions used. The sprint directory preserves the earlier transfer method, control amendment, source scripts and reference tables.
- **cases.csv** records staged states in SI units with thickness in mm. UIDs below 1000 indicate earlier simulated trials. UIDs 1000 through 1179 make up the clearance grid.
- **observations.csv** links JPEG hashes and image decisions to UID, width, pitch and fault. The column called choice uses the two markers. The fixed column uses the original middle line. The ruler uses apparent height. The ideal decision uses the true top height.
- **mj_results.csv**, **bullet.csv** and **bullet_half.csv** give raw outcomes. The three separate control files include idle and tilted trials. **paired.csv** pairs results by UID, opening and step size.
- **agreement.csv** labels MuJoCo as A and Bullet as B. In **step_changes.csv**, A is 1 ms and B is 0.5 ms within one engine. **robustness.csv** counts successes across the four configurations.
- **decisions.csv** gives camera attempts, completions, failures, missed completions and unknown readings. The group called grid_nonexact omits the 15 exact fits. Rows marked “all” in the pitch column pool repeated views. Both step sizes gave identical low-opening verdicts, so the camera counts use a single outcome per engine and pose. **marker_by_size.csv** and **missing.csv** break out thickness and detection controls.

## Credit

Independent study by H-Brian. [CyberStudio by CyberOrigin](https://cyberorigin.ai/cyberstudio) supplied the [pinch model, reference movement and published task](https://github.com/CyberOrigin2077/CyberStudio/tree/a2e99a60cf0aef9705c2c4a3762cd70fcf099c88/CyberAgent/cyberstudio/play/levels/pinch) at the December 28, 2026 revision. See the [upstream notice](https://github.com/CyberOrigin2077/CyberStudio/blob/a2e99a60cf0aef9705c2c4a3762cd70fcf099c88/NOTICE) and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for covered data. Additions include a separate station, scaled disk thicknesses, rendered views, Bullet implementation and analysis. No original footage or hand model is bundled.
