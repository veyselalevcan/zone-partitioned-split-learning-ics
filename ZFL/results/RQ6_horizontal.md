# Phase 6 / RQ6: per-zone FedAvg (2015 + A10 + A11) vs 2015 alone (seeds [42, 43, 44])

Detected of 36 attacks (zone max ratio + 9 invariants), mean ± sd over seeds; FedAvg − local: difference [bootstrap 95 % CI], pooled McNemar (local-only / fed-only, p).

| 2015 normal data | point | local | FedAvg | FedAvg − local | McNemar |
|---|---|---|---|---|---|
| full | default | 33.0 ± 0.0 | 33.0 ± 0.8 | -0.0 [-1.0, +1.0] | 1/1, p=1.000 |
| full | at_0.5 | 25.7 ± 0.5 | 26.7 ± 0.5 | +1.0 [+0.0, +2.7] | 0/3, p=0.250 |
| full | at_1.0 | 26.7 ± 0.9 | 27.3 ± 0.9 | +0.7 [+0.0, +1.7] | 0/2, p=0.500 |
| full | at_2.0 | 31.3 ± 1.7 | 28.0 ± 0.8 | -3.3 [-6.0, -1.0] | 11/1, p=0.006 |
| 16 h | default | 30.0 ± 0.8 | 31.0 ± 0.8 | +1.0 [-0.7, +3.0] | 2/5, p=0.453 |
| 16 h | at_0.5 | 27.3 ± 0.5 | 27.0 ± 0.0 | -0.3 [-1.0, +0.0] | 1/0, p=1.000 |
| 16 h | at_1.0 | 29.0 ± 0.0 | 28.0 ± 1.4 | -1.0 [-2.7, +0.0] | 4/1, p=0.375 |
| 16 h | at_2.0 | 29.0 ± 0.0 | 31.0 ± 0.8 | +2.0 [+0.7, +4.0] | 1/7, p=0.070 |
| 4 h | default | 29.3 ± 0.5 | 30.0 ± 0.0 | +0.7 [-1.0, +3.0] | 1/3, p=0.625 |
| 4 h | at_0.5 | 28.0 ± 0.8 | 27.7 ± 0.9 | -0.3 [-1.0, +0.0] | 3/2, p=1.000 |
| 4 h | at_1.0 | 28.7 ± 0.5 | 27.7 ± 0.9 | -1.0 [-2.7, +0.0] | 4/1, p=0.375 |
| 4 h | at_2.0 | 29.7 ± 0.5 | 29.7 ± 0.5 | +0.0 [-2.0, +2.0] | 2/2, p=1.000 |

### Operating statistics (default threshold)

| variant | FA/h | window FPR | median MTTD s | zone acc. | FedAvg rounds (mean over zones) |
|---|---|---|---|---|---|
| local-full | 3.45 ± 0.41 | 0.4645 ± 0.0375 | 24 ± 0 | 0.61 ± 0.01 | – |
| fed-full | 4.04 ± 0.61 | 0.3346 ± 0.0783 | 24 ± 0 | 0.66 ± 0.06 | 23.2 |
| local-16 | 2.24 ± 0.38 | 0.0957 ± 0.0363 | 30 ± 8 | 0.81 ± 0.04 | – |
| fed-16 | 1.41 ± 0.10 | 0.3066 ± 0.0511 | 24 ± 0 | 0.69 ± 0.05 | 23.7 |
| local-4 | 1.64 ± 0.35 | 0.0664 ± 0.0086 | 27 ± 4 | 0.82 ± 0.06 | – |
| fed-4 | 2.32 ± 0.30 | 0.2880 ± 0.0770 | 24 ± 0 | 0.67 ± 0.03 | 24.6 |

## Reading (2026-11-02)

Runs: `scripts/11_horizontal.py` (`run_phase6.sh`, seed 44 re-run alone after a crash), protocol of
DESIGN D11 (fixed before the runs). Check: local-full reproduces B2 of `baselines_seed42.json`
exactly (33 detected, 3.13 FA/h, 25/28/33 at 0.5/1/2 FA/h).

1. **RQ6: per-zone FedAvg with A10 and A11 does not help the 2015 plant with little data.** At
   0.5 and 1 FA/h every difference FedAvg − local is within ±1 attack and none is significant
   (pooled McNemar p ≥ 0.25), at every data level. At 2 FA/h the signs differ: −3.3 with the full
   week (11/1, p = 0.006), +2.0 with 16 h (1/7, p = 0.07).
2. **FedAvg costs localisation and alarm length.** Zone accuracy drops from 0.81–0.82 to 0.67–0.69
   with 16 h / 4 h, and the share of normal windows in alarm at the default threshold rises from
   0.07–0.10 to 0.29–0.31 (fewer but longer alarms: FA/h 2.2 → 1.4 at 16 h).
3. Likely cause (consistent with R10/G4): the other sites run at different operating points, and
   with weights = training windows A10 (50 k windows) dominates the global zone models (the 4 h
   2015 site has 2.4 k). Personalised scaler and threshold remove the offset but not the different
   dynamics the shared encoder learns.
4. **Little data is not the bottleneck on SWaT 2015**: 4 h or 16 h of local normal data detect
   28.7–29.0 attacks at 1 FA/h vs 26.7 with the full week, and have far lower default window FPR
   (0.07–0.10 vs 0.46). The process is cyclic and a few hours cover its normal states; the 2015
   gap between little and full data that RQ6 assumes does not exist here. Why the full-week model
   is worse at 1 FA/h is not analysed (one candidate: more of the analyser drift inside the
   training week shapes the per-tag normalisation).
5. Limits: one weighting rule; FedPer and A12 / CISS 2019 see the 2026-11-03 sections below.

**RQ6 answer: no. On SWaT, cross-plant per-zone FedAvg gives no detection gain at equal FA/h for a
plant with 4 h, 16 h or a week of normal data, and it lowers zone localisation.**

## FedPer (2026-11-03)

Protocol: DESIGN D11 "FedPer protocol" (fixed before the runs). Same runs as FedAvg, but the output
layer of each zone LSTM-AE stays at its site; encoder, latent and decoder layers are averaged.
`scripts/run_fedper.sh` (`11_horizontal.py --variants fedper`), seeds 42–44, all three levels. Full
tables are in `results/horizontal_summary.md`. Pooled McNemar is over 3 seeds × 36 attacks.

| 2015 data | 0.5 / 1 / 2 FA/h local | FedAvg | FedPer | FedPer − local at 1 FA/h (p) | window FPR local / FedAvg / FedPer | zone acc. local / FedAvg / FedPer |
|---|---|---|---|---|---|---|
| full | 25.7 / 26.7 / 31.3 | 26.7 / 27.3 / 28.0 | 26.7 / 27.0 / 28.7 | +0.3 (1.00) | 0.46 / 0.33 / 0.43 | 0.61 / 0.66 / 0.66 |
| 16 h | 27.3 / 29.0 / 29.0 | 27.0 / 28.0 / 31.0 | 27.3 / 27.7 / 30.3 | −1.3 (0.13) | 0.10 / 0.31 / 0.26 | 0.81 / 0.69 / 0.70 |
| 4 h | 28.0 / 28.7 / 29.7 | 27.7 / 27.7 / 29.7 | 27.0 / 28.3 / 29.0 | −0.3 (1.00) | 0.07 / 0.29 / 0.08 | 0.82 / 0.67 / 0.78 |

1. **FedPer gives no detection gain either.** Against local, every difference at 0.5 and 1 FA/h is
   within ±1.3 attacks and not significant (p ≥ 0.13). At 2 FA/h the full-week loss remains
   (−2.7, 8/0, p = 0.008), as for FedAvg (−3.3). Against FedAvg, no difference is larger than 1
   attack (p ≥ 0.38).
2. **FedPer partly repairs what FedAvg broke, but only with 4 h of local data.** At 4 h the default
   window FPR returns from 0.29 (FedAvg) to 0.08 (local 0.07), and zone accuracy from 0.67 to 0.78
   (local 0.82). At 16 h the repair is small (0.31 → 0.26; 0.69 → 0.70). So a site-specific output
   layer removes part of the operating-point mismatch. The different dynamics sit mainly in the
   shared encoder/decoder, which a personal head does not fix.
3. FL rounds: about 23–25 of 25, as for FedAvg. Early stopping rarely triggers, under the same
   settings as v1.

**RQ6 answer is unchanged: no.** Neither FedAvg nor FedPer gives a detection gain at equal FA/h on
SWaT for 4 h, 16 h or a week of 2015 normal data. FedPer only reduces FedAvg's costs (alarm length,
localisation) when the local site has very little data.

## A12 / CISS 2019 (Phase 6b, 2026-11-03)

See `results/Phase6b_extra.md`: not discriminative. CISS runs alarm almost permanently on test
normal (day drift). A12 gives only a hint in favour of FedAvg (lower alarm-on share, 3/3 seeds, on
0.38 h of test normal).
