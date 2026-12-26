# Exploratory arm play and starting yaw

Run `python extra.py` from this directory after installing [the same environment](README.md). This reads [the follow-up grid](../extra.csv), the previous result file and the original input grid. It uses [the shared play function](../followup.py) inside a temporary wrapper around the frozen joint target generator. The shoulder starts at the commanded angle and keeps its transmitted angle inside a band of half-width 0°, 0.25° or 0.50° about each new request. The elbow, wrist, slide and finger targets remain unchanged. This approximates directional lost motion at the command level. It does not model gear tooth contact or estimate a physical arm's backlash.

The script runs the 82 cases twice in fresh scenes and checks the eight development controls and every matching original case without added play. The comparisons include every output field except the reassigned row ID. It requires exact repeat output before writing [extra-out.csv](extra-out.csv). Each pair shares the start and differs in whether it applies the automatic correction. The starting yaw comparison uses a 3 mm offset with either 0° or 15° initial cube rotation. The shoulder play comparison uses the same seven nominal offsets as the clean feedback test.

Both repetitions passed all controls, matched each other on all 82 rows and matched the original simulation on all 40 overlapping settings, including all 14 zero-play rows.

| Starting condition | No feedback | With feedback |
|---|---:|---:|
| 0° starting yaw | 0/8 | 8/8 |
| 15° starting yaw | 0/8 | 2/8 |
| No shoulder play | 3/7 | 7/7 |
| ±0.25° shoulder play | 3/7 | 7/7 |
| ±0.50° shoulder play | 0/7 | 2/7 |

A lateral adjustment alone did not reliably compensate for starting rotation or larger shoulder play. The results describe this simulated arm and grid.
