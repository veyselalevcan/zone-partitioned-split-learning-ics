# Phase 5: resilience and leakage of M+inv (seeds [42, 43, 44])

Script `scripts/08_resilience.py`, summary `scripts/09_resilience_stats.py`. Detection = K1 + invariants at the 1 FA/h point of the operating curve (attack-period normal, DESIGN 5.5).

## D8 single-zone dropout (RQ4a, H3)

| zone offline | s42: detected / lost / only-in-zone | s43: detected / lost / only-in-zone | s44: detected / lost / only-in-zone | H3 |
|---|---|---|---|---|
| none (full) | 30 / – / – | 29 / – / – | 28 / – / – | |
| Z1 | 25 / 5 [1, 3, 21, 33, 34] / 4 | 25 / 4 [1, 3, 21, 33] / 4 | 25 / 4 [1, 3, 21, 33] / 4 | 2/3 |
| Z2 | 25 / 6 [3, 6, 16, 21, 24, 34] / 6 | 24 / 6 [3, 6, 7, 16, 24, 32] / 7 | 26 / 5 [6, 7, 16, 24, 32] / 9 | 3/3 |
| Z3 | 26 / 4 [7, 16, 17, 41] / 3 | 23 / 6 [7, 16, 17, 23, 32, 41] / 5 | 23 / 5 [7, 16, 23, 26, 41] / 5 | 1/3 |
| Z4 | 26 / 4 [25, 27, 31, 39] / 4 | 25 / 4 [25, 27, 31, 39] / 4 | 25 / 4 [25, 27, 31, 39] / 4 | 3/3 |
| Z56 | 29 / 1 [20] / 1 | 27 / 2 [17, 20] / 2 | 27 / 1 [20] / 1 | 3/3 |

H3 holds in 12 of 15 zone×seed cases. Lost attacks not explained by the only-in-zone bound: s42 Z1 [34]; s42 Z3 [17]; s43 Z3 [17]

## D9 falsified zone (RQ4b, H4)

| seed | case 1 spoofing: c_z first | case 2 replay: c_z first | replay: detected full -> replay |
|---|---|---|---|
| 42 | 0.67 (n 15) | 0.35 (n 26) | 20 -> 21 |
| 43 | 0.53 (n 15) | 0.31 (n 26) | 19 -> 21 |
| 44 | 0.47 (n 15) | 0.27 (n 26) | 18 -> 21 |

Mean share ranked first: case 1 0.56, case 2 0.31 (H4 needs >= 0.70: **not met**).

## D10 embedding inversion (RQ5, H5)

Zone mean R^2 (per tag clipped at 0) / median raw R^2, attacker with 100 % of train normal; mean ± sd over seeds. Detection at 1 FA/h with noise.

| noise k | Z1 | Z2 | Z3 | Z4 | Z56 | 10 % attacker, max zone | detected (lost) per seed |
|---|---|---|---|---|---|---|---|
| 0 | 0.98 ± 0.00 / 0.99 | 0.65 ± 0.03 / 0.82 | 0.72 ± 0.01 / 0.85 | 0.11 ± 0.03 / 0.06 | 0.13 ± 0.05 / 0.01 | 0.98 | 30 29 28 |
| 0.5 | 0.95 ± 0.00 / 0.95 | 0.64 ± 0.01 / 0.95 | 0.68 ± 0.02 / 0.78 | 0.06 ± 0.03 / -0.01 | 0.14 ± 0.01 / -0.10 | 0.95 | 29(1) 28(1) 28(0) |
| 1 | 0.87 ± 0.00 / 0.87 | 0.62 ± 0.01 / 0.91 | 0.55 ± 0.03 / 0.62 | 0.05 ± 0.03 / -0.03 | 0.14 ± 0.01 / -0.10 | 0.86 | 29(1) 28(1) 28(0) |
| 2 | 0.57 ± 0.01 / 0.59 | 0.42 ± 0.00 / 0.61 | 0.29 ± 0.01 / 0.34 | 0.02 ± 0.01 / -0.04 | 0.10 ± 0.01 / -0.10 | 0.56 | 29(1) 28(1) 28(0) |

H5 (every zone mean R^2 <= 0.5, <= 1 attack lost): **not met**.

## Reading (2026-10-31)

1. **RQ4a / H3, zone dropout: mostly graceful.** With one zone offline M+inv loses 1–6 of 28–30
   attacks at 1 FA/h. In 12 of 15 zone×seed cases the loss stays within the attacks whose evidence
   is only in that zone (H3 bound, DESIGN 5.5); the 3 exceptions exceed it by one attack each
   (#34 with Z1 off, #17 with Z3 off), i.e. the degraded fusion model loses a little cross-zone
   evidence beyond the dropped zone. Z2 and Z3 hurt most (their tags carry the cross-zone
   invariants FIT201/FIT301/LIT301). H3 is met in its graceful sense, not in every case.
2. **RQ4b / H4, falsified zone: not met.** c_z ranks the falsified zone first in 0.56 of the
   spoofing attacks (case 1) and 0.31 of the conduit replays (case 2), against 0.70 required. In
   case 1 the wrong zone is often a downstream zone (Z4 in 3 of 5 misses, seed 42) where the
   physical effect appears, so c_z tends to point to the effect, not to the lying zone. Replay does not hide the attacks: detection at 1 FA/h is 18–20
   without and 21 with replay, carried by the explicit cross-zone invariants (mass balances see
   the replayed level/flow contradict the other zones). Part of the gain comes from the splice at
   the replay start (the zone's data jumps to the recorded period); this is a naive replay without
   blending, so the detection gain is an upper bound. 3 of 26 replays were skipped (no normal data
   of the zone right before the attack).
3. **RQ5 / H5, leakage: not met.** An L3 attacker reconstructs Z1 almost exactly from h_z (R² 0.98,
   also with only 10 % of the data) and Z2/Z3 partly (0.65/0.72). With d = 8 and 4–9 tags the
   embedding is nearly a re-coding of the zone. Gaussian noise costs at most 1 attack at 1 FA/h up to
   k = 2 but still leaves Z1 at R² 0.57. Z4/Z56 show low R² already without noise; this is mostly
   the attack-period analyser drift (AIT401 almost constant in the evaluation period; Z4/Z56 are
   AIT/FIT dominated), not privacy. Consequence (R8, DESIGN D10): inside one plant the claim is
   segmentation and resilience, not privacy of the zone data.
4. Limits: D8 recalibrates thresholds per degraded mode from validation normal (a deployed L3
   would hold these calibrations in advance); D9 uses dataset attacks and a simple replay only, no
   adaptive attacker; D10 attacker is one MLP size; R² measured on the attack period (drift).
