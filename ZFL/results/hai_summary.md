# HAI 20.07 second plant (DESIGN 15.A, post-hoc, secondary)

Seeds [42, 43, 44, 45, 46]; 38 attacks (13 target two or more processes); 108.92 h of scored test normal; d = 8.

## Detected attacks (mean over seeds, min-max)

| variant | code | 0.5 FA/h | 1 FA/h | 2 FA/h | on_share @1 | multi-process @1 | zone acc (default thr.) |
|---|---|---|---|---|---|---|---|
| Central | H-B0 | 30.0 (29-32) | 31.8 (29-35) | 31.8 (29-35) | 0.290 | 12.8 of 13 | 0.97 |
| Zone-Local | H-B1 | 35.6 (35-38) | 36.0 (35-38) | 36.0 (35-38) | 0.423 | 13.0 of 13 | 1.00 |
| Split-Fusion | H-M | 38.0 (38-38) | 38.0 (38-38) | 38.0 (38-38) | 1.000 | 13.0 of 13 | 0.84 |
| Frozen-Fusion | H-Mfrozen | 36.0 (35-38) | 36.6 (36-38) | 36.6 (36-38) | 0.454 | 13.0 of 13 | 0.97 |
| Zone-Local (tag-mean) | H-B1-mean | 34.4 (32-36) | 34.6 (32-36) | 34.8 (33-36) | 0.306 | 12.8 of 13 | 1.00 |
| Split-Fusion (tag-mean) | H-M-mean | 30.0 (29-34) | 33.2 (31-36) | 33.8 (31-36) | 0.314 | 13.0 of 13 | 0.88 |
| Frozen-Fusion (tag-mean) | H-Mfrozen-mean | 34.8 (34-36) | 35.0 (34-36) | 35.0 (34-36) | 0.386 | 13.0 of 13 | 1.00 |

## Attack-level tests (DESIGN 11; secondary, uncorrected)

| point | comparison | diff [95 % CI] | attacks with d != 0 | perm p | majority (ref/new, p) | pooled (ref/new, p) |
|---|---|---|---|---|---|---|
| 0.5 FA/h | Split-Fusion vs Zone-Local | +2.4 [+0.0, +5.6] | 3 | 0.2500 (exact) | 0/3, 0.250 | 0/12, 0.0005 |
| 0.5 FA/h | Split-Fusion vs Central | +8.0 [+3.6, +13.0] | 9 | 0.0039 (exact) | 0/9, 0.004 | 0/40, 0.0000 |
| 0.5 FA/h | Split-Fusion vs Frozen-Fusion | +2.0 [+0.0, +4.4] | 3 | 0.2500 (exact) | 0/2, 0.500 | 0/10, 0.0020 |
| 1.0 FA/h | Split-Fusion vs Zone-Local | +2.0 [+0.0, +4.4] | 3 | 0.2500 (exact) | 0/2, 0.500 | 0/10, 0.0020 |
| 1.0 FA/h | Split-Fusion vs Central | +6.2 [+2.6, +10.4] | 9 | 0.0039 (exact) | 0/6, 0.031 | 0/31, 0.0000 |
| 1.0 FA/h | Split-Fusion vs Frozen-Fusion | +1.4 [+0.0, +3.6] | 2 | 0.5000 (exact) | 0/2, 0.500 | 0/7, 0.0156 |
| 2.0 FA/h | Split-Fusion vs Zone-Local | +2.0 [+0.0, +4.4] | 3 | 0.2500 (exact) | 0/2, 0.500 | 0/10, 0.0020 |
| 2.0 FA/h | Split-Fusion vs Central | +6.2 [+2.6, +10.4] | 9 | 0.0039 (exact) | 0/6, 0.031 | 0/31, 0.0000 |
| 2.0 FA/h | Split-Fusion vs Frozen-Fusion | +1.4 [+0.0, +3.6] | 2 | 0.5000 (exact) | 0/2, 0.500 | 0/7, 0.0156 |

## Reading rule (DESIGN 15.A7, fixed before the runs)

- Fusion gain (Split-Fusion vs Zone-Local, 1 FA/h): +2.0, p = 0.2500 -> **does not replicate on HAI**.
- Gradients (Split-Fusion vs Frozen-Fusion, 1 FA/h): +1.4, p = 0.5000 -> **not shown to matter**.
- Split-Fusion vs Central (descriptive, no invariants on HAI): +6.2 [+2.6, +10.4], margin -1 shown for reference only.

## Monotone-branch rule (DESIGN 8.2, added in 15.D after the primary-rule results; secondary)

Primary-rule points with on_share >= 0.99 at 1 FA/h (alarm on for all test normal): H-B1 seeds [46]; H-M seeds [42, 43, 44, 45, 46]; H-Mfrozen seeds [46].

| variant | code | 0.5 FA/h | 1 FA/h | 2 FA/h | on_share @1 (mean, min-max) | multi-process @1 |
|---|---|---|---|---|---|---|
| Central | H-B0 | 29.0 (28-30) | 29.2 (28-30) | 29.2 (28-30) | 0.079 (0.000-0.199) | 12.4 of 13 |
| Zone-Local | H-B1 | 35.2 (35-36) | 35.8 (35-38) | 35.8 (35-38) | 0.285 (0.009-0.362) | 13.0 of 13 |
| Split-Fusion | H-M | 34.6 (30-38) | 35.4 (33-38) | 36.2 (35-38) | 0.082 (0.007-0.357) | 13.0 of 13 |
| Frozen-Fusion | H-Mfrozen | 35.6 (35-36) | 36.6 (36-38) | 36.6 (36-38) | 0.327 (0.208-0.364) | 13.0 of 13 |
| Zone-Local (tag-mean) | H-B1-mean | 32.6 (30-35) | 32.8 (30-36) | 33.8 (30-36) | 0.215 (0.001-0.364) | 12.6 of 13 |
| Split-Fusion (tag-mean) | H-M-mean | 30.0 (29-34) | 31.0 (29-34) | 31.6 (29-36) | 0.167 (0.010-0.350) | 12.6 of 13 |
| Frozen-Fusion (tag-mean) | H-Mfrozen-mean | 32.0 (29-35) | 33.0 (30-36) | 33.8 (30-36) | 0.253 (0.001-0.358) | 12.8 of 13 |

| point | comparison | diff [95 % CI] | attacks with d != 0 | perm p | majority (ref/new, p) | pooled (ref/new, p) |
|---|---|---|---|---|---|---|
| 0.5 FA/h (mono) | Split-Fusion vs Zone-Local | -0.6 [-2.0, +0.8] | 7 | 0.5938 (exact) | 0/0, 1.000 | 7/4, 0.5488 |
| 0.5 FA/h (mono) | Split-Fusion vs Central | +5.6 [+1.4, +10.4] | 14 | 0.0240 (exact) | 0/6, 0.031 | 6/34, 0.0000 |
| 0.5 FA/h (mono) | Split-Fusion vs Frozen-Fusion | -1.0 [-2.6, +0.6] | 8 | 0.3438 (exact) | 1/0, 1.000 | 8/3, 0.2266 |
| 1.0 FA/h (mono) | Split-Fusion vs Zone-Local | -0.4 [-1.2, +0.4] | 4 | 0.6250 (exact) | 0/0, 1.000 | 6/4, 0.7539 |
| 1.0 FA/h (mono) | Split-Fusion vs Central | +6.2 [+2.2, +10.8] | 11 | 0.0088 (exact) | 0/6, 0.031 | 3/34, 0.0000 |
| 1.0 FA/h (mono) | Split-Fusion vs Frozen-Fusion | -1.2 [-2.8, +0.0] | 6 | 0.1875 (exact) | 1/0, 1.000 | 8/2, 0.1094 |
| 2.0 FA/h (mono) | Split-Fusion vs Zone-Local | +0.4 [+0.0, +1.0] | 2 | 0.5000 (exact) | 0/1, 1.000 | 3/5, 0.7266 |
| 2.0 FA/h (mono) | Split-Fusion vs Central | +7.0 [+3.0, +11.4] | 10 | 0.0020 (exact) | 0/7, 0.016 | 0/35, 0.0000 |
| 2.0 FA/h (mono) | Split-Fusion vs Frozen-Fusion | -0.4 [-1.4, +0.4] | 3 | 0.7500 (exact) | 0/0, 1.000 | 4/2, 0.6875 |

## Localisation against the target processes (default threshold; per attack, mean over seeds where the attack is detected)

| variant | attacks scored | accuracy | vs Zone-Local [95 % CI] |
|---|---|---|---|
| Central | 33 | 0.89 | -0.11 [-0.22, -0.02] |
| Zone-Local | 38 | 1.00 | - |
| Split-Fusion | 38 | 0.83 | -0.17 [-0.27, -0.08] |
| Frozen-Fusion | 38 | 0.97 | -0.03 [-0.09, +0.00] |

