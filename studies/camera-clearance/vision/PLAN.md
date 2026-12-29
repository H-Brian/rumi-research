# Camera readiness and cross-engine follow-up

December 29, 2026 · H-Brian · Private Nightbench experiment

The earlier experiment used exact poses. The first question here is whether simple image measurements could replace a perfect height reading after staging. The second question is whether another rigid-body simulator predicts the same next action on the same transferred states. No physical footage or hardware. No external preregistration. This plan precedes inspection of new camera predictions or second-engine results. The original MuJoCo outcomes are known.

## Samples and controls

Reuse all 201 transferable states from the 686 simulated CyberStudio hand trials. Keep even the poses from unsuccessful carries. Staging and absence of hand contact are known separately. Preserve orientation, velocity and angular velocity. The scores for the 107 cases passing the original test are a separate chain measure. The original and new sets are not independent robot trials.

Add a deliberately harder clearance set. Use the same 58 mm disk outline, scaled vertically, flat with no velocity and a mass of 50 g. Use heights of 24, 28, 29, 30, 30.5, 31, 31.5, 32, 32.5, 33, 34 and 36 mm. For each height use x of −40, 0 and +40 mm and y of −60, −30, 0, +30 and +60 mm. All 180 are physically staged. Adjust the two transverse inertias for thickness. Dynamics are evaluated independently from pixels. Count exact 32 mm fits separately as numerical boundary cases. The height score may decline a push that fits under the roof by less than its margin.

## Decisions

Use one synthetic side view looking horizontally across the lane from 500 mm away at 30 mm height with 60° horizontal field of view. Choose whether to try the 32 mm opening. Use the same contrasting orange disk, fixed camera intrinsics, dark station and two cyan markers at 30 mm. Analyze only RGB data and calibration constants. Nominal 320 × 180 and a 640 × 360 comparison. Also test 0.5° up and down pitch without changing the decision thresholds. No adaptive pose calibration from true thickness or downstream outcomes.

Compare a try-everything control, exact top height at most 30 mm, pixel silhouette height with the center scale, a fixed centerline and a line detected from the reference markers. The optical center is at the cutoff. A top edge above the horizontal mark means skip. Treat a missing part or missing required markers as unknown and withhold the attempt. Include a no-part-color control and an obscured-marker control. Compare false attempts and lost successes first. Evaluate throughput alongside these errors. Count replicated renderings of the same poses as repeated views. Record rendering assumptions and all thresholds.

## Follow-on action

Reapply the previous 2 N spring-driven 4.55 s stroke, including the backstop and two roof heights, in MuJoCo 4.2.0 and Bullet 3 via PyBullet. Require measured engagement and the same geometric, lane and settling rules. Score every pose regardless of the image decision. Validate flat, inverted, upright, and idle controls first. Controls may identify implementation issues, which must be recorded. Keep the controller parameters and geometry unchanged for all scored placements. Sample at 5 ms and use nominal 1 ms integration, then repeat at 0.5 ms to characterize sensitivity. Report deep penetration and solver differences explicitly. No tuning to maximize agreement. Only the downstream push is replicated across engines. Neither engine is ground truth.

The practical question is whether the camera can keep the failed attempts of the ideal 30 mm cutoff from increasing while retaining its useful pushes in both engines. Report tradeoffs and contradictory evidence. For the 70 mm opening separately examine whether the earlier full-task conclusion depends on simulation details. Separate crossing from staying inside and settling.
