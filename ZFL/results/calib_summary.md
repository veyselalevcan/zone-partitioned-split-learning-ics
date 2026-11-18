# Calibration protocols, SWaT 2015 (DESIGN 16.A, post-hoc, secondary)

Seeds [42, 43, 44, 45, 46]; 36 attacks; saved models; base thresholds and multiplier grid unchanged, only the data that pick the multiplier change. Calibration hours: test 96.9 h, val 19.7 h, recal 6.0 h. Leave-one-day-out folds: 6 (attacks per fold [9, 8, 4, 5, 5, 5], normal hours [11.2, 21.2, 16.3, 12.5, 22.3, 13.4]).

P3 and the base thresholds use the 6 h D6 window of the attack week (X2); P0 uses all test-period normal (the primary rule).

## Target 0.5 FA/h

| variant | P0 detected (test FA/h, on) | P1 detected (test FA/h, on) | P2 detected (test FA/h, on) | P3 detected (test FA/h, on) | P4 detected (test FA/h, on) |
|---|---|---|---|---|---|
| Central (B0) | 28.8 (0.40, 0.00) | 30.6 (2.14, 0.03) | 32.2 (3.82, 0.06) | 32.2 (3.94, 0.07) | 28.8 (0.45, 0.00) |
| Zone-Local (B1) | 18.6 (0.33, 0.03) | 31.8 (3.80, 0.47) | 31.6 (3.49, 0.46) | 31.6 (3.39, 0.46) | 18.8 (0.70, 0.05) |
| Zone-Local+Inv (B2) | 25.8 (0.35, 0.03) | 32.8 (3.82, 0.47) | 32.6 (3.51, 0.46) | 32.6 (3.41, 0.46) | 25.8 (0.68, 0.05) |
| Zone-Local (tag-mean) (B1-mean) | 19.8 (0.33, 0.02) | 29.4 (2.59, 0.14) | 31.6 (3.06, 0.26) | 30.6 (2.87, 0.22) | 20.4 (0.60, 0.02) |
| Zone-Local+Inv (tag-mean) (B2-mean) | 27.2 (0.35, 0.02) | 30.4 (2.61, 0.14) | 32.6 (3.08, 0.26) | 31.6 (2.90, 0.22) | 27.2 (0.55, 0.02) |
| Split-Fusion (M) | 22.6 (0.36, 0.03) | 32.2 (4.86, 0.25) | 31.2 (3.67, 0.14) | 30.2 (2.91, 0.11) | 22.2 (0.46, 0.03) |
| Split-Fusion (tag-mean) (M-mean) | 19.6 (0.32, 0.02) | 28.2 (2.78, 0.09) | 30.2 (3.51, 0.18) | 28.4 (2.67, 0.09) | 19.6 (0.43, 0.02) |
| Split-Fusion+Inv (M+inv) | 27.8 (0.34, 0.03) | 32.8 (4.88, 0.25) | 32.0 (3.69, 0.14) | 31.6 (2.93, 0.11) | 27.8 (0.42, 0.03) |
| Split-Fusion+Inv (tag-mean) (M+inv-mean) | 27.8 (0.32, 0.02) | 31.0 (2.80, 0.09) | 32.4 (3.53, 0.18) | 31.2 (2.69, 0.09) | 27.8 (0.42, 0.02) |
| Frozen-Fusion (M-frozen) | 18.6 (0.33, 0.03) | 32.4 (4.40, 0.48) | 32.2 (3.36, 0.45) | 32.2 (3.19, 0.44) | 18.8 (0.70, 0.05) |
| Frozen-Fusion (tag-mean) (M-frozen-mean) | 19.8 (0.33, 0.02) | 30.8 (2.72, 0.14) | 31.2 (3.08, 0.22) | 31.0 (2.86, 0.18) | 20.4 (0.60, 0.02) |

## Target 1.0 FA/h

| variant | P0 detected (test FA/h, on) | P1 detected (test FA/h, on) | P2 detected (test FA/h, on) | P3 detected (test FA/h, on) | P4 detected (test FA/h, on) |
|---|---|---|---|---|---|
| Central (B0) | 29.2 (0.83, 0.01) | 30.6 (2.14, 0.03) | 32.4 (4.62, 0.09) | 32.4 (4.53, 0.09) | 29.2 (0.95, 0.01) |
| Zone-Local (B1) | 20.8 (0.88, 0.11) | 31.8 (3.80, 0.47) | 32.0 (4.17, 0.49) | 31.8 (3.80, 0.47) | 21.6 (1.27, 0.17) |
| Zone-Local+Inv (B2) | 27.0 (0.90, 0.11) | 32.8 (3.82, 0.47) | 33.0 (4.19, 0.49) | 32.8 (3.82, 0.47) | 27.0 (1.28, 0.16) |
| Zone-Local (tag-mean) (B1-mean) | 22.0 (0.82, 0.03) | 29.4 (2.59, 0.14) | 33.0 (3.23, 0.32) | 31.0 (2.97, 0.25) | 22.0 (1.16, 0.03) |
| Zone-Local+Inv (tag-mean) (B2-mean) | 27.8 (0.84, 0.03) | 30.4 (2.61, 0.14) | 33.8 (3.25, 0.32) | 32.0 (2.99, 0.25) | 27.8 (1.19, 0.03) |
| Split-Fusion (M) | 24.8 (0.91, 0.03) | 32.2 (4.86, 0.25) | 32.2 (4.86, 0.25) | 30.4 (3.33, 0.15) | 25.2 (1.01, 0.04) |
| Split-Fusion (tag-mean) (M-mean) | 23.0 (0.78, 0.02) | 28.2 (2.78, 0.09) | 30.6 (3.64, 0.19) | 30.0 (3.41, 0.14) | 23.2 (1.07, 0.03) |
| Split-Fusion+Inv (M+inv) | 29.2 (0.94, 0.03) | 32.8 (4.88, 0.25) | 32.8 (4.88, 0.25) | 31.8 (3.35, 0.15) | 29.2 (1.03, 0.04) |
| Split-Fusion+Inv (tag-mean) (M+inv-mean) | 29.4 (0.80, 0.02) | 31.0 (2.80, 0.09) | 32.6 (3.66, 0.19) | 32.0 (3.43, 0.14) | 29.4 (1.08, 0.03) |
| Frozen-Fusion (M-frozen) | 20.8 (0.88, 0.11) | 32.4 (4.40, 0.48) | 32.4 (4.40, 0.48) | 32.4 (4.03, 0.47) | 21.6 (1.27, 0.17) |
| Frozen-Fusion (tag-mean) (M-frozen-mean) | 22.6 (0.82, 0.03) | 30.8 (2.72, 0.14) | 31.8 (3.27, 0.26) | 31.4 (3.17, 0.22) | 22.8 (1.17, 0.03) |

## Target 2.0 FA/h

| variant | P0 detected (test FA/h, on) | P1 detected (test FA/h, on) | P2 detected (test FA/h, on) | P3 detected (test FA/h, on) | P4 detected (test FA/h, on) |
|---|---|---|---|---|---|
| Central (B0) | 30.4 (1.52, 0.02) | 30.6 (2.14, 0.03) | 32.4 (4.76, 0.10) | 32.4 (4.76, 0.10) | 30.6 (1.89, 0.03) |
| Zone-Local (B1) | 29.2 (1.77, 0.33) | 31.8 (3.80, 0.47) | 32.6 (4.86, 0.51) | 32.0 (4.20, 0.49) | 29.0 (2.39, 0.37) |
| Zone-Local+Inv (B2) | 31.2 (1.79, 0.33) | 32.8 (3.82, 0.47) | 33.4 (4.88, 0.51) | 32.8 (4.22, 0.49) | 30.8 (2.34, 0.37) |
| Zone-Local (tag-mean) (B1-mean) | 24.6 (1.71, 0.05) | 29.4 (2.59, 0.14) | 33.0 (3.23, 0.32) | 33.0 (3.23, 0.32) | 24.4 (2.14, 0.10) |
| Zone-Local+Inv (tag-mean) (B2-mean) | 28.6 (1.73, 0.05) | 30.4 (2.61, 0.14) | 33.8 (3.25, 0.32) | 33.8 (3.25, 0.32) | 28.4 (2.16, 0.09) |
| Split-Fusion (M) | 28.6 (1.73, 0.05) | 32.2 (4.86, 0.25) | 32.2 (4.86, 0.25) | 32.0 (4.74, 0.23) | 28.6 (1.85, 0.05) |
| Split-Fusion (tag-mean) (M-mean) | 26.6 (1.74, 0.04) | 28.2 (2.78, 0.09) | 32.2 (4.16, 0.27) | 31.0 (3.80, 0.21) | 26.4 (2.03, 0.06) |
| Split-Fusion+Inv (M+inv) | 30.6 (1.75, 0.05) | 32.8 (4.88, 0.25) | 32.8 (4.88, 0.25) | 32.6 (4.75, 0.23) | 30.6 (1.86, 0.05) |
| Split-Fusion+Inv (tag-mean) (M+inv-mean) | 30.2 (1.77, 0.04) | 31.0 (2.80, 0.09) | 33.2 (4.18, 0.27) | 32.6 (3.82, 0.21) | 30.2 (2.01, 0.06) |
| Frozen-Fusion (M-frozen) | 29.2 (1.81, 0.33) | 32.4 (4.40, 0.48) | 32.4 (4.55, 0.49) | 32.4 (4.40, 0.48) | 28.6 (2.26, 0.37) |
| Frozen-Fusion (tag-mean) (M-frozen-mean) | 26.2 (1.74, 0.05) | 30.8 (2.72, 0.14) | 33.0 (3.57, 0.32) | 31.8 (3.24, 0.27) | 26.4 (2.06, 0.08) |

## Attack-level tests at 1 FA/h (DESIGN 11; secondary, uncorrected)

| protocol | comparison | diff [95 % CI] | attacks with d != 0 | perm p |
|---|---|---|---|---|
| P0 | Split-Fusion vs Zone-Local | +4.0 [+1.6, +6.8] | 10 | 0.0020 (exact) |
| P0 | Split-Fusion vs Frozen-Fusion | +4.0 [+1.6, +6.8] | 10 | 0.0020 (exact) |
| P0 | Split-Fusion+Inv vs Zone-Local+Inv | +2.2 [+0.2, +4.8] | 4 | 0.1250 (exact) |
| P0 | Split-Fusion+Inv vs Central | +0.0 [-0.8, +1.0] | 3 | 1.0000 (exact) |
| P0 | Split-Fusion (tag-mean) vs Zone-Local (tag-mean) | +1.0 [-3.0, +5.0] | 11 | 0.7080 (exact) |
| P0 | Split-Fusion+Inv (tag-mean) vs Central | +0.2 [-0.6, +1.2] | 2 | 1.0000 (exact) |
| P1 | Split-Fusion vs Zone-Local | +0.4 [-1.8, +2.2] | 5 | 0.8750 (exact) |
| P1 | Split-Fusion vs Frozen-Fusion | -0.2 [-2.2, +1.2] | 4 | 1.0000 (exact) |
| P1 | Split-Fusion+Inv vs Zone-Local+Inv | +0.0 [-2.0, +1.6] | 4 | 1.0000 (exact) |
| P1 | Split-Fusion+Inv vs Central | +2.2 [+0.4, +4.8] | 5 | 0.0625 (exact) |
| P1 | Split-Fusion (tag-mean) vs Zone-Local (tag-mean) | -1.2 [-4.4, +1.8] | 5 | 0.5625 (exact) |
| P1 | Split-Fusion+Inv (tag-mean) vs Central | +0.4 [-1.4, +3.0] | 3 | 1.0000 (exact) |
| P2 | Split-Fusion vs Zone-Local | +0.2 [-1.8, +2.0] | 4 | 1.0000 (exact) |
| P2 | Split-Fusion vs Frozen-Fusion | -0.2 [-2.2, +1.2] | 4 | 1.0000 (exact) |
| P2 | Split-Fusion+Inv vs Zone-Local+Inv | -0.2 [-2.2, +1.4] | 3 | 1.0000 (exact) |
| P2 | Split-Fusion+Inv vs Central | +0.4 [+0.0, +1.0] | 2 | 0.5000 (exact) |
| P2 | Split-Fusion (tag-mean) vs Zone-Local (tag-mean) | -2.4 [-5.0, -0.4] | 4 | 0.1250 (exact) |
| P2 | Split-Fusion+Inv (tag-mean) vs Central | +0.2 [+0.0, +0.6] | 1 | 1.0000 (exact) |
| P3 | Split-Fusion vs Zone-Local | -1.4 [-3.6, +0.0] | 3 | 0.2500 (exact) |
| P3 | Split-Fusion vs Frozen-Fusion | -2.0 [-4.4, -0.4] | 6 | 0.0312 (exact) |
| P3 | Split-Fusion+Inv vs Zone-Local+Inv | -1.0 [-3.0, +0.0] | 1 | 1.0000 (exact) |
| P3 | Split-Fusion+Inv vs Central | -0.6 [-1.6, +0.0] | 2 | 0.5000 (exact) |
| P3 | Split-Fusion (tag-mean) vs Zone-Local (tag-mean) | -1.0 [-3.2, +1.0] | 7 | 0.4844 (exact) |
| P3 | Split-Fusion+Inv (tag-mean) vs Central | -0.4 [-1.0, +0.0] | 2 | 0.5000 (exact) |
| P4 | Split-Fusion vs Zone-Local | +3.6 [+1.2, +6.4] | 10 | 0.0117 (exact) |
| P4 | Split-Fusion vs Frozen-Fusion | +3.6 [+1.2, +6.4] | 10 | 0.0117 (exact) |
| P4 | Split-Fusion+Inv vs Zone-Local+Inv | +2.2 [+0.2, +4.6] | 4 | 0.1250 (exact) |
| P4 | Split-Fusion+Inv vs Central | -0.0 [-1.4, +1.6] | 3 | 1.0000 (exact) |
| P4 | Split-Fusion (tag-mean) vs Zone-Local (tag-mean) | +1.2 [-2.8, +5.4] | 11 | 0.6475 (exact) |
| P4 | Split-Fusion+Inv (tag-mean) vs Central | +0.2 [-1.2, +2.2] | 4 | 1.0000 (exact) |

## Reading rule (DESIGN 16.A, fixed before the runs)

- H1 under P4 at 1 FA/h: Split-Fusion − Zone-Local +3.6, p = 0.0117 -> **robust to calibration**.
- Non-inferiority under P4 at 1 FA/h: Split-Fusion+Inv − Central -0.0 [-1.4, +1.6] -> **not robust to calibration** (margin −1).

Protocols: P0 = test-period normal (D5, primary); P1 = default m = 1 (validation rule); P2 = validation normal; P3 = 6 h D6 recalibration window; P4 = leave-one-day-out.
