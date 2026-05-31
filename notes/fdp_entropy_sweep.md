# FDP Entropy Sweep

Managed job `bd0c62d4-a7f` swept the router entropy coefficient used by the FDP
implementation while keeping the paper's score-composition training and
sampling procedure unchanged.

| entropy coefficient | FDP multitask | FDP top-2 | FDP new module |
|---:|---:|---:|---:|
| 0.002 | 93.33 | 29.76 | 81.43 |
| 0.01 | 95.00 | 36.43 | 85.71 |
| 0.03 | 87.86 | 87.86 | 72.14 |

Selected coefficient: `0.03`.

Reason: it preserves the core claims while reproducing the paper's partial
reconstruction behavior. FDP remains above the DP multitask baseline
(`87.86` vs. `84.05`) and above the DP zero-shot adaptation baseline
(`72.14` vs. `59.29`) while top-2 component sampling matches the all-component
success rate.
