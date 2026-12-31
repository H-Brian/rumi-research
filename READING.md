# Reading notes · Ideas for affordable robotics

Updated December 31, 2026 · H-Brian · [Research program](AGENDA.md#research-program)

For an overview of academic robotics, start with the [field guide](FIELD_GUIDE.md). It pairs earlier work with recent studies and explains which questions are still open. The notes below follow ideas across disciplines.

## General models and useful work

**[Chris Paxton · Is Robot Learning Over?](https://itcanthink.substack.com/p/is-robot-learning-over)** If a general model can choose targets, ask which parts still require local sensing, feedback, or new demonstrations. Track how long it takes to reach useful performance after the first successful example. [Try the debate and workload exercise](https://rumirobotics.com/primer/#is-robot-learning-over).

**[Nguyen et al. · RoboColosseum](https://arxiv.org/html/2611.02497v1#S4.T2)** The open track tested unfamiliar tasks. The fine-tuning track gave specialist policies 100 demonstrations per job. The tasks, starting checkpoints, and metrics also changed. Cross-track differences cannot isolate the effect of training. In our [recount](studies/so101-workload/), π0.5 earned 64% average progress on the cube-and-drawer task but completed 12 of 25 jobs. G0.5 averaged 63% progress and completed 15. Rewarding progress and paying for finished work can favor different choices.

**[Dyna · Dyna-1](https://www.dyna.co/research/dyna-1)** The company reports more than 850 napkins folded over 24 hours, 99.4% success, about 60% of human speed, and zero interventions. These figures address different questions. A buyer would also want the quality standard, staffing and restocking assumptions, failed runs, and replication across shifts. Treat the account as one vendor’s report.

## End-of-year reading notes

**[NVIDIA Seattle Robotics Lab](https://research.nvidia.com/labs/srl/projects/vla-iclr-2027/)** · Six of 1,162 robotics submissions matched a search for data quality or curation in titles or keywords. The count says how papers were labeled. It misses relevant work under other names.

**[Mulligan](https://arxiv.org/abs/2610.05882)** · The authors used failures and gaps in practice to guide teaching on three physical tasks. Our simulation tests a simple version and charges for the time spent finding misses.

**[Jiang and colleagues](https://github.com/ripl/ManipulationBenchmarkAudit/blob/a5ad04ab0f26d46680c4d1c24911c728d37f7d16/analysis/release_current_values/statistical_significance_pie_counts.csv)** · Of 789 LIBERO comparisons across three suites, 144 met the October significance criterion (18.3%), 165 were inconclusive, 117 improved too little to qualify, and 363 showed no gain. The June figure of 19.8% used the earlier analysis.

**[SO-101 Bench](https://arxiv.org/html/2610.36420v1#A2.T7)** · The systems ranked in the same order across 45 layouts overall. Our recount found five ranking reversals in 50 within-job comparisons. Nine layouts per job make the gaps uncertain.

**[AllenAI’s evaluation release](https://github.com/allenai/vla-evaluation-harness/releases/tag/v0.11.0)** · Correcting a camera input changed the GR00T N1.6 mean on six SimplerEnv tasks from 59.0% to 70.8%. Check the software used to run the test before attributing a gain to training.

**[Physical Intelligence’s π1 report](https://www.pi.website/blog/pi1)** · The reported horizon of nearly seven minutes uses a human expert’s task time at 50% estimated progress. Robot uptime requires its own measurement.

[Try a controller choice](https://rumirobotics.com/primer/#leaderboard-lab) · [Technical recount](studies/so101-ranking/)

## From another field to a robot experiment

The papers below motivate proposed comparisons. The authors’ findings apply to their own settings. A transfer to our arm needs a separate test.

| Source | Idea we can borrow | Proposed experiment or limit |
| --- | --- | --- |
| [Krause, Singh, and Guestrin, JMLR 2008](https://www.jmlr.org/papers/v9/krause08a.html) | Choose sensor locations that reveal information about unmeasured places. | Choose four more demonstration starts and compare with even spacing. A good sampling pattern alone cannot establish a better grasp. |
| [Sirigiri and colleagues, FAKTUAL, 2026 preprint](https://arxiv.org/abs/2603.11634) | Select varied motion trajectories from existing demonstrations. | Compare against prior selection methods when recordings exist. Choosing what to record next has a different information budget. |
| [Zhang and Shell, 2020](https://arxiv.org/abs/2005.10994) | Consider sensing and planning together. | Test whether a changed approach path keeps the target visible without adding time or disturbing the part. |
| [Luby, Sinclair, and Zuckerman, 1993, PDF](https://www.cs.utexas.edu/~diz/pubs/speedup.pdf) | Study when to restart a randomized computation. | Compare a retry and a reset. A missed grasp can move the object, so a new attempt depends on the old one. |
| [Walke and colleagues, CoRL](https://proceedings.mlr.press/v205/walke23a.html) and [Chen and colleagues, CoRL](https://proceedings.mlr.press/v229/chen23e.html) | Robots can learn to reset tasks or switch skills to recover. | Test whether a simple repositioning rule suffices before training another policy. |
| [NASA, detectable flaw sizes, 2023](https://ntrs.nasa.gov/citations/20230008599) | Relate inspection performance to physical defect size. | Use known gaps under a ring and separate measurements. Aerospace acceptance thresholds do not transfer to this task. |
| [Chen, Hassani, and Krause, AISTATS 2017](https://proceedings.mlr.press/v54/chen17b.html) | Choose tests when observations are noisy and correlated. | Compare another view with waiting. A moving object can change state between observations. |

## Earlier sources and open questions

| Source | Date | Question for an affordable-robot builder |
|---|---|---|
| [James Wigglesworth interview](https://www.youtube.com/watch?v=dg2QFyRRjfk&t=902s) | June 11, 2026 | Do corrective demonstrations improve the policy at an equal budget? |
| [Neil Nie, Scaling Robotics](https://mirurobotics.substack.com/p/going-full-stack-in-robotics-neil) | Dec 14, 2026 | Can we distinguish bad data, a controller problem, and a model limitation? |
| [Josh Gao, Training Data](https://sequoiacap.com/podcast/inside-the-robot-data-factory-how-mecka-sensorizes-humans-to-train-robots) | Oct 20, 2026 | Which data checks predict usable observations, not merely readable files? |
| [Physical Intelligence, Training Data](https://sequoiacap.com/podcast/training-general-robots-for-any-task-physical-intelligences-karol-hausman-and-tobi-springenberg) and [RECAP paper](https://www.pi.website/download/pistar06.pdf) | Jan 6, 2026 interview | How do corrective and autonomous attempts contribute to learned behavior? |
| [Douglas Tilley, Asim](https://www.youtube.com/watch?v=Q7wZcvekRqo) | Dec 15, 2026 | Does a policy survive changes in physical conditions? |
| [Active factor-based evaluation](https://arxiv.org/abs/2607.14439) | July 16, 2026 | Can a small test budget identify the same failure-prone conditions? Authors report savings, not our replication. |
| [Quality over Quantity](https://arxiv.org/abs/2603.09056) | March 10, 2026 | Do trajectory influence scores beat inexpensive data-selection controls? |
| [Poke & Wiggle, reality-verified simulators](https://pokeandwiggle.com/blog/scaling-reality-verified-simulators) | Dec 10, 2026 | Which predictions survive physical trials? |
| [RoboColosseum](https://huggingface.co/docs/lerobot/en/robocolosseum) | Nov 2026 paper | Can public physical recordings, including failures, serve as an independent outcome reference? Check license, revision, and split first. |
| [Foxglove Datasets](https://foxglove.dev/blog/introducing-foxglove-datasets) and [Rerun](https://rerun.com/docs/getting-started/what-is-rerun) | Current Dec 2026 | Reuse existing data viewers and curation tools. Build new code to address gaps that affect a robot’s performance. |

Read the linked primary papers, release notes, and transcripts before using a specific claim. Keep author claims, independently reproduced findings, and proposed experiments separate. Do not present data quality proxies, simulations, or reports of deployment as proof of policy performance or real-world reliability.
