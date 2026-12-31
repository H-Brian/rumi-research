# Does locating the cube again help a physical SO-101?

**Proposed bench pilot • 0 of 72 jobs run.** This folder contains a recording sheet and an offline scorer. It cannot drive the arm. The comparison tests the direction of the simulation result. The fingers, observation noise, and timing will differ on hardware.

## Before the first scored job

1. Use a supervised SO-101 setup with an established, independently checked pickup routine. Follow the [SO-101 assembly and calibration instructions](https://huggingface.co/docs/lerobot/so101) and the hardware supplier’s operating limits. Check the stop procedure before testing. Keep people clear of moving parts and isolate power before entering the work area or resetting by hand. Use a light, nonfragile cube and an unobstructed work area. A collision, unexpected motion, equipment fault, or unreliable stop ends the pilot. Record the stop and investigate before any new protocol.
2. Fix the arm, lighting, and cube. Before scoring, choose a center and two distances called small and wide inside the independently verified working area. Define X across the closing fingers, Z along the table perpendicular to X. Use a template with eight marked layouts following the names in [pilot.csv](pilot.csv). Document the offsets, tolerances, cube dimensions, mass, gripper, controller version, cameras, clock source, and operator. Keep setup trials separate. Simulation offsets and force settings have no authority on a physical arm.
3. Fix one overhead estimator for the new aim. Independently measure errors with a calibrated tabletop reference, for example a second calibrated overhead view. Test its field of view and measurement agreement on unscored static scenes. Use a separate synchronized side view with a scale to judge height. Check that the full lift window is visible. If a retry target is uncertain or outside the verified area, skip the retry and record the reason. Never bypass a motion limit to complete a row.
4. Save the setup record, unfilled schedule, code version, evaluator, and decision rule before the trial. Use one session per pass through the eight layouts. The sheet randomizes layout and policy order within 24 matched blocks. Repeat each layout under each policy, returning to the measured start between jobs. Compare by assignment, since actual post-miss positions can differ.

## One row per scheduled job

Run the same first pickup aimed at the fixed center on every row. Use the same first-miss detector across policies. An independent reviewer scores masked video at the end of the first lift and any retry. A pass requires the cube center to stay at least 50 mm above its own starting height throughout the final 250 ms of the hold. Record partial or unclear evidence as unknown. Retain the clip, timestamps, and adjudication. A wrong first-miss call is a protocol deviation. Record the actual actions in notes, preserve the evidence, and resolve the discrepancy before issuing a comparative result. Do not force an inconsistent row into the scorer.

- **reset** ends the job on a miss and restores the scene.
- **repeat** allows one more attempt at the original target, leaving the cube where it settled.
- **reaim** remeasures the settled cube and allows one attempt at that estimate. Count the observation time. No human repositioning between attempts.

Record elapsed seconds from the first command until the station is ready for the next job. Include observation, both attempts if used, release, routine restocking, and all resets. Exclude research-only review and pauses between sessions. Count manual help beyond routine restocking as assists. Record manual reset time within elapsed time. Keep video local until reviewed for privacy and permissions.

| Field | Enter |
|---|---|
| order through session | Leave the generated values unchanged |
| clip | Unique local evidence ID |
| first | pass, fail, unknown or stop |
| retry | pass, fail, unknown, stop, or skip on an eligible miss. Enter na after first-pass success, unknown, stop or immediate reset |
| elapsed_s, observe_s | Total seconds and extra time for a fresh observation. Include waiting |
| assists, assist_s | Count and total intervention seconds. Use 0 for both when none |
| incident, notes | 1 for any incident or stop, otherwise 0. Explain incidents, skips and deviations |
| error_x_mm, error_z_mm | For each re-aimed pickup with a scorable estimate, enter estimated minus reference coordinate in mm. Leave blank for other rows |

## Decision

Copy the sheet to a local file, then run the following after each session.

```sh
python3 pilot.py completed.csv
```

The scorer checks the ordered schedule and distinguishes unknowns, skips, and incidents. Only verified successes count. Keep all elapsed time. Report matched gains and losses, first successes, retry outcomes, intervention time, measured per-axis root mean square error, and the effect of omitting each session. The principal outcome is completed lifts per elapsed hour across all scheduled jobs in each policy.

Advance to a larger test only if re-aiming beats **both** alternatives on that outcome overall and after dropping each session in turn, adds no assists or intervention time versus either comparator, and has no incidents or unresolved evidence. If the retry policies never see a miss, the test is uninformative. An observed advantage here would describe this setup only. This pilot cannot establish a low rate of rare harm or general production readiness.
