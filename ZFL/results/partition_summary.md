# Partition ablation, SWaT 2015 (DESIGN 15.B, post-hoc, secondary)

Seeds [42, 43, 44, 45, 46]; 36 scored attacks; learned scores only (no invariants); stage partition re-evaluated from the saved B1 / M models; random partitions R1-R5 (numpy seed 1000 + r).

## Detected attacks (mean over seeds)

| partition | Zone-Local 0.5 / 1 / 2 | Split-Fusion 0.5 / 1 / 2 |
|---|---|---|
| stage | 16.4 / 19.6 / 29.0 | 21.8 / 24.6 / 28.6 |
| R1 | 19.6 / 20.2 / 27.8 | 21.0 / 21.8 / 24.6 |
| R2 | 14.8 / 18.2 / 22.0 | 18.0 / 20.4 / 24.0 |
| R3 | 16.2 / 21.8 / 29.2 | 15.2 / 19.6 / 27.4 |
| R4 | 15.4 / 18.2 / 27.0 | 13.2 / 19.0 / 25.0 |
| R5 | 18.2 / 18.8 / 22.6 | 15.8 / 19.0 / 22.6 |

## Fusion gain per partition (Split-Fusion vs Zone-Local, attack-level tests)

| point | comparison | diff [95 % CI] | attacks with d != 0 | perm p | majority (ref/new, p) | pooled (ref/new, p) |
|---|---|---|---|---|---|---|
| 0.5 FA/h | M (stage) vs B1 (stage) | +5.4 [+2.8, +8.6] | 13 | 0.0002 (exact) | 0/4, 0.125 | 0/27, 0.0000 |
| 0.5 FA/h | M (R1) vs B1 (R1) | +1.4 [-0.8, +3.8] | 11 | 0.3506 (exact) | 0/3, 0.250 | 9/16, 0.2295 |
| 0.5 FA/h | M (R2) vs B1 (R2) | +3.2 [+0.6, +6.2] | 11 | 0.0498 (exact) | 1/5, 0.219 | 4/20, 0.0015 |
| 0.5 FA/h | M (R3) vs B1 (R3) | -1.0 [-3.6, +2.0] | 10 | 0.6152 (exact) | 3/1, 0.625 | 13/8, 0.3833 |
| 0.5 FA/h | M (R4) vs B1 (R4) | -2.2 [-5.8, +1.0] | 11 | 0.2793 (exact) | 2/2, 1.000 | 19/8, 0.0522 |
| 0.5 FA/h | M (R5) vs B1 (R5) | -2.4 [-4.6, -0.4] | 13 | 0.0461 (exact) | 2/1, 1.000 | 18/6, 0.0227 |
| 1.0 FA/h | M (stage) vs B1 (stage) | +5.0 [+2.4, +8.0] | 12 | 0.0005 (exact) | 0/5, 0.062 | 2/27, 0.0000 |
| 1.0 FA/h | M (R1) vs B1 (R1) | +1.6 [-0.6, +4.0] | 11 | 0.2734 (exact) | 0/3, 0.250 | 11/19, 0.2005 |
| 1.0 FA/h | M (R2) vs B1 (R2) | +2.2 [+0.0, +4.6] | 9 | 0.1016 (exact) | 2/3, 1.000 | 6/17, 0.0347 |
| 1.0 FA/h | M (R3) vs B1 (R3) | -2.2 [-5.4, +0.8] | 17 | 0.2052 (exact) | 7/1, 0.070 | 22/11, 0.0801 |
| 1.0 FA/h | M (R4) vs B1 (R4) | +0.8 [-3.2, +4.6] | 12 | 0.7822 (exact) | 2/4, 0.688 | 14/18, 0.5966 |
| 1.0 FA/h | M (R5) vs B1 (R5) | +0.2 [-2.6, +2.8] | 12 | 1.0000 (exact) | 2/2, 1.000 | 14/15, 1.0000 |
| 2.0 FA/h | M (stage) vs B1 (stage) | -0.4 [-2.4, +1.2] | 8 | 0.8438 (exact) | 1/0, 1.000 | 12/10, 0.8318 |
| 2.0 FA/h | M (R1) vs B1 (R1) | -3.2 [-5.2, -1.4] | 19 | 0.0033 (exact) | 2/1, 1.000 | 26/10, 0.0113 |
| 2.0 FA/h | M (R2) vs B1 (R2) | +2.0 [-0.4, +4.6] | 12 | 0.1836 (exact) | 2/5, 0.453 | 9/19, 0.0872 |
| 2.0 FA/h | M (R3) vs B1 (R3) | -1.8 [-3.8, +0.2] | 12 | 0.1396 (exact) | 0/1, 1.000 | 14/5, 0.0636 |
| 2.0 FA/h | M (R4) vs B1 (R4) | -2.0 [-4.6, +0.4] | 14 | 0.1803 (exact) | 3/1, 0.625 | 16/6, 0.0525 |
| 2.0 FA/h | M (R5) vs B1 (R5) | +0.0 [-3.2, +3.2] | 12 | 1.0000 (exact) | 3/3, 1.000 | 16/16, 1.0000 |

## Partition contrast and zone-local loss

| point | quantity | value [95 % CI] | attacks with d != 0 | perm p |
|---|---|---|---|---|
| 0.5 FA/h | Delta = gain(stage) - mean gain(random) | +5.60 [+3.00, +8.60] | 21 | 0.0001 (mc) |
| 0.5 FA/h | mean gain over random partitions | -0.20 [-2.08, +1.80] | 19 | 0.8851 (exact) |
| 0.5 FA/h | Zone-Local random - Zone-Local stage | +0.44 [-3.04, +3.92] | 19 | 0.8245 (exact) |
| 1.0 FA/h | Delta = gain(stage) - mean gain(random) | +4.48 [+1.84, +7.36] | 20 | 0.0026 (exact) |
| 1.0 FA/h | mean gain over random partitions | +0.52 [-1.44, +2.32] | 21 | 0.6302 (mc) |
| 1.0 FA/h | Zone-Local random - Zone-Local stage | -0.16 [-3.04, +2.64] | 20 | 0.9347 (exact) |
| 2.0 FA/h | Delta = gain(stage) - mean gain(random) | +0.60 [-1.12, +2.28] | 22 | 0.5304 (mc) |
| 2.0 FA/h | mean gain over random partitions | -1.00 [-2.20, +0.08] | 22 | 0.1221 (mc) |
| 2.0 FA/h | Zone-Local random - Zone-Local stage | -3.28 [-5.92, -0.72] | 21 | 0.0192 (mc) |
- Monotone-branch rule (15.D): differs from the primary rule in 2 of 180 variant-seed-point cases: [('R1', 'B1-R1', 45, '2.0'), ('R1', 'B1-R1', 46, '2.0')].

## Reading rule (DESIGN 15.B3, fixed before the runs)

- At 1 FA/h: Delta +4.48 (p = 0.0026); mean random-partition gain +0.52 (p = 0.6302) -> **the zone partition matters**.

