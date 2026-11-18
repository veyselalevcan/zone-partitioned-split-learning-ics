# Robustness of the attack-level statistics (DESIGN 16.B; qualifies DESIGN 11, no reading rule)

## P0 (test-period normal, primary rule), 1 FA/h, 36 attacks

### Split-Fusion − Zone-Local

- Sum of seed-mean differences +4.0, sign-flip p = 0.0020 (10 attacks with d != 0); attack bootstrap CI [+1.6, +6.8].
- Per seed: 42: +4, 43: +5, 44: +5, 45: +6, 46: +0 (4 of 5 positive).
- Cluster bootstrap by attack day: CI [+1.2, +7.2] (per day 2015-12-28: +0.8 of 9, 2015-12-29: +1.0 of 8, 2015-12-30: +1.8 of 4, 2015-12-31: +0.0 of 5, 2016-01-01: +0.4 of 5, 2016-01-02: +0.0 of 5).
- Cluster bootstrap by target stage: CI [+0.8, +7.2] (per stage P1: +1.4 of 10, P2: +0.8 of 3, P3: +1.8 of 11, P4: +0.0 of 8, P5: +0.0 of 4).
- Two-level bootstrap (attacks, then seeds): CI [+1.0, +7.6].
- Attack day removed: without 2015-12-28: +3.2, p = 0.016 (n = 27); without 2015-12-29: +3.0, p = 0.008 (n = 28); without 2015-12-30: +2.2, p = 0.016 (n = 32); without 2015-12-31: +4.0, p = 0.002 (n = 31); without 2016-01-01: +3.6, p = 0.008 (n = 31); without 2016-01-02: +4.0, p = 0.002 (n = 31).
- Minimum detectable effect (80 % power, alpha 0.05, observed magnitudes): expected sum +3.6 (share positive 0.950).
- By attack type: multi-stage: +1.0 of 7 (p = 0.500); single-stage multi-point: +1.0 of 6 (p = 0.500); single-stage single-point: +2.0 of 23 (p = 0.031).

### Split-Fusion+Inv − Central

- Sum of seed-mean differences +0.0, sign-flip p = 1.0000 (3 attacks with d != 0); attack bootstrap CI [-0.8, +1.0].
- Per seed: 42: +0, 43: -1, 44: +0, 45: +2, 46: -1 (1 of 5 positive).
- Cluster bootstrap by attack day: CI [-0.8, +1.0] (per day 2015-12-28: -0.2 of 9, 2015-12-29: -0.2 of 8, 2015-12-30: +0.0 of 4, 2015-12-31: +0.0 of 5, 2016-01-01: +0.4 of 5, 2016-01-02: +0.0 of 5).
- Cluster bootstrap by target stage: CI [-0.6, +0.6] (per stage P1: +0.2 of 10, P2: +0.0 of 3, P3: -0.2 of 11, P4: +0.0 of 8, P5: +0.0 of 4).
- Two-level bootstrap (attacks, then seeds): CI [-1.6, +1.8].
- Attack day removed: without 2015-12-28: +0.2, p = 1.000 (n = 27); without 2015-12-29: +0.2, p = 1.000 (n = 28); without 2015-12-30: +0.0, p = 1.000 (n = 32); without 2015-12-31: +0.0, p = 1.000 (n = 31); without 2016-01-01: -0.4, p = 0.500 (n = 31); without 2016-01-02: +0.0, p = 1.000 (n = 31).
- Minimum detectable effect (80 % power, alpha 0.05, observed magnitudes): none within the grid.
- By attack type: multi-stage: +0.0 of 7 (p = 1.000); single-stage multi-point: +0.0 of 6 (p = 1.000); single-stage single-point: +0.0 of 23 (p = 1.000).

## P4 (leave-one-day-out calibration), 1 FA/h, 36 attacks

### Split-Fusion − Zone-Local

- Sum of seed-mean differences +3.6, sign-flip p = 0.0117 (10 attacks with d != 0); attack bootstrap CI [+1.2, +6.4].
- Per seed: 42: +4, 43: +3, 44: +4, 45: +5, 46: +2 (5 of 5 positive).
- Cluster bootstrap by attack day: CI [+0.4, +7.4] (per day 2015-12-28: +0.8 of 9, 2015-12-29: +0.8 of 8, 2015-12-30: +2.0 of 4, 2015-12-31: +0.0 of 5, 2016-01-01: -0.2 of 5, 2016-01-02: +0.2 of 5).
- Cluster bootstrap by target stage: CI [+0.8, +6.4] (per stage P1: +1.2 of 10, P2: +0.8 of 3, P3: +1.6 of 11, P4: +0.0 of 8, P5: +0.0 of 4).
- Two-level bootstrap (attacks, then seeds): CI [+0.8, +6.8].
- Attack day removed: without 2015-12-28: +2.8, p = 0.062 (n = 27); without 2015-12-29: +2.8, p = 0.039 (n = 28); without 2015-12-30: +1.6, p = 0.094 (n = 32); without 2015-12-31: +3.6, p = 0.012 (n = 31); without 2016-01-01: +3.8, p = 0.004 (n = 31); without 2016-01-02: +3.4, p = 0.020 (n = 31).
- Minimum detectable effect (80 % power, alpha 0.05, observed magnitudes): expected sum +3.6 (share positive 0.950).
- By attack type: multi-stage: +1.2 of 7 (p = 0.500); single-stage multi-point: +1.0 of 6 (p = 0.500); single-stage single-point: +1.4 of 23 (p = 0.156).

### Split-Fusion+Inv − Central

- Sum of seed-mean differences -0.0, sign-flip p = 1.0000 (3 attacks with d != 0); attack bootstrap CI [-1.4, +1.6].
- Per seed: 42: +0, 43: -1, 44: +0, 45: +2, 46: -1 (1 of 5 positive).
- Cluster bootstrap by attack day: CI [-1.4, +1.6] (per day 2015-12-28: -0.2 of 9, 2015-12-29: -0.4 of 8, 2015-12-30: +0.0 of 4, 2015-12-31: +0.0 of 5, 2016-01-01: +0.6 of 5, 2016-01-02: +0.0 of 5).
- Cluster bootstrap by target stage: CI [-1.2, +1.2] (per stage P1: +0.4 of 10, P2: +0.0 of 3, P3: -0.4 of 11, P4: +0.0 of 8, P5: +0.0 of 4).
- Two-level bootstrap (attacks, then seeds): CI [-1.8, +2.2].
- Attack day removed: without 2015-12-28: +0.2, p = 1.000 (n = 27); without 2015-12-29: +0.4, p = 1.000 (n = 28); without 2015-12-30: -0.0, p = 1.000 (n = 32); without 2015-12-31: -0.0, p = 1.000 (n = 31); without 2016-01-01: -0.6, p = 0.500 (n = 31); without 2016-01-02: -0.0, p = 1.000 (n = 31).
- Minimum detectable effect (80 % power, alpha 0.05, observed magnitudes): none within the grid.
- By attack type: multi-stage: +0.0 of 7 (p = 1.000); single-stage multi-point: +0.0 of 6 (p = 1.000); single-stage single-point: -0.0 of 23 (p = 1.000).

