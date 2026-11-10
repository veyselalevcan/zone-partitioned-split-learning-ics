# G3 assessment: M / M+inv / M-frozen on SWaT 2015 (2026-10-30)

Runs: seeds 42–44, full epochs (20 + 5 maintenance, early stopping). Tables: `vertical_summary.md`,
`baselines_summary.md`. Curve 0.5–32 and tag-mean aggregation as fixed at G2 (DESIGN 5.5).

## 1. Detection (all 36 attacks, mean over seeds)

| variant | 0.5 FA/h | 1 FA/h | 2 FA/h | default (FA/h) | zone acc. |
|---|---|---|---|---|---|
| B0 central | 29.0 | 29.7 | 30.3 | 30.3 (1.76) | 0.80 |
| B1 zone-local | 18.3 | 20.0 | 29.0 | 32.0 (3.42) | 0.61 |
| B2 = B1 + cross-zone invariants | 25.7 | 26.7 | 31.3 | 33.0 (3.45) | 0.61 |
| **M** (split learning) | 22.7 | 24.7 | 28.0 | 32.3 (4.73) | 0.74 |
| **M+inv** | 27.3 | **29.3** | 30.7 | 33.0 (4.75) | 0.74 |
| M-frozen (Decoupled VFL) | 18.3 | 20.0 | 29.0 | 32.3 (4.01) | 0.58 |
| M-mean / M+inv-mean | 19.7 / 27.7 | 23.0 / 29.3 | 26.7 / 30.0 | 28.3 / 31.0 (2.65) | 0.75 |

Pooled McNemar at 1 FA/h (ref_only / new_only): M vs B1 0/14, p < 0.001 (+4.7); M vs B0 16/1, p < 0.001
(−5.0); M+inv vs B0 2/1, p = 1.0 (−0.3, CI [−2.0, +1.0]); M+inv vs B2 0/8, p = 0.008 (+2.7);
M vs M-frozen 0/14, p < 0.001. Cross-zone attacks (17) at 1 FA/h: B0 17.0, B1 14.3, M 16.7, M+inv 17.0.
Zone localisation (paired): M − B1 +0.12 [+0.01, +0.22]; M − B0 −0.04 [−0.15, +0.07].

## 2. Hypotheses

| | Criterion | Result |
|---|---|---|
| H1 (reframed), M | M − B1 ≥ +3 at 1 FA/h, p < 0.05 | met (+4.7, p < 0.001) |
| | M ≥ B0 − 1 at 1 FA/h | **not met** (−5.0) |
| | localisation M − B1, CI above 0 | met (+0.12, CI low +0.01) |
| H1, M-mean | same, tag-mean aggregation | not met (+1.3 vs B1-mean, p = 0.45) |
| G3 (PLAN) | M ≥ B0 − 1 at equal FA/h | M: no; **M+inv: yes** (−0.3 at 1 FA/h, −1.7 at 0.5 FA/h) |
| H2 | localisation M > B0, CI above 0 | not met (−0.04, CI spans 0) |

## 3. Reading

1. Split learning matters: with frozen zone AEs (Decoupled VFL) the cross-zone score c_z adds nothing,
   and M-frozen equals B1 attack for attack. With gradients to the zones, M recovers 4.7 of the
   9.7 attacks B1 loses at 1 FA/h and most of the localisation loss.
2. The learned path alone does not reach B0. The remaining gap is on intra-zone attacks
   (M 8.0 vs B0 12.7 of 19); on cross-zone attacks M is within 0.3 of B0. The zone-local drift
   false alarms (G2) still limit the low-FA points; M's default FA/h is higher (4.7).
3. Learned path + the 4 explicit conduit signals (M+inv) matches B0 at 0.5–2 FA/h without sending raw
   tags, and beats the engineered baseline B2 (+2.7 at 1 FA/h, p = 0.008). Learned and explicit
   cross-zone evidence are complementary, not redundant (R3).
4. Tag-mean aggregation lowers default FA/h (2.65) but does not improve the matched-FA points;
   the max aggregation is at least as good once FA/h is matched.

## 4. Options for the G3 decision

| | Option | Effect |
|---|---|---|
| A | Accept **M+inv** as the vertical design for Phase 4 (GRAD-RL chain at L3). Report H1 for pure M honestly as partly met. | Phase 4 starts on M+inv (max aggregation). |
| B | First try to close M's gap (e.g. d = 16 sensitivity from D2, or zone-local drift handling) | +1 day CPU per variant; any fix chosen after test results is a sensitivity analysis only. |
