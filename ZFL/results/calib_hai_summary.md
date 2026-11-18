# Calibration protocols on HAI 20.07 (DESIGN 16.A, post-hoc, secondary)

Seeds [42, 43, 44, 45, 46]; 38 attacks; saved models; base thresholds and multiplier grid unchanged, only the data that pick the multiplier change. Calibration hours: test 108.9 h, val 22.9 h. Leave-one-day-out folds: 5 (attacks per fold [4, 8, 7, 11, 8], normal hours [11.5, 21.2, 21.4, 24.8, 30.0]).

## Target 0.5 FA/h

| variant | P0 detected (test FA/h, on) | P1 detected (test FA/h, on) | P2 detected (test FA/h, on) | P4 detected (test FA/h, on) |
|---|---|---|---|---|
| Central (H-B0) | 30.0 (0.36, 0.16) | 30.2 (2.79, 0.18) | 31.2 (1.63, 0.32) | 30.2 (1.04, 0.19) |
| Zone-Local (H-B1) | 35.6 (0.25, 0.34) | 35.8 (0.88, 0.29) | 35.8 (0.77, 0.41) | 35.6 (0.67, 0.38) |
| Split-Fusion (H-M) | 38.0 (0.02, 1.00) | 37.4 (3.13, 0.30) | 38.0 (0.02, 1.00) | 38.0 (0.06, 1.00) |
| Frozen-Fusion (H-Mfrozen) | 36.0 (0.27, 0.34) | 36.6 (0.89, 0.33) | 36.4 (1.42, 0.45) | 36.0 (0.79, 0.35) |

## Target 1.0 FA/h

| variant | P0 detected (test FA/h, on) | P1 detected (test FA/h, on) | P2 detected (test FA/h, on) | P4 detected (test FA/h, on) |
|---|---|---|---|---|
| Central (H-B0) | 31.8 (0.58, 0.29) | 30.2 (2.79, 0.18) | 32.0 (1.60, 0.35) | 31.8 (1.51, 0.27) |
| Zone-Local (H-B1) | 36.0 (0.63, 0.42) | 35.8 (0.88, 0.29) | 36.0 (1.73, 0.43) | 36.0 (0.97, 0.43) |
| Split-Fusion (H-M) | 38.0 (0.02, 1.00) | 37.4 (3.13, 0.30) | 38.0 (0.02, 1.00) | 38.0 (0.06, 1.00) |
| Frozen-Fusion (H-Mfrozen) | 36.6 (0.76, 0.45) | 36.6 (0.89, 0.33) | 36.6 (0.76, 0.45) | 36.4 (1.62, 0.43) |

## Target 2.0 FA/h

| variant | P0 detected (test FA/h, on) | P1 detected (test FA/h, on) | P2 detected (test FA/h, on) | P4 detected (test FA/h, on) |
|---|---|---|---|---|
| Central (H-B0) | 31.8 (0.95, 0.30) | 30.2 (2.79, 0.18) | 32.0 (1.60, 0.35) | 31.8 (1.72, 0.33) |
| Zone-Local (H-B1) | 36.0 (1.14, 0.44) | 35.8 (0.88, 0.29) | 36.6 (2.61, 0.48) | 36.0 (1.73, 0.44) |
| Split-Fusion (H-M) | 38.0 (0.02, 1.00) | 37.4 (3.13, 0.30) | 38.0 (0.02, 1.00) | 38.0 (0.06, 1.00) |
| Frozen-Fusion (H-Mfrozen) | 36.6 (1.04, 0.47) | 36.6 (0.89, 0.33) | 36.6 (2.18, 0.47) | 36.6 (2.22, 0.48) |

## Attack-level tests at 1 FA/h (DESIGN 11; secondary, uncorrected)

| protocol | comparison | diff [95 % CI] | attacks with d != 0 | perm p |
|---|---|---|---|---|
| P0 | Split-Fusion vs Zone-Local | +2.0 [+0.0, +4.8] | 3 | 0.2500 (exact) |
| P0 | Split-Fusion vs Central | +6.2 [+2.6, +10.4] | 9 | 0.0039 (exact) |
| P0 | Split-Fusion vs Frozen-Fusion | +1.4 [+0.0, +3.6] | 2 | 0.5000 (exact) |
| P1 | Split-Fusion vs Zone-Local | +1.6 [+0.0, +3.6] | 3 | 0.2500 (exact) |
| P1 | Split-Fusion vs Central | +7.2 [+3.2, +11.6] | 9 | 0.0039 (exact) |
| P1 | Split-Fusion vs Frozen-Fusion | +0.8 [+0.0, +2.0] | 2 | 0.5000 (exact) |
| P2 | Split-Fusion vs Zone-Local | +2.0 [+0.0, +4.8] | 3 | 0.2500 (exact) |
| P2 | Split-Fusion vs Central | +6.0 [+2.4, +10.2] | 8 | 0.0078 (exact) |
| P2 | Split-Fusion vs Frozen-Fusion | +1.4 [+0.0, +3.6] | 2 | 0.5000 (exact) |
| P4 | Split-Fusion vs Zone-Local | +2.0 [+0.0, +4.8] | 3 | 0.2500 (exact) |
| P4 | Split-Fusion vs Central | +6.2 [+2.6, +10.4] | 9 | 0.0039 (exact) |
| P4 | Split-Fusion vs Frozen-Fusion | +1.6 [+0.0, +4.0] | 2 | 0.5000 (exact) |

Protocols: P0 = test-period normal (D5, primary); P1 = default m = 1 (validation rule); P2 = validation normal; P4 = leave-one-day-out.
