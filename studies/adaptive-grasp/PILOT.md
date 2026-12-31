# Can an SO-101 recover more pickups in the same time?

**Proposed feasibility pilot · 0 of 48 jobs run.** The simulation uses two pads. An SO-101 has different joints, finger geometry, and sensing limits. This protocol and [blank schedule](pilot.csv) contain no hardware commands.

## Before testing

1. Complete the [separate 72-job pilot](../recovery-after-miss/PILOT.md) first. Check measured position errors, timing, and reviewer agreement. Resolve any incidents or unreliable sensing. Keep those jobs out of this comparison.
2. Proceed only if simulation results warrant a hardware comparison. Check both controllers under supervision with the actual camera, gripper readings, motion limits, and stop procedure. Use lightweight, nonfragile blocks within supplier limits. Keep people clear of moving parts. Isolate power before entering the workspace. An unexpected motion, collision, equipment fault, or unreliable stop ends the pilot. Preserve the log and investigate before any new protocol.
3. On separate development layouts, compare the strongest feasible simple simulation baseline, repeating the original reach, and re-aiming at the newly measured block. Choose the simple controller with the most verified unassisted lifts per elapsed hour. Break ties by fewer assists, then shorter total time. Freeze both controller versions, allowed sensors, miss detector, common deadline, and review criteria. Stop if a required signal or movement cannot be reproduced safely.
4. Reserve eight unseen layouts. Cross two block shapes, two starting angles, and two positions. Label them A–H in that order, with position varying fastest. Record block dimensions, mass, surface, poses, tolerances, and camera calibration. Independently verify each start. Neither controller receives the reference measurements.

## Run the comparison

Each of three sessions contains eight matched pairs, one per layout. The sheet randomizes layout order and balances which controller runs first within each session. Both orders occur for every layout. Restore the measured start **between jobs**. Allow at most one retry after a detected miss. Leave the block where it settled. Skip uncertain or out-of-bounds retries. Do not tune between jobs.

A reviewer blinded to policy scores synchronized side video against a height scale. A pass requires the block center to stay at least 50 mm above its initial height throughout the final 250 ms of the hold, within the deadline. Keep footage local pending privacy review.

- Preserve the first five columns. Use a unique clip ID. Score each attempted lift as `pass`, `fail`, `unknown`, or `stop`. Use `skip` for an eligible retry omitted and `na` for an ineligible retry. Leave unrun results blank.
- Time each job from sensing through release, routine restocking, and resets until the station is ready again. Include observation, decisions, and waiting. Record observation time, manual resets, extra human assists including those resets, and total assist time. Use zero for none. Flag incidents with 1, otherwise 0. Explain skips, stops, detector disagreements, and deviations.

## Decide whether to expand

Divide verified unassisted completions by elapsed hours including failures. Count at most one completion per assigned job. Report paired wins, losses, ties, first lifts, recoveries, resets, and assists by session. The policies may miss on different jobs.

Consider a larger study only if the candidate improves throughput overall and when each session is omitted in turn, with at least as many completions, no additional resets or assist time, and no incidents or unresolved evidence. If either policy gets no retry opportunities, the recovery comparison is inconclusive. These 24 pairs cannot establish production reliability or safety.
