# Encoder-family robustness: Transformer AE (DESIGN 14, post-hoc, secondary), SWaT 2015

Seeds [42, 43, 44, 45, 46]; 36 scored attacks; operating points by the primary rule; d = 8 zone embeddings.

## Detected attacks (mean over seeds, min-max)

| variant | code | 0.5 FA/h | 1 FA/h | 2 FA/h | on_share @1 | -mean @1 FA/h |
|---|---|---|---|---|---|---|
| Central-T | B0-T | 29.2 (29-30) | 30.2 (29-31) | 31.0 (31-31) | 0.020 | - |
| Zone-Local-T | B1-T | 21.4 (19-24) | 24.2 (21-30) | 29.2 (24-31) | 0.066 | 26.4 |
| Zone-Local+Inv-T | B2-T | 27.6 (27-28) | 28.2 (27-30) | 30.0 (28-31) | 0.060 | 29.6 |
| Split-Fusion-T | M-T | 26.2 (25-29) | 28.2 (27-29) | 29.4 (27-31) | 0.041 | 26.0 |
| Split-Fusion+Inv-T | M+inv-T | 29.2 (28-30) | 29.6 (29-30) | 30.4 (29-32) | 0.036 | 29.8 |

## Within family: attack-level tests (DESIGN 11 tests; secondary, uncorrected)

| point | comparison | diff [95 % CI] | attacks with d != 0 | perm p | majority (ref/new, p) | pooled (ref/new, p) |
|---|---|---|---|---|---|---|
| 0.5 FA/h | Split-Fusion-T vs Zone-Local-T | +4.8 [+1.6, +8.4] | 10 | 0.0098 (exact) | 1/5, 0.219 | 4/28, 0.0000 |
| 0.5 FA/h | Split-Fusion+Inv-T vs Central-T | +0.0 [-1.8, +2.2] | 3 | 1.0000 (exact) | 1/1, 1.000 | 4/4, 1.0000 |
| 0.5 FA/h | Split-Fusion+Inv-T vs Zone-Local+Inv-T | +1.6 [-0.4, +4.4] | 3 | 0.5000 (exact) | 1/2, 1.000 | 3/11, 0.0574 |
| 1.0 FA/h | Split-Fusion-T vs Zone-Local-T | +4.0 [+1.2, +7.2] | 9 | 0.0195 (exact) | 0/7, 0.016 | 6/26, 0.0005 |
| 1.0 FA/h | Split-Fusion+Inv-T vs Central-T | -0.6 [-2.8, +1.8] | 4 | 0.7500 (exact) | 2/1, 1.000 | 8/5, 0.5811 |
| 1.0 FA/h | Split-Fusion+Inv-T vs Zone-Local+Inv-T | +1.4 [-0.4, +4.0] | 3 | 0.5000 (exact) | 0/2, 0.500 | 3/10, 0.0923 |
| 2.0 FA/h | Split-Fusion-T vs Zone-Local-T | +0.2 [-2.0, +2.4] | 10 | 1.0000 (exact) | 1/1, 1.000 | 10/11, 1.0000 |
| 2.0 FA/h | Split-Fusion+Inv-T vs Central-T | -0.6 [-3.6, +2.4] | 5 | 0.7500 (exact) | 1/1, 1.000 | 9/6, 0.6072 |
| 2.0 FA/h | Split-Fusion+Inv-T vs Zone-Local+Inv-T | +0.4 [-1.4, +2.4] | 5 | 0.8125 (exact) | 0/1, 1.000 | 6/8, 0.7905 |

## Reading rule (DESIGN 14.4, fixed before the runs)

- Fusion gain (Split-Fusion-T vs Zone-Local-T, 1 FA/h): diff +4.0, permutation p = 0.0195 -> **replicates**.
- Non-inferiority (Split-Fusion+Inv-T vs Central-T, 1 FA/h, margin -1): diff -0.6, CI [-2.8, +1.8] -> **does not replicate**.

## Across family at 1 FA/h (descriptive only; no claim that one family is better)

| variant | LSTM mean (min-max) | Transformer mean (min-max) | T - LSTM per seed |
|---|---|---|---|
| Central | 29.2 (28-30) | 30.2 (29-31) | +1, +1, +0, +2, +1 |
| Zone-Local | 20.8 (18-23) | 24.2 (21-30) | -1, +2, +12, +0, +4 |
| Zone-Local+Inv | 27.0 (26-28) | 28.2 (27-30) | +0, +1, +4, +0, +1 |
| Split-Fusion | 24.8 (22-28) | 28.2 (27-29) | +0, +5, +4, +1, +7 |
| Split-Fusion+Inv | 29.2 (27-31) | 29.6 (29-30) | +0, +1, +0, -2, +3 |

## Training (epochs run incl. 5 maintenance epochs; fallback lr per DESIGN 14.1)

| model | epochs per seed | s per seed (mean) | fallback used |
|---|---|---|---|
| B0-T | 25, 25, 25, 25, 25 | 1515 | none |
| B1-T/Z1 | 25, 25, 25, 25, 25 | 703 | none |
| B1-T/Z2 | 25, 25, 25, 25, 25 | 726 | none |
| B1-T/Z3 | 25, 25, 25, 25, 25 | 774 | none |
| B1-T/Z4 | 25, 24, 21, 25, 25 | 703 | none |
| B1-T/Z56 | 25, 25, 25, 25, 25 | 712 | none |
| M-T | 16, 25, 19, 23, 25 | 3199 | none |

## Communication (DESIGN 14.5)

Operation is unchanged (h_z is still 8 floats per zone per second). Split-learning training traffic (19_comm_cost.py count, 53.2 MB per epoch): Split-Fusion-T 1150 MB per run (epochs [16, 25, 19, 23, 25]) vs Split-Fusion (LSTM) 1267 MB (epochs [19, 25, 25, 25, 25]).

