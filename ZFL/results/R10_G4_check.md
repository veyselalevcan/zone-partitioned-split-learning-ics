# R10 diagnosis and gate G4 (seed 42, 2026-11-02)

Script `scripts/10_g4_check.py` (site loader `zfl/sites.py`), results `g4_check_seed42.json`,
`g4_check_noAIT_seed42.json`. Zone LSTM-AEs (B1 architecture) trained on one site's train normal
(first 70 %), calibrated on its val normal (next 15 %), scored on the target site's last 15 % of normal
data. Metric: share of windows in alarm (K1 persistence), the R10 quantity. G4 (DESIGN D11):
≤ 5 % between A10 and A11. Start-up skipped (A10 6 h, A11 1 h per day).

## 1. Tag mapping and value coding

All 51 2015 tags are present in A10/A11 with the same codes (MV 0/1/2, P 1/2). 'Bad Input' strings
are rare (forward-filled). Operating points differ strongly from 2015 (AIT201 266 → 126/67,
FIT401 1.71 → 1.0, FIT50x lower, AIT401 = 0, P402 2 → 1, MV301/MV303 constant) and also between A10
and A11 (AIT202 8.95 / 10.1, AIT501 7.9 / 9.2, AIT503 243 / 126). **The tag map is not the cause.**

## 2. Window flag rate (all 5 zones)

| source → target | strict (source scaler + threshold) | target scaler | target scaler + threshold (D11) |
|---|---|---|---|
| A10 → A11 | 0.999 | 0.971 | **0.151** |
| A11 → A10 | 1.000 | 1.000 | **0.000** |
| 2015 → A10 / A11 | 1.000 / 0.999 | 1.000 / 0.999 | 0.130 / 0.301 |
| A10 / A11 → 2015 | 1.000 / 1.000 | 1.000 / 1.000 | 0.207 / 0.543 |
| same site: A10 → A10 / A11 → A11 / 2015 → 2015 (B1) | 0.158 / 0.566 / 0.486 | | |
| A10 trained on 1.8 h + 23 min val (July-2019 setup) → A10 | **1.000** | | |

## 3. Without analyser tags (AIT*, diagnostic only)

| | strict | target scaler | target scaler + threshold |
|---|---|---|---|
| A10 → A11 | 0.999 | 0.002 | 0.087 |
| A11 → A10 | 1.000 | 0.918 | 0.008 |
| same site A10 / A11 | 0.244 / 0.369 | | |

## 4. Diagnosis

1. **R10 cause = the short normal period.** A model trained on 1.8 h of A10 (the July-2019 setup of
   v1) flags 100 % of later A10 normal windows. A10/A11 have 105 h / 16 h normal and remove this
   cause.
2. **Strict transfer is impossible**: operating points differ, the median ratio is 10–10⁴ ×
   threshold. Per-site scaler and threshold (D11 personalisation) are required.
3. **The remaining blocker is drift inside a site, not between sites.** The same-site flag rate 16 h
   (A10) or one day (A11) later is 16–57 %, larger than the personalised cross-site rates (0–15 %).
   Alarms come from Z56 and Z4: analysers (AIT) and, without them, the RO flows/pressures of Z56
   (FIT50x/PIT50x). This is the drift of G2, now also at the new sites.
4. **G4 as written (≤ 5 %) is not met**: A11 → A10 passes (0.0 %), A10 → A11 fails (15.1 %; 8.7 %
   without AIT).

## 5. Options for G4

| | Option | Effect |
|---|---|---|
| A | Proceed with D11 as designed (per-site scaler + threshold) plus D6 maintenance per site; compare all horizontal variants at equal FA/h on the 2015 attacks; report the site flag rates honestly | keeps the protocol; G4 criterion replaced by "cross-site ≤ same-site" (met) |
| B | A, and drop AIT tags at the horizontal level for all variants | lower cross-site rates; changes the feature set vs Phases 2–5 |
| C | Stop Phase 6 here; report R10/G4 as a finding (drift limits cross-site FL on SWaT) | no RQ6 result |
