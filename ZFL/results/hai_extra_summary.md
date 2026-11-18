# HAI 20.07: zone outage, inversion and eTaPR (DESIGN 15.A5-A6 and 15.D, post-hoc, descriptive)

Seeds [42, 43, 44, 45, 46]; saved models; 38 attacks; no H3/H4/H5 criterion on HAI. Rules: at = primary (most sensitive multiplier with <= x FA/h), mono = monotone branch (DESIGN 8.2, 15.D).

## Zone outage, at rule (Split-Fusion, thresholds recalibrated on validation normal; full model 38.0 at 1 FA/h, on_share 1.000)

| zone offline | detected @0.5 / 1 / 2 FA/h | on_share @1 | lost @1 (mean) | lost attacks (union) | lost that target the zone | evidence only in zone (mean) | gained @1 (mean) |
|---|---|---|---|---|---|---|---|
| ZB boiler (P1) | 38.0 / 38.0 / 38.0 | 1.000 | 0.0 (max 0) | - | - | 0.0 | 0.0 |
| ZT turbine (P2) | 29.0 / 29.2 / 31.4 | 0.081 | 8.8 (max 12) | 2, 6, 8, 9, 10, 13, 15, 16, 18, 25, 33, 34, 37 | 10, 13, 15, 16, 18, 33, 34 | 3.0 | 0.0 |
| ZW water treatment (P3) | 38.0 / 38.0 / 38.0 | 1.000 | 0.0 (max 0) | - | - | 0.0 | 0.0 |
| ZH HIL simulator (P4) | 38.0 / 38.0 / 38.0 | 1.000 | 0.0 (max 0) | - | - | 0.0 | 0.0 |

## Zone outage, mono rule (Split-Fusion, thresholds recalibrated on validation normal; full model 35.4 at 1 FA/h, on_share 0.082)

| zone offline | detected @0.5 / 1 / 2 FA/h | on_share @1 | lost @1 (mean) | lost attacks (union) | lost that target the zone | evidence only in zone (mean) | gained @1 (mean) |
|---|---|---|---|---|---|---|---|
| ZB boiler (P1) | 33.2 / 33.2 / 33.2 | 0.011 | 3.0 (max 5) | 7, 8, 9, 25, 26 | 7, 8, 9, 25, 26 | 0.8 | 0.8 |
| ZT turbine (P2) | 29.0 / 29.2 / 31.2 | 0.081 | 6.2 (max 7) | 8, 9, 10, 13, 15, 16, 18, 25, 33, 34 | 10, 13, 15, 16, 18, 33, 34 | 6.2 | 0.0 |
| ZW water treatment (P3) | 31.8 / 31.8 / 33.2 | 0.083 | 3.8 (max 5) | 8, 11, 12, 22, 25, 28 | 11, 12, 22, 28 | 2.2 | 0.2 |
| ZH HIL simulator (P4) | 35.2 / 36.6 / 37.0 | 0.125 | 0.0 (max 0) | - | - | 0.6 | 1.2 |

## Embedding inversion (Split-Fusion, MLP attacker on h_z, R^2 on test-period windows, k = 0)

Zone mean of per-tag R^2 clipped at 0 (15.D); unclipped mean in brackets.

| zone | tags | R^2 100 % train (mean, min-max) | R^2 10 % train (mean) |
|---|---|---|---|
| ZB boiler (P1) | 30 | 0.511 (0.477-0.564) [0.468] | 0.533 |
| ZT turbine (P2) | 8 | 0.240 (0.000-0.445) [-7.18e+09] | 0.231 |
| ZW water treatment (P3) | 3 | 0.998 (0.998-0.999) [0.998] | 0.997 |
| ZH HIL simulator (P4) | 10 | 0.793 (0.781-0.805) [0.793] | 0.765 |

## eTaPR (theta_p 0.5, theta_r 0.1, delta 0; stored operating points)

### 0.5 FA/h, at rule

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | predictions |
|---|---|---|---|---|---|---|
| Central | H-B0 | 0.586 | 0.559 | 0.551 | 0.300-0.747 | 77 |
| Zone-Local | H-B1 | 0.575 | 0.450 | 0.493 | 0.000-0.830 | 69 |
| Split-Fusion | H-M | 0.000 | 0.000 | 0.000 | 0.000-0.000 | 40 |
| Frozen-Fusion | H-Mfrozen | 0.584 | 0.452 | 0.497 | 0.000-0.816 | 73 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | -0.422, -0.830, -0.780, -0.435, +0.000 | -0.493 | 0/5 |
| Split-Fusion vs Central | -0.707, -0.747, -0.300, -0.683, -0.319 | -0.551 | 0/5 |
| Split-Fusion vs Frozen-Fusion | -0.427, -0.816, -0.801, -0.438, +0.000 | -0.497 | 0/5 |

### 1.0 FA/h, at rule

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | predictions |
|---|---|---|---|---|---|---|
| Central | H-B0 | 0.537 | 0.324 | 0.383 | 0.270-0.707 | 100 |
| Zone-Local | H-B1 | 0.558 | 0.294 | 0.377 | 0.000-0.717 | 109 |
| Split-Fusion | H-M | 0.000 | 0.000 | 0.000 | 0.000-0.000 | 40 |
| Frozen-Fusion | H-Mfrozen | 0.529 | 0.234 | 0.324 | 0.000-0.444 | 125 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | -0.347, -0.400, -0.717, -0.422, +0.000 | -0.377 | 0/5 |
| Split-Fusion vs Central | -0.707, -0.270, -0.300, -0.333, -0.305 | -0.383 | 0/5 |
| Split-Fusion vs Frozen-Fusion | -0.397, -0.369, -0.444, -0.411, +0.000 | -0.324 | 0/5 |

### 2.0 FA/h, at rule

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | predictions |
|---|---|---|---|---|---|---|
| Central | H-B0 | 0.540 | 0.268 | 0.352 | 0.270-0.570 | 140 |
| Zone-Local | H-B1 | 0.554 | 0.242 | 0.335 | 0.000-0.569 | 165 |
| Split-Fusion | H-M | 0.000 | 0.000 | 0.000 | 0.000-0.000 | 40 |
| Frozen-Fusion | H-Mfrozen | 0.531 | 0.213 | 0.303 | 0.000-0.444 | 154 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | -0.357, -0.346, -0.569, -0.403, +0.000 | -0.335 | 0/5 |
| Split-Fusion vs Central | -0.570, -0.270, -0.300, -0.315, -0.305 | -0.352 | 0/5 |
| Split-Fusion vs Frozen-Fusion | -0.309, -0.369, -0.444, -0.392, +0.000 | -0.303 | 0/5 |

### 0.5 FA/h, mono rule

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | predictions |
|---|---|---|---|---|---|---|
| Central | H-B0 | 0.607 | 0.728 | 0.647 | 0.402-0.747 | 65 |
| Zone-Local | H-B1 | 0.705 | 0.516 | 0.581 | 0.422-0.830 | 75 |
| Split-Fusion | H-M | 0.721 | 0.717 | 0.699 | 0.428-0.816 | 77 |
| Frozen-Fusion | H-Mfrozen | 0.714 | 0.518 | 0.584 | 0.427-0.816 | 79 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | +0.339, -0.126, +0.036, -0.007, +0.348 | +0.118 | 3/5 |
| Split-Fusion vs Central | +0.053, -0.044, +0.414, -0.255, +0.092 | +0.052 | 3/5 |
| Split-Fusion vs Frozen-Fusion | +0.333, -0.113, +0.015, -0.011, +0.348 | +0.115 | 3/5 |

### 1.0 FA/h, mono rule

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | predictions |
|---|---|---|---|---|---|---|
| Central | H-B0 | 0.582 | 0.636 | 0.577 | 0.333-0.747 | 68 |
| Zone-Local | H-B1 | 0.686 | 0.365 | 0.470 | 0.400-0.717 | 114 |
| Split-Fusion | H-M | 0.743 | 0.556 | 0.628 | 0.413-0.760 | 132 |
| Frozen-Fusion | H-Mfrozen | 0.664 | 0.289 | 0.403 | 0.369-0.444 | 140 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | +0.239, +0.203, +0.043, -0.009, +0.311 | +0.158 | 4/5 |
| Split-Fusion vs Central | -0.057, -0.144, +0.359, +0.081, +0.017 | +0.051 | 3/5 |
| Split-Fusion vs Frozen-Fusion | +0.253, +0.234, +0.316, +0.002, +0.319 | +0.225 | 5/5 |

### 2.0 FA/h, mono rule

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | predictions |
|---|---|---|---|---|---|---|
| Central | H-B0 | 0.587 | 0.501 | 0.507 | 0.315-0.695 | 133 |
| Zone-Local | H-B1 | 0.679 | 0.298 | 0.413 | 0.340-0.569 | 184 |
| Split-Fusion | H-M | 0.751 | 0.335 | 0.459 | 0.251-0.537 | 236 |
| Frozen-Fusion | H-Mfrozen | 0.658 | 0.270 | 0.382 | 0.308-0.444 | 174 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | +0.092, +0.147, -0.049, -0.152, +0.196 | +0.047 | 3/5 |
| Split-Fusion vs Central | -0.067, -0.068, +0.118, -0.065, -0.158 | -0.048 | 1/5 |
| Split-Fusion vs Frozen-Fusion | +0.106, +0.118, +0.075, -0.141, +0.229 | +0.078 | 4/5 |

