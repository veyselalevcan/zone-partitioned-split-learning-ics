# eTaPR (DESIGN 13.1, post-hoc, secondary), SWaT 2015, d = 8, seeds 42-46

theta_p = 0.5, theta_r = 0.1, delta = 0.0; operating points as stored (at_x.m).

## 0.5 FA/h

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | eTaR_d | eTaP_d | predictions |
|---|---|---|---|---|---|---|---|---|
| Central | B0 | 0.612 | 0.750 | 0.673 | 0.651-0.697 | 0.633 | 0.750 | 74 |
| Zone-Local | B1 | 0.408 | 0.600 | 0.484 | 0.463-0.511 | 0.439 | 0.600 | 54 |
| Zone-Local+Inv | B2 | 0.598 | 0.657 | 0.625 | 0.594-0.651 | 0.633 | 0.657 | 67 |
| Split-Fusion | M | 0.493 | 0.618 | 0.548 | 0.516-0.604 | 0.528 | 0.618 | 60 |
| Split-Fusion+Inv | M+inv | 0.654 | 0.671 | 0.662 | 0.649-0.682 | 0.683 | 0.671 | 67 |
| Frozen-Fusion | M-frozen | 0.408 | 0.600 | 0.484 | 0.463-0.511 | 0.439 | 0.600 | 54 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | +0.111, +0.081, +0.047, +0.035, +0.044 | +0.064 | 5/5 |
| Split-Fusion+Inv vs Central | +0.013, -0.025, -0.019, +0.009, -0.035 | -0.011 | 2/5 |
| Split-Fusion+Inv vs Zone-Local+Inv | +0.039, +0.063, +0.034, +0.009, +0.041 | +0.037 | 5/5 |
| Split-Fusion vs Frozen-Fusion | +0.111, +0.081, +0.047, +0.035, +0.044 | +0.064 | 5/5 |

## 1.0 FA/h

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | eTaR_d | eTaP_d | predictions |
|---|---|---|---|---|---|---|---|---|
| Central | B0 | 0.615 | 0.601 | 0.607 | 0.583-0.635 | 0.633 | 0.601 | 115 |
| Zone-Local | B1 | 0.463 | 0.337 | 0.383 | 0.345-0.423 | 0.494 | 0.337 | 111 |
| Zone-Local+Inv | B2 | 0.633 | 0.392 | 0.479 | 0.425-0.543 | 0.661 | 0.392 | 123 |
| Split-Fusion | M | 0.525 | 0.524 | 0.524 | 0.471-0.563 | 0.561 | 0.524 | 116 |
| Split-Fusion+Inv | M+inv | 0.682 | 0.573 | 0.622 | 0.595-0.644 | 0.717 | 0.573 | 126 |
| Frozen-Fusion | M-frozen | 0.463 | 0.337 | 0.383 | 0.345-0.423 | 0.494 | 0.337 | 111 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | +0.187, +0.094, +0.086, +0.151, +0.183 | +0.140 | 5/5 |
| Split-Fusion+Inv vs Central | +0.049, -0.010, -0.016, +0.043, +0.011 | +0.015 | 3/5 |
| Split-Fusion+Inv vs Zone-Local+Inv | +0.207, +0.081, +0.085, +0.180, +0.164 | +0.144 | 5/5 |
| Split-Fusion vs Frozen-Fusion | +0.187, +0.094, +0.086, +0.151, +0.183 | +0.140 | 5/5 |

## 2.0 FA/h

| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | eTaR_d | eTaP_d | predictions |
|---|---|---|---|---|---|---|---|---|
| Central | B0 | 0.638 | 0.448 | 0.525 | 0.461-0.548 | 0.667 | 0.448 | 184 |
| Zone-Local | B1 | 0.652 | 0.247 | 0.357 | 0.319-0.385 | 0.700 | 0.247 | 220 |
| Zone-Local+Inv | B2 | 0.738 | 0.260 | 0.385 | 0.352-0.406 | 0.772 | 0.260 | 222 |
| Split-Fusion | M | 0.562 | 0.392 | 0.461 | 0.433-0.520 | 0.611 | 0.392 | 205 |
| Split-Fusion+Inv | M+inv | 0.706 | 0.436 | 0.539 | 0.505-0.569 | 0.744 | 0.436 | 209 |
| Frozen-Fusion | M-frozen | 0.661 | 0.248 | 0.360 | 0.319-0.394 | 0.711 | 0.248 | 225 |

| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |
|---|---|---|---|
| Split-Fusion vs Zone-Local | +0.135, +0.052, +0.133, +0.112, +0.088 | +0.104 | 5/5 |
| Split-Fusion+Inv vs Central | +0.021, -0.009, +0.009, +0.002, +0.045 | +0.013 | 4/5 |
| Split-Fusion+Inv vs Zone-Local+Inv | +0.163, +0.119, +0.196, +0.162, +0.131 | +0.154 | 5/5 |
| Split-Fusion vs Frozen-Fusion | +0.126, +0.047, +0.133, +0.112, +0.087 | +0.101 | 5/5 |

