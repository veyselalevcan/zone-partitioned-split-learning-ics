# Follow-up checks (DESIGN 16.H; post-hoc, exploratory)

## 1. Tag-mean contrasts (attack-level, uncorrected)

| FA/h | protocol | comparison | difference [95% CI] | p |
|---|---|---|---|---|
| 0.5 | P0 | Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | +0.6 [+0.0, +1.6] | 0.500 |
| 0.5 | P0 | Zone-Local+Inv (tag-mean) - Central | -1.6 [-4.0, +0.0] | 0.250 |
| 0.5 | P0 | Split-Fusion (tag-mean) - Zone-Local (tag-mean) | -0.2 [-3.0, +2.2] | 1.000 |
| 0.5 | P0 | Split-Fusion+Inv (tag-mean) - Central | -1.0 [-2.6, +0.0] | 0.500 |
| 0.5 | P4 | Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | +0.6 [+0.0, +1.6] | 0.500 |
| 0.5 | P4 | Zone-Local+Inv (tag-mean) - Central | -1.6 [-4.0, +0.0] | 0.250 |
| 0.5 | P4 | Split-Fusion (tag-mean) - Zone-Local (tag-mean) | -0.8 [-3.6, +1.6] | 0.703 |
| 0.5 | P4 | Split-Fusion+Inv (tag-mean) - Central | -1.0 [-2.6, +0.0] | 0.500 |
| 1.0 | P0 | Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | +1.6 [+0.0, +4.0] | 0.250 |
| 1.0 | P0 | Zone-Local+Inv (tag-mean) - Central | -1.4 [-3.8, +0.0] | 0.500 |
| 1.0 | P0 | Split-Fusion (tag-mean) - Zone-Local (tag-mean) | +1.0 [-3.0, +5.0] | 0.708 |
| 1.0 | P0 | Split-Fusion+Inv (tag-mean) - Central | +0.2 [-0.6, +1.2] | 1.000 |
| 1.0 | P4 | Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | +1.6 [-0.2, +4.0] | 0.375 |
| 1.0 | P4 | Zone-Local+Inv (tag-mean) - Central | -1.4 [-3.8, +0.0] | 0.500 |
| 1.0 | P4 | Split-Fusion (tag-mean) - Zone-Local (tag-mean) | +1.2 [-2.8, +5.4] | 0.647 |
| 1.0 | P4 | Split-Fusion+Inv (tag-mean) - Central | +0.2 [-1.2, +2.2] | 1.000 |
| 2.0 | P0 | Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | +1.6 [-0.6, +4.4] | 0.375 |
| 2.0 | P0 | Zone-Local+Inv (tag-mean) - Central | -1.8 [-4.6, +0.0] | 0.500 |
| 2.0 | P0 | Split-Fusion (tag-mean) - Zone-Local (tag-mean) | +2.0 [-0.8, +5.2] | 0.273 |
| 2.0 | P0 | Split-Fusion+Inv (tag-mean) - Central | -0.2 [-2.8, +2.6] | 1.000 |
| 2.0 | P4 | Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | +1.8 [-0.6, +5.0] | 0.375 |
| 2.0 | P4 | Zone-Local+Inv (tag-mean) - Central | -2.2 [-5.2, +0.0] | 0.250 |
| 2.0 | P4 | Split-Fusion (tag-mean) - Zone-Local (tag-mean) | +2.0 [-0.8, +5.4] | 0.305 |
| 2.0 | P4 | Split-Fusion+Inv (tag-mean) - Central | -0.4 [-2.8, +2.0] | 1.000 |

## 2. eTaPR of the tag-mean variants at P0 (mean over 5 seeds)

| variant | FA/h | detected | eTaR | eTaP | eTaF1 |
|---|---|---|---|---|---|
| Zone-Local (tag-mean) | 0.5 | 19.8 | 0.402 | 0.689 | 0.507 |
| Zone-Local (tag-mean) | 1.0 | 22.0 | 0.459 | 0.533 | 0.492 |
| Zone-Local (tag-mean) | 2.0 | 24.6 | 0.496 | 0.351 | 0.407 |
| Zone-Local+Inv (tag-mean) | 0.5 | 27.2 | 0.590 | 0.728 | 0.651 |
| Zone-Local+Inv (tag-mean) | 1.0 | 27.8 | 0.647 | 0.595 | 0.619 |
| Zone-Local+Inv (tag-mean) | 2.0 | 28.6 | 0.663 | 0.408 | 0.502 |
| Split-Fusion (tag-mean) | 0.5 | 19.6 | 0.441 | 0.691 | 0.537 |
| Split-Fusion (tag-mean) | 1.0 | 23.0 | 0.480 | 0.561 | 0.517 |
| Split-Fusion (tag-mean) | 2.0 | 26.6 | 0.533 | 0.383 | 0.444 |
| Split-Fusion+Inv (tag-mean) | 0.5 | 27.8 | 0.612 | 0.727 | 0.664 |
| Split-Fusion+Inv (tag-mean) | 1.0 | 29.4 | 0.631 | 0.600 | 0.614 |
| Split-Fusion+Inv (tag-mean) | 2.0 | 30.2 | 0.677 | 0.426 | 0.522 |
| Frozen-Fusion (tag-mean) | 0.5 | 19.8 | 0.402 | 0.689 | 0.507 |
| Frozen-Fusion (tag-mean) | 1.0 | 22.6 | 0.469 | 0.536 | 0.500 |
| Frozen-Fusion (tag-mean) | 2.0 | 26.2 | 0.530 | 0.355 | 0.421 |

| comparison (eTaF1) | FA/h | per-seed diff | mean | seeds new > ref |
|---|---|---|---|---|
| Split-Fusion (tag-mean) - Zone-Local (tag-mean) | 0.5 | +0.091, +0.019, -0.032, +0.032, +0.043 | +0.031 | 4/5 |
| Split-Fusion (tag-mean) - Zone-Local (tag-mean) | 1.0 | +0.084, -0.011, -0.027, +0.050, +0.025 | +0.024 | 3/5 |
| Split-Fusion (tag-mean) - Zone-Local (tag-mean) | 2.0 | +0.088, -0.027, +0.011, +0.005, +0.105 | +0.037 | 4/5 |
| Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | 0.5 | +0.044, +0.021, -0.027, +0.007, +0.020 | +0.013 | 4/5 |
| Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | 1.0 | +0.037, -0.033, -0.044, +0.035, -0.022 | -0.005 | 2/5 |
| Split-Fusion+Inv (tag-mean) - Zone-Local+Inv (tag-mean) | 2.0 | +0.037, -0.055, +0.003, +0.005, +0.106 | +0.019 | 4/5 |

## 3. Campaign drift (descriptive)

Standardised mean shift |mean - mean_2015train| / sd_2015train over the detector tags.

| data | median shift (sd) | tags > 1 sd |
|---|---|---|
| 2015 test-period normal | 0.10 | 9 of 36 |
| A10 | 1.23 | 19 of 36 |
| A11 | 1.26 | 20 of 36 |
