# Depth angle check on Coffee_D1

H-Brian · Rumi Robotics · 29 December 2026. Independent CPU simulation.

Use the next disjoint block selected for this comparison, seeds 7100020 through 7100031 inclusive. These are new to the lid recheck experiment. The published result table has already been inspected. Include every attempted start and record missing or failed attempts separately. Use development scene 7000000 only for implementation checks. Do not adjust the camera estimator after viewing the new camera comparisons.

After the identical six-second simulated withdrawal described in the previous study, use the original pair of fixed RGB-D cameras, calibration, original estimated holder position, yaw and rim. Compare the original 50 mm height rule to a tilt estimate derived from a robust plane fit to the lid. Keep the 15° simulator definition. Record raw angles, decisions and uncertainty. Neither method receives simulator object IDs, exact fixture location or hinge values. Ground truth is measured separately with the simulator hinge and pod bounds.

Score natural endings and controlled lid angles of 0, 10, 14, 15, 16, 20, 30 and 60 degrees. Retain the previous 16° failure in this test. Stage a closed lid with the pod moved away to test what a lid-only verifier cannot see. Keep the missing-pod outcome separate from lid correctness. Report both false accepts and false alarms, abstentions, and the number of usable starts. Test robustness under one simple depth degradation if feasible. Do not change the published benchmark, control hardware or train a model.
