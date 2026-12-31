# Can a robot choose a better pair of grasps?

December 31, 2026 · Exploratory simulation · Decision rules fixed before holdout scoring

We ask whether planning for one possible retry helps parallel fingers lift a displaced block. Every policy may try twice at most, with no reset between attempts. A simulator supplies a common, perfect first-miss flag. Detecting a miss on a real arm is outside this study.

## Design

* Train once on 768 standard and 512 additional varied Jolt layouts. Use a separate 256 standard Jolt layouts for development. Vary size, starting angle, mass, friction, and position error. The goal is to measure software with noisy simulated measurements. No rendered camera, force sensor, or physical arm is used.
* **Primary test** — 512 untouched starts. Each of four sizes appears 128 times. Two sizes appeared in training and two are new. Repeat the same starts in Godot Physics without adapting the controller. Report the engines separately. The earlier two-engine study informed this question.
* **Secondary stress test** — 512 other matched starts per engine, with thinner blocks and larger position errors. This additional condition and its 512 varied training examples were added after a simple pair of motions approached the ceiling on early training examples. Do not pool it with the primary test or use it to rescue a failed primary comparison.
* Each simulated block is 40 mm tall. At the first attempt the estimated center is the origin. A simulated position sensor has a known noise scale, shared bias, and fresh jitter. Estimates of yaw, dimensions, and finger separation also contain errors. The action selector never receives the actual pose, engine, coefficient of friction, mass, random perturbations, trial ID, or evaluator heights. It may use the measured shift, the first closure trace, and the latest orientation for a retry.
* Each layout has a common menu of four first moves and five retry options, generated before choosing which one to score. They include a straight grasp, alignment with an estimated face, a slower motion with a wider final gap, and a quarter-turn across the other dimension. The retry either repeats the original reach or uses a newly estimated center. Compare continuations only after matching the first motion and measured state. Ignore unchosen outcomes. A first success ends the job.
* Score the block center at 240 Hz. Require at least 70 mm above the table throughout the final 60 ticks of a two-second attempt. An object leaving the test envelope fails the job. Missing runs stop the analysis. No layout may be dropped.

## Comparisons

Compare Rumi Adaptive Grasp against a repeated straight grasp, a fresh center with straight fingers, a fixed pair selected on development cases, a searched geometric rule, and a small learned model. Also report two diagnostic variants that prioritize the first lift or omit first-grasp history. Model choices must be frozen before scoring either test. Count correct lifts on the first attempt, rescues, total completions, and resets. Model two seconds for each reach, 0.25 seconds of turnaround on any retry, three seconds to restock each success, and ten seconds to reset each failed job. These are assumptions. Report confirmed lifts divided by total modeled time. Offline search and training are excluded.

Compare with the highest two-try completion count among the five baselines in each engine, breaking ties by higher modeled throughput, then alphabetical name. Use the pooled winner within each engine for both size groups. A pass requires at least ten percentage points more completion, at least 20% fewer final resets relative to the baseline, and higher modeled lifts per hour on the primary grid in **both** engines. Treat zero baseline resets as no possible reduction. This is an engineering criterion. Descriptive paired bootstrap intervals hold the comparator fixed, resample layout IDs within the two size groups, and omit selection and training uncertainty. See score.py for the exact computation.

## Limits

Two ideal servo pads lack arm kinematics and enforce angular constraints. Material models, inertia, and contact solvers may differ. The simulated measurement budget is a proxy. Results cannot establish physical reliability, safe execution, or scientific novelty. A future hardware study requires a separate feasibility decision.
