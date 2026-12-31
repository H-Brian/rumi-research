# Would you pick the same controller for one job?

**Rumi Robotics · 31 December 2026 · Reanalysis of published results**

Suppose your arm needs to place one object **between** two others. In simulation, a planning agent using Galaxea finished 7 of 9 attempts, ahead of Galaxea alone at 5 of 9. On the physical SO-101 the order flipped, 5 to 6. One more successful attempt would have erased the physical gap.

Across all 45 layouts, the five controllers finished in exactly the same order in simulation and on the physical arm. Within individual jobs, **34 pairs agreed, 5 reversed, and 11 tied in at least one setting**. None of the five physical gaps in the reversals could pass a two-sided exact paired test at 5%, even under the most favorable pairing consistent with that family's counts. The smallest attainable p-value was 0.125.

**Decision.** If that placement task matters, retest the agent and Galaxea on fresh, matched layouts before switching. Record each attempt's layout ID, outcome, elapsed time including waits, and human interventions. A faster option could be more useful even if it wins fewer attempts. These data alone cannot establish a reliable winner for this job.

## Where the rankings changed

The entries are successful attempts out of nine, in the order shown. All five reversals are listed.

| Job | First system vs second | Simulation | Physical arm | Possible two-sided p on arm |
|---|---|---|---|---|
| One object in bin | Galaxea vs GR00T | 8–9 | 7–3 | .125–.289 |
| One object in bin | GR00T vs MolmoAct2 | 9–5 | 3–5 | .500–.727 |
| One object in bin | π0.5 vs MolmoAct2 | 7–5 | 3–5 | .500–.727 |
| Between | Agent vs Galaxea | 7–5 | 5–6 | 1.000 |
| Move | GR00T vs π0.5 | 4–6 | 4–1 | .250–.375 |

The 50 comparisons reuse the same layouts and systems. Five reversals out of 50 describe this table only. A reversal counts whenever the two differences have opposite signs. A zero on either side counts as a tie. Of the 39 comparisons with a strict order in both settings, 5 reversed. We did no new physical trials.

## Why release per-attempt data?

On the **Next to** task, the agent succeeded on eight layouts and Galaxea on two. If both Galaxea successes occurred where the agent succeeded, the agent alone won on six layouts and Galaxea alone on zero. If the two systems shared just one success, the corresponding counts were seven and one. These possibilities give two-sided exact p-values of .03125 and .0703125. The conclusion at 5% depends on *which* attempts succeeded.

We ran two diagnostics over the same counts.

- **Jiang et al. aggregate screen.** We implemented the October binary cutoffs using three object-split strata with three layouts each. For each pair in [pairs.csv](pairs.csv), the first system is the candidate and the second the baseline, in the published controller order. The columns ending in `_jiang` reproduce the authors' one-sided, normal-approximation classification at 5%. We matched their [reference implementation](https://github.com/ripl/ManipulationBenchmarkAudit/blob/a5ad04ab0f26d46680c4d1c24911c728d37f7d16/statistical_significance/code/generate_significance_categories.py) for all 100 ordered pairs of success counts from zero to nine. Eleven physical contrasts meet the sufficient cutoff. Three observations per stratum make the normal approximation particularly fragile. The ordering was known when we ran this exploratory analysis.
- **Exact paired sensitivity check.** For counts x and y on n shared layouts, the number of shared successes ranges from max(0, x+y−n) to min(x,y). For each possible overlap c, we compute the two-sided exact McNemar p-value for x−c versus y−c wins, doubling the smaller binomial tail and capping it at one. This conditions on the number of discordant outcomes and assumes independent layouts with equally likely directions of disagreement under the null. The resulting range uses only that family's margins. Other information could narrow it. It is a range of possible tests, not a confidence interval.

| Setting | All pairings below .05 | Some pairings below .05 | No pairing below .05 |
|---|---:|---:|---:|
| Simulation | 3 | 1 | 46 |
| Physical arm | 3 | 2 | 45 |

The screens differ in direction, stratification, and approximation. These counts cannot establish that a particular method is better. With 50 comparisons per setting, a Bonferroni threshold is .001. Even perfect separation in nine matched attempts gives a minimum two-sided p of .00390625. None can clear that adjusted threshold. Inconclusive differences leave open the possibility of important real effects. We have not tested an interaction between environment and policy, run new training, or audited the other three Jiang diagnostics here.

## Which LIBERO figure?

The [June preprint](https://arxiv.org/abs/2606.04233v1) reports 19.8%. We counted the authors' [13 October release rows](https://github.com/ripl/ManipulationBenchmarkAudit/blob/a5ad04ab0f26d46680c4d1c24911c728d37f7d16/statistical_significance/significance_categories/all_comparisons.csv), keeping Spatial, Object, and Goal as in their [summary](https://github.com/ripl/ManipulationBenchmarkAudit/blob/a5ad04ab0f26d46680c4d1c24911c728d37f7d16/analysis/release_current_values/statistical_significance_pie_counts.csv). Long10 is outside that denominator.

**144 of 789 comparisons (18.3%)** met the authors' sufficient cutoff. Another 165 were indeterminate, 117 improved but missed the necessary cutoff, and 363 did not improve. The denominator includes regressions and ties. These are aggregate classifications across comparisons. They do not estimate how many papers are correct.

## Reproduce

From this folder, use Python 3.10+ with the standard library. Tested on CPython 3.12.16, CPU only. The checked-in counts support an offline run.

```sh
python3 -B analyze.py
python3 -B -m unittest -v
```

For an optional source refresh, run `python3 -B libero.py` with internet access or `python3 -B libero.py /path/to/all_comparisons.csv` with the pinned original. It verifies the file digest and regenerates [libero.csv](libero.csv). Then rerun the two commands above. [summary.json](summary.json) and [pairs.csv](pairs.csv) contain the results. Positive gaps favor the first system.

[so101.csv](so101.csv) transcribes and rearranges the five family rows of Table 7 in Truman Hickok, [*SO-101 Bench: Accessible Spatial Manipulation*](https://arxiv.org/html/2610.36420v1), Appendix B, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Totals match Table 6. The controller keys in column order refer to GPT-6.1 Sol (PyRUA) + Galaxea 0.5, Galaxea 0.5, GR00T N1.7, π0.5, and MolmoAct2-SO101. Each policy ran the same 45 layouts in each domain. The paper's separate 916-episode simulated leaderboard does not enter this analysis.
