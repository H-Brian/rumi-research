# Forecasting a scheduled SO-101 movement

Local plan fixed on December 24, 2026 before scoring our one-second forecasts. The source's full-recording benchmark was already public and known. The digest documents the specification used here. This was not an independently timestamped registration.

## Question and sample

Can a frozen time-series model predict the next second of encoder readings more accurately than simple rules or calibrated mechanics, given three seconds of history and the planned commands? Can it improve the simulator by predicting its errors?

Use the manual calibrations for both arms from ActuatorID.jl on December 15, 2026. No refitting. Use every random recording in the source's locked B set, six per arm, one forecast per recording. Use all six more per arm from C as a separate check. These are two arms from a single pair in one session. Match methods by file. Never count ticks, joints or same-seed arms as independent replications.

## Inputs and controls

- Check the published command-only and manual-fit full-log RMS figures on B at the source precision before interpreting forecasts. For this check use the source time column and first measured angle. Stop and diagnose any mismatch.
- Grid at 64 Hz, ticks 1 through 192 for history and 193 through 256 for prediction. For each tick use the last command issued by then (t) and last position returned by then (t_read). Treat commands through 4 s as known. No position after 3 s in any forecast input. Check the boundary by replacing later positions with a sentinel.
- Non-neural comparators on that grid are the last observed position, the commanded position, per-joint command lag, calibrated physics and physics plus a constant correction. Choose lag from 0 to 16 ticks per joint by least squared tracking error on history ticks 17 through 192, breaking ties toward smaller lags. For the correction add the mean observed minus simulated angle from the full history, separately per joint.
- Physics uses ActuatorID.jl with its saved joint parameters, acceleration ramps, first available angle, zero initial velocity and the source semi-implicit solver. Run forward without further observations. Also check the simulator with original command times and first native angle, sampled at the same returned rows as the targets. This separate reference has finer timing and is outside the selection rule.
- Use frozen T0-beta grouped INT8 ONNX median, in milliradians. Each joint gets its own group with its command as the known covariate. Test direct angles and a hybrid predicting measured minus simulated angle, added to future physics. No model selection or training on B or C. Check that the graph responds to future commands on synthetic inputs.
- Compare warm single-thread CPU timings for six joints. Exclude setup, compilation and file I/O. Include simulation cost in the hybrid. Treat timing as descriptive.

## Decision

For each recording compute root mean square error in milliradians across all six joints and 64 future ticks. Average those six recording scores equally within each arm and set. Also score the final tick at exactly +1 second across six joints. Show paired wins, pose and joint breakdowns.

Advance a neural method only if the same method cuts the primary B mean by at least 10% on **each** arm against that arm's lowest-mean B non-neural comparator, beats it on at least four of six B files on each arm, and lowers mean error against the same comparator on C for each arm. Require no worse mean final-tick error in each arm and set. Otherwise stop. Show both methods regardless. These are practical thresholds for a small pilot. No population claim or post-hoc tuning.
