# Can a robot choose its own second calibration move?

Local plan set December 24, 2026 before fitting or scoring this study. The prior motor-settings study had already scored the small and large files separately and used random1 for transfer. We inspected command coverage for this menu. The recorded comparison is retrospective. The new set A transfer outcomes were not inspected when setting this plan. A local hash documents the specification, without independent timestamping.

## Budget and task

- Choose two distinct step magnitudes per joint, from 0.10, 0.15, 0.30 and 0.45 radians. Use positive steps for 0.10 and 0.30, negative for 0.15 and 0.45, and orient each response toward the command. Each probe starts from rest in simulation and provides 25 samples over 250 ms. The total response budget is 500 ms. Settling, resetting, travel and computation are outside the observation budget. No real commands are sent.
- Use the same two-profile, 7,056-candidate motor fit as the previous study. Select a single grid entry minimizing total squared displacement error across the two chosen observations. Estimate the nominal acceleration class and predict responses to different step sizes. The selector sees only its first response before choosing the second. Neither filenames nor hidden characteristics are policy inputs.
- Primary score is root mean square error (RMSE) in milliradians on new step responses, all ticks and steps pooled within each motor, then averaged equally over motors. Also count correct acceleration profiles. Score all six unordered pairs offline to audit decisions and compute the expected random-pair score and a hindsight lower bound. Hindsight is never eligible for selection.

## Training and comparisons

Use seed 24122501 for 4,096 training motors from the one-joint model, seed 24122502 for 1,024 development motors and seed 24122503 for 2,048 held-out motors. Balance both acceleration classes. Draw nuisance parameters independently using the previous ranges. Include quantization, read noise and drift. Score on four additional magnitudes 0.085, 0.225, 0.365 and 0.485 rad. Use simulated outcomes to teach one tree ensemble per possible opening to predict all remaining pairs' transfer losses from the observed first response. Choose the opening with the lowest average development loss under that adaptive rule. Freeze the learned method before either simulated test or the recorded comparison. No revision after scoring.

Compare with a uniformly random distinct pair (exact average), the two largest steps, the widest span, the best fixed pair on development motors, and an adaptive engineering rule. The latter uses regularized log-determinant information from finite differences of the five continuous parameters and a contrast between acceleration profiles. Choose its first probe by average information over the grid, then its second at the one-probe best fit. Also report the best development-fixed continuation with the same opening as the learned method. No baseline may use test labels to choose a movement. Report selection frequency and inference costs separately from fitting.

## Independent checks

- Test transfer to a second simulator using 96 parameter variants of the six-joint ActuatorID.jl SO-101 model (two published calibration templates, three starting poses, 16 randomized variants each). Vary servo parameters, balance the two acceleration profiles and move one joint at a time with the other joints controlled. Use seed 24122504. Fit and plan with the original single-joint model only. The variants are synthetic and share templates.
- Replay recorded cases from the prior study using the first eligible change at each nominal magnitude for each joint. Use the same 54 joint/pose/setting cases, with separate random1 targets. Also check 12 previously unused set A recordings at 254, two per pose per arm, as new target sequences. Keep all calibration choices frozen. Score the same 250 ms window and previous step filter. No fresh hardware, no live sequence and no claim that selecting from logs reproduces sequential physical motion.
- Use 2,000 paired bootstrap draws with seed 24122505, resampling whole simulated arms in the second simulator and individual motors in the first. Use no hardware significance tests. Show the six fixed options so a restricted menu or a ceiling is visible.

## Decision

Advance only if, in each simulator, adaptive learning lowers mean RMSE by at least 10% versus the lowest-error eligible comparator, the 95% paired bootstrap interval for improvement excludes zero, and profile accuracy drops by no more than two percentage points against that comparator. Also require no higher mean RMSE than the development-best fixed pair on either recorded set. Otherwise stop this design. No test-driven tuning. Treat the intervals as descriptive, conditional on the selected comparator.
