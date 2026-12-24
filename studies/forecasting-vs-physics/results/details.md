# Forecast details

Mean per-recording root mean square error, in milliradians. Lower is better. Each arm has six recordings in B and six in C. The final row in each main table uses the original command times and is outside the selection rule.

## Follower

Wins count recordings with lower whole-second error than **Physics + mean error**. The comparison method was chosen on B and kept for C. End is the last tick.

| Method | B | B end | B wins | C | C end | C wins |
|---|---:|---:|---:|---:|---:|---:|
| Hold position | 147.90 | 197.74 | 0/6 | 125.04 | 135.97 | 0/6 |
| Copy command | 83.04 | 24.16 | 0/6 | 81.30 | 72.45 | 0/6 |
| Fit lag | 34.46 | 19.90 | 0/6 | 30.72 | 30.05 | 0/6 |
| Physics | 6.15 | 7.30 | 2/6 | 5.53 | 4.14 | 2/6 |
| Physics + mean error | 6.12 | 7.14 | — | 5.52 | 3.68 | — |
| T0 | 133.60 | 183.46 | 0/6 | 120.41 | 134.07 | 0/6 |
| Physics + T0 | 6.46 | 7.56 | 1/6 | 6.35 | 4.33 | 1/6 |
| Physics at original times | 4.47 | 5.70 | 6/6 | 4.69 | 3.77 | 4/6 |

### By starting pose and joint

Two recordings per pose and six per joint in each set. These small groups describe where the errors occurred. They do not determine the decision.

| Set | Slice | Lag | Physics | Physics + mean error | T0 | Physics + T0 | Original times |
|---|---|---:|---:|---:|---:|---:|---:|
| B | Pose mid | 42.32 | 6.18 | 6.07 | 157.07 | 6.24 | 4.97 |
| B | Pose high | 29.83 | 7.17 | 6.94 | 114.13 | 7.70 | 5.15 |
| B | Pose side | 31.24 | 5.10 | 5.35 | 129.60 | 5.44 | 3.29 |
| B | shoulder pan | 29.90 | 4.66 | 4.69 | 126.92 | 4.86 | 3.49 |
| B | shoulder lift | 26.63 | 8.18 | 7.78 | 100.63 | 7.64 | 5.94 |
| B | elbow flex | 28.72 | 7.77 | 7.77 | 71.61 | 8.92 | 6.45 |
| B | wrist flex | 46.54 | 5.69 | 5.55 | 135.09 | 5.96 | 4.47 |
| B | wrist roll | 34.69 | 4.24 | 4.56 | 129.67 | 4.32 | 1.58 |
| B | gripper | 15.19 | 2.79 | 3.01 | 90.49 | 3.63 | 1.82 |
| C | Pose mid | 31.23 | 5.61 | 5.65 | 124.09 | 5.96 | 5.05 |
| C | Pose high | 30.38 | 5.08 | 4.82 | 114.37 | 6.49 | 5.00 |
| C | Pose side | 30.54 | 5.92 | 6.08 | 122.76 | 6.61 | 4.02 |
| C | shoulder pan | 18.98 | 4.01 | 3.78 | 80.19 | 5.51 | 3.78 |
| C | shoulder lift | 20.80 | 7.48 | 7.17 | 92.41 | 7.07 | 6.94 |
| C | elbow flex | 37.68 | 7.62 | 7.99 | 124.43 | 9.39 | 6.58 |
| C | wrist flex | 23.91 | 4.44 | 4.63 | 96.05 | 4.66 | 3.76 |
| C | wrist roll | 30.11 | 3.38 | 3.40 | 120.62 | 4.40 | 1.86 |
| C | gripper | 19.40 | 2.11 | 2.15 | 81.42 | 2.05 | 1.76 |

## Leader

Wins count recordings with lower whole-second error than **Physics + mean error**. The comparison method was chosen on B and kept for C. End is the last tick.

| Method | B | B end | B wins | C | C end | C wins |
|---|---:|---:|---:|---:|---:|---:|
| Hold position | 152.62 | 198.62 | 0/6 | 128.76 | 136.10 | 0/6 |
| Copy command | 83.87 | 30.09 | 0/6 | 84.18 | 65.73 | 0/6 |
| Fit lag | 37.94 | 22.31 | 0/6 | 43.10 | 27.11 | 0/6 |
| Physics | 15.80 | 18.67 | 1/6 | 20.56 | 8.87 | 3/6 |
| Physics + mean error | 15.24 | 18.31 | — | 20.44 | 8.81 | — |
| T0 | 141.39 | 187.25 | 0/6 | 114.11 | 113.81 | 0/6 |
| Physics + T0 | 16.34 | 19.46 | 2/6 | 43.40 | 37.34 | 0/6 |
| Physics at original times | 15.98 | 18.97 | 3/6 | 20.49 | 6.91 | 4/6 |

### By starting pose and joint

Two recordings per pose and six per joint in each set. These small groups describe where the errors occurred. They do not determine the decision.

| Set | Slice | Lag | Physics | Physics + mean error | T0 | Physics + T0 | Original times |
|---|---|---:|---:|---:|---:|---:|---:|
| B | Pose mid | 47.29 | 24.16 | 24.04 | 157.57 | 23.59 | 26.29 |
| B | Pose high | 33.93 | 12.23 | 12.09 | 121.25 | 13.12 | 11.54 |
| B | Pose side | 32.59 | 11.00 | 9.59 | 145.35 | 12.32 | 10.12 |
| B | shoulder pan | 34.37 | 10.13 | 8.86 | 132.93 | 10.24 | 9.54 |
| B | shoulder lift | 25.99 | 9.28 | 8.97 | 97.98 | 8.99 | 7.63 |
| B | elbow flex | 47.63 | 31.32 | 30.34 | 92.17 | 34.06 | 33.93 |
| B | wrist flex | 48.22 | 11.13 | 11.18 | 150.80 | 11.08 | 10.38 |
| B | wrist roll | 32.20 | 6.16 | 5.98 | 123.85 | 4.77 | 3.81 |
| B | gripper | 11.74 | 3.89 | 4.01 | 90.26 | 3.53 | 1.91 |
| C | Pose mid | 40.08 | 22.01 | 21.75 | 124.38 | 26.22 | 21.31 |
| C | Pose high | 40.99 | 20.66 | 21.00 | 102.42 | 33.86 | 21.11 |
| C | Pose side | 48.23 | 19.01 | 18.56 | 115.52 | 70.13 | 19.07 |
| C | shoulder pan | 25.55 | 5.98 | 6.10 | 76.59 | 6.70 | 5.62 |
| C | shoulder lift | 20.41 | 10.38 | 10.43 | 83.86 | 10.48 | 9.83 |
| C | elbow flex | 76.24 | 45.98 | 45.42 | 131.37 | 103.78 | 46.76 |
| C | wrist flex | 33.32 | 12.43 | 12.27 | 73.93 | 11.99 | 11.66 |
| C | wrist roll | 32.93 | 4.33 | 4.84 | 99.15 | 4.39 | 2.52 |
| C | gripper | 18.45 | 2.39 | 2.48 | 87.09 | 2.40 | 1.84 |
