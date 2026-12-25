# Nightbench completion audit (25 December 2026)

Fix rules before running this follow-up. Initial joint-delta lift data is exploratory; other controller recordings are a within-dataset check, with potentially shared seeds and simulator. Cube pickup is a task control. Insertion is a limited label-reversal control: no independent geometry because hole dimensions/offsets are not logged.

Each recorded success sample is paired with the post-action state (state index t+1). Deduplicate seeds within each slice. Test causal first trigger:
- first publisher success;
- five successive publisher successes;
- first direct goal-geometry pass;
- five successive direct geometry passes;
- five successive geometry + low linear speed passes (<= 0.05 m/s, and for upright peg angular speed <= 0.5 rad/s).
Peg geometry: peg axis within 0.08 radians of vertical (either direction), center height within 5 mm of 0.12 m. Cube: distance to target <= 25 mm. These are task-specific, not universal physical standards.
The outcome is in the five **subsequent**, unobserved-by-rule recorded action steps: all pass geometry (and separately geometry + low speeds). Also report one-step and ten-step outcomes, plus terminal geometry, no trigger and right-censored cases. A trigger with no full horizon is unknown, not a pass or fail. Report total coverage and pass/observed; no-trigger is abstention. Compare rules on paired cases with observable futures for both. Use a fixed sensitivity grid (3/5/10 steps, speed .025/.05/.1, peg tilt .08 or 10 degrees), report tradeoff rather than optimize thresholds. A geom-only rule and a label-only waiting rule are controls.
No policy trained, no actual stopping or release established, no extrapolation to live robots. Future logged trajectory can rely on continued robot control. These same simulator states are an independent calculation from publisher labels, not an independent sensor or external human verdict.
