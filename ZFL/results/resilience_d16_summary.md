# Phase 5: resilience and leakage of M+inv_d16 (seeds [42, 43, 44, 45, 46])

Script `scripts/08_resilience.py`, summary `scripts/09_resilience_stats.py`. Detection = K1 + invariants at the 1 FA/h point of the operating curve (attack-period normal, DESIGN 5.5).

## D10 embedding inversion (RQ5, H5)

Zone mean R^2 (per tag clipped at 0) / median raw R^2, attacker with 100 % of train normal; mean ± sd over seeds. Detection at 1 FA/h with noise.

| noise k | Z1 | Z2 | Z3 | Z4 | Z56 | 10 % attacker, max zone | detected (lost) per seed |
|---|---|---|---|---|---|---|---|
| 0 | 0.99 ± 0.00 / 0.99 | 0.62 ± 0.07 / 0.73 | 0.69 ± 0.09 / 0.83 | 0.11 ± 0.02 / 0.08 | 0.14 ± 0.04 / -0.05 | 0.99 | 29 29 29 30 28 |
| 0.5 | 0.96 ± 0.00 / 0.96 | 0.65 ± 0.02 / 0.95 | 0.71 ± 0.02 / 0.82 | 0.08 ± 0.03 / 0.01 | 0.16 ± 0.01 / -0.10 | 0.96 | 29(0) 29(0) 29(0) 29(1) 29(1) |
| 1 | 0.93 ± 0.00 / 0.93 | 0.64 ± 0.01 / 0.95 | 0.65 ± 0.01 / 0.76 | 0.07 ± 0.02 / 0.00 | 0.15 ± 0.01 / -0.10 | 0.92 | 29(0) 28(1) 29(0) 29(1) 28(1) |
| 2 | 0.75 ± 0.01 / 0.75 | 0.52 ± 0.03 / 0.77 | 0.48 ± 0.02 / 0.56 | 0.04 ± 0.02 / -0.01 | 0.12 ± 0.01 / -0.10 | 0.73 | 28(1) 28(1) 28(1) 29(1) 28(1) |

H5 (every zone mean R^2 <= 0.5, <= 1 attack lost): **not met**.

