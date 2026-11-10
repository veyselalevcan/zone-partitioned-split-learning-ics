# Phase 5: resilience and leakage of M+inv (seeds [42, 43, 44, 45, 46])

Script `scripts/08_resilience.py`, summary `scripts/09_resilience_stats.py`. Detection = K1 + invariants at the 1 FA/h point of the operating curve (attack-period normal, DESIGN 5.5).

## D8 single-zone dropout (RQ4a, H3)

| zone offline | s42: detected / lost / only-in-zone | s43: detected / lost / only-in-zone | s44: detected / lost / only-in-zone | s45: detected / lost / only-in-zone | s46: detected / lost / only-in-zone | H3 |
|---|---|---|---|---|---|---|
| none (full) | 30 / – / – | 29 / – / – | 28 / – / – | 30 / – / – | 27 / – / – | |
| Z1 | 25 / 5 [1, 3, 21, 33, 34] / 4 | 25 / 4 [1, 3, 21, 33] / 4 | 25 / 4 [1, 3, 21, 33] / 4 | 26 / 4 [1, 3, 21, 33] / 3 | 23 / 4 [1, 3, 21, 33] / 4 | 3/5 |
| Z2 | 25 / 6 [3, 6, 16, 21, 24, 34] / 6 | 24 / 6 [3, 6, 7, 16, 24, 32] / 7 | 26 / 5 [6, 7, 16, 24, 32] / 9 | 28 / 4 [6, 16, 24, 32] / 6 | 27 / 2 [6, 16] / 6 | 5/5 |
| Z3 | 26 / 4 [7, 16, 17, 41] / 3 | 23 / 6 [7, 16, 17, 23, 32, 41] / 5 | 23 / 5 [7, 16, 23, 26, 41] / 5 | 24 / 6 [7, 16, 17, 23, 32, 41] / 5 | 22 / 5 [7, 16, 23, 26, 41] / 5 | 2/5 |
| Z4 | 26 / 4 [25, 27, 31, 39] / 4 | 25 / 4 [25, 27, 31, 39] / 4 | 25 / 4 [25, 27, 31, 39] / 4 | 27 / 4 [25, 27, 31, 39] / 4 | 23 / 4 [25, 27, 31, 39] / 4 | 5/5 |
| Z56 | 29 / 1 [20] / 1 | 27 / 2 [17, 20] / 2 | 27 / 1 [20] / 1 | 29 / 2 [2, 20] / 3 | 26 / 1 [20] / 1 | 5/5 |

H3 holds in 20 of 25 zone×seed cases. Lost attacks not explained by the only-in-zone bound: s42 Z1 [34]; s42 Z3 [17]; s43 Z3 [17]; s45 Z1 [21]; s45 Z3 [17]

## D9 falsified zone (RQ4b, H4)

| seed | case 1 spoofing: c_z first | case 2 replay: c_z first | replay: detected full -> replay |
|---|---|---|---|
| 42 | 0.67 (n 15) | 0.35 (n 26) | 20 -> 21 |
| 43 | 0.53 (n 15) | 0.31 (n 26) | 19 -> 21 |
| 44 | 0.47 (n 15) | 0.27 (n 26) | 18 -> 21 |
| 45 | 0.60 (n 15) | 0.31 (n 26) | 20 -> 21 |
| 46 | 0.47 (n 15) | 0.27 (n 26) | 17 -> 21 |

Mean share ranked first: case 1 0.55, case 2 0.30 (H4 needs >= 0.70: **not met**).

## D10 embedding inversion (RQ5, H5)

Zone mean R^2 (per tag clipped at 0) / median raw R^2, attacker with 100 % of train normal; mean ± sd over seeds. Detection at 1 FA/h with noise.

| noise k | Z1 | Z2 | Z3 | Z4 | Z56 | 10 % attacker, max zone | detected (lost) per seed |
|---|---|---|---|---|---|---|---|
| 0 | 0.98 ± 0.00 / 0.99 | 0.66 ± 0.08 / 0.82 | 0.73 ± 0.02 / 0.85 | 0.11 ± 0.03 / 0.06 | 0.14 ± 0.06 / -0.02 | 0.98 | 30 29 28 30 27 |
| 0.5 | 0.95 ± 0.00 / 0.95 | 0.64 ± 0.01 / 0.95 | 0.67 ± 0.02 / 0.78 | 0.08 ± 0.03 / 0.01 | 0.15 ± 0.02 / -0.10 | 0.95 | 29(1) 28(1) 28(0) 31(0) 27(0) |
| 1 | 0.87 ± 0.01 / 0.87 | 0.62 ± 0.01 / 0.92 | 0.55 ± 0.03 / 0.61 | 0.06 ± 0.03 / -0.01 | 0.15 ± 0.01 / -0.10 | 0.86 | 29(1) 28(1) 28(0) 30(0) 27(0) |
| 2 | 0.57 ± 0.01 / 0.58 | 0.42 ± 0.01 / 0.62 | 0.29 ± 0.01 / 0.33 | 0.02 ± 0.01 / -0.03 | 0.10 ± 0.01 / -0.10 | 0.56 | 29(1) 28(1) 28(0) 30(0) 27(0) |

H5 (every zone mean R^2 <= 0.5, <= 1 attack lost): **not met**.

