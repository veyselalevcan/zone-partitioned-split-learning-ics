# eTaPR (DESIGN 14.3, Transformer variants, post-hoc, secondary), SWaT 2015, d = 8, seeds 42-46

theta_p = 0.5, theta_r = 0.1, delta = 0.0; operating points as stored (at_x.m).

## 0.5 FA/h

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | eTaR_d | eTaP_d | predictions |
|---|---|---|---|---|---|---|---|---|
| Central-T | B0-T | 0.639 | 0.747 | 0.688 | 0.670-0.701 | 0.667 | 0.747 | 75 |
| Zone-Local-T | B1-T | 0.448 | 0.555 | 0.495 | 0.476-0.511 | 0.483 | 0.555 | 62 |
| Zone-Local+Inv-T | B2-T | 0.646 | 0.618 | 0.631 | 0.606-0.652 | 0.678 | 0.618 | 73 |
| Split-Fusion-T | M-T | 0.531 | 0.585 | 0.556 | 0.513-0.599 | 0.572 | 0.585 | 69 |
| Split-Fusion+Inv-T | M+inv-T | 0.700 | 0.634 | 0.665 | 0.625-0.708 | 0.739 | 0.634 | 78 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion-T vs Zone-Local-T | +0.051, +0.057, +0.124, +0.045, +0.029 | +0.061 | 5/5 |
| Split-Fusion+Inv-T vs Central-T | -0.004, -0.028, +0.008, -0.029, -0.064 | -0.023 | 1/5 |
| Split-Fusion+Inv-T vs Zone-Local+Inv-T | +0.019, +0.029, +0.102, +0.014, +0.007 | +0.034 | 5/5 |

## 1.0 FA/h

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | eTaR_d | eTaP_d | predictions |
|---|---|---|---|---|---|---|---|---|
| Central-T | B0-T | 0.651 | 0.604 | 0.625 | 0.585-0.639 | 0.672 | 0.604 | 116 |
| Zone-Local-T | B1-T | 0.482 | 0.361 | 0.411 | 0.371-0.449 | 0.528 | 0.361 | 104 |
| Zone-Local+Inv-T | B2-T | 0.665 | 0.444 | 0.531 | 0.498-0.563 | 0.700 | 0.444 | 108 |
| Split-Fusion-T | M-T | 0.553 | 0.507 | 0.526 | 0.484-0.553 | 0.600 | 0.507 | 105 |
| Split-Fusion+Inv-T | M+inv-T | 0.709 | 0.608 | 0.653 | 0.609-0.708 | 0.750 | 0.608 | 90 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion-T vs Zone-Local-T | +0.128, +0.169, +0.115, +0.113, +0.050 | +0.115 | 5/5 |
| Split-Fusion+Inv-T vs Central-T | +0.013, +0.028, +0.123, +0.000, -0.026 | +0.028 | 4/5 |
| Split-Fusion+Inv-T vs Zone-Local+Inv-T | +0.111, +0.161, +0.203, +0.092, +0.046 | +0.123 | 5/5 |

## 2.0 FA/h

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | eTaR_d | eTaP_d | predictions |
|---|---|---|---|---|---|---|---|---|
| Central-T | B0-T | 0.665 | 0.500 | 0.569 | 0.532-0.589 | 0.694 | 0.500 | 184 |
| Zone-Local-T | B1-T | 0.613 | 0.251 | 0.354 | 0.305-0.406 | 0.661 | 0.251 | 208 |
| Zone-Local+Inv-T | B2-T | 0.734 | 0.284 | 0.408 | 0.379-0.469 | 0.767 | 0.284 | 206 |
| Split-Fusion-T | M-T | 0.593 | 0.420 | 0.489 | 0.440-0.543 | 0.656 | 0.420 | 163 |
| Split-Fusion+Inv-T | M+inv-T | 0.744 | 0.467 | 0.570 | 0.500-0.637 | 0.794 | 0.467 | 168 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion-T vs Zone-Local-T | +0.165, +0.140, +0.137, +0.077, +0.152 | +0.134 | 5/5 |
| Split-Fusion+Inv-T vs Central-T | -0.029, +0.003, +0.105, -0.071, -0.003 | +0.001 | 2/5 |
| Split-Fusion+Inv-T vs Zone-Local+Inv-T | +0.168, +0.192, +0.169, +0.121, +0.163 | +0.163 | 5/5 |

