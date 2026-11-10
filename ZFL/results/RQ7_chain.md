# RQ7: GRAD-RL chain at L3 on M+inv vs B0 (seed 42, 2026-10-30)

Runs: `scripts/06_l3_chain.py` (K1 replaced by M+inv, K2-local retrained on M-based features of
10,854 alarmed train-split attack windows, K2 global and K4 PPO copied from v2.1), GRAD-RL
`05_live_test.py` on the full attack-period file (449,919 rows), analysis with GRAD-RL
`07_live_analysis.py` and `scripts/07_chain_compare.py` (`chain_compare_seed42.json`).
The B0 re-run reproduces `live_analysis_v2.1.json` exactly (all metrics equal), so the
B0 column is v2.1.

## 1. Chain results at the default thresholds

| | M+inv chain | B0 chain (v2.1) |
|---|---|---|
| detection, all 36 | **0.94** (34) | 0.86 (31) |
| detection, unseen test 6 | 1.00 | 0.67 |
| median detection delay | 1.5 s | 9 s |
| technique accuracy (detected) | 0.82 (n 34) | 0.84 (n 31) |
| location accuracy (detected) | 0.79 (n 33) | 0.87 (n 31) |
| appropriate response (detected) | 0.97 | 1.00 |
| appropriate response, strict | 0.94 | 1.00 |
| median response delay | 0 s | 43 s |
| incidents with a human request | 0.18 | 0.23 |
| **false incidents / day** (attack-period normal, 4.04 days) | **106.7** | 51.2 |
| **disruptive actions / day** | **185.8** | 81.9 |
| human requests / day | 6.2 | 3.7 |
| alarm time share on normal | 0.162 | 0.031 |
| latency p50 / p99 | 8.6 / 18.6 ms | 2.8 / 9.8 ms |

Paired per attack (McNemar exact, B0-only / M-only): detection 0/3, p = 0.25 (gained #4, #14, #34);
appropriate response 0/2, p = 0.5 (gained #4, #34; #14 detected but not answered appropriately).
On attacks both detect, M+inv is faster on 15 and slower on 2 (median difference 0 s).
No attack that the B0 chain answers appropriately is lost.

## 2. Reading

1. Response quality is kept: on the attacks both chains detect, technique, response and human-request
   shares are within noise. The extra detections are not free:
2. **Operator burden is not kept at the default threshold.** False incidents and disruptive actions
   per day are about 2× B0. Cause is K1, not the chain: K1 alarm share on normal rows grows from 2–9 %
   (28/29 Dec) to 16–28 % (30 Dec – 2 Jan), the same analyser drift as in G2 (Z4/Z2). Invariant alarms
   are identical in both chains. This matches M's higher default FA/h in G3 (4.75 vs 1.76).
3. At the default thresholds the comparison is therefore not at equal false-alarm rate (PLAN rule).
   The matched operating point is measured in §5 (m = 1.7). Correction: a first version of this
   section gave m ≈ 2.1; it compared M's raw exceedances with B0's persistence-filtered alarms. Raw
   against raw (ratio > m vs B0 ratio > 1, 381 onsets each) gives m = 1.7.

## 3. D7 check: PPO inputs, B0 vs M+inv

Two-sample KS on train-split rows in an incident (n M 11,054, B0 9,379):

| input | D | p | median M / B0 |
|---|---|---|---|
| risk | 0.10 | < 1e-36 | 6.21 / 5.91 |
| K2 confidence | 0.23 | < 1e-200 | 0.995 / 0.997 |
| hazard | 0.09 | < 1e-36 | 0.223 / 0.180 |

With n ≈ 10^4 every difference is significant; the effect sizes are small (risk, hazard) to moderate
(confidence), the medians are close, and the PPO decisions on the paired attacks are as appropriate as
with B0. D7 gives no numeric threshold for "materially"; my reading is that PPO retraining is **not**
required, but this is a judgement, so it is reported here for the decision. (a_bar is not logged in
`decisions.csv`; K2 confidence stands in for the K2 probabilities.)

## 4. Options (decided: B, see §5)

| | Option | Cost |
|---|---|---|
| A | Second live run of the M+inv chain at the matched K1 multiplier (see §5, m = 1.7); PPO kept. | ≈ 80 min CPU |
| B | A, plus PPO retrained on M-based episodes with 3 seeds and both reported | A + 3 × 1M PPO steps (several CPU hours) |
| C | Accept the default-threshold result: RQ7 response quality kept, operator burden not kept | none |

## 5. Option B (decided 2026-10-30): matched K1 operating point and PPO retrained

Setup: M+inv K1 threshold × m = 1.7 (raw K1 exceedance onsets on attack-period normal equal to B0,
`chain_compare_seed42.json`; evaluation convention of DESIGN 5.5, chosen on attack-period normal).
Evidence for K4 rebuilt with M+inv at m = 1.7 (GRAD-RL `02_evaluate_detectors.py`, 20 train attack
episodes); PPO retrained with seeds 42/43/44, 1M steps each (`03_train_k4.py`, ≈ 15 min per seed).
Live runs: `scripts/run_rq7_matched.sh`, `scripts/run_rq7_ppo.sh`. The 4 live runs ran in parallel
and the PC slept overnight in between; decisions are row-based, so only latency is affected
(latency: use §1, the threshold does not change the cost per row).

| | B0 (v2.1) | M+inv m = 1, v2.1 PPO | **M+inv m = 1.7, v2.1 PPO** | m = 1.7, PPO s42 | s43 | s44 |
|---|---|---|---|---|---|---|
| detection, all 36 | 0.86 (31) | 0.94 (34) | **0.86 (31)** | 0.86 | 0.86 | 0.86 |
| detection, unseen test 6 | 0.67 | 1.00 | **0.83** | 0.83 | 0.83 | 0.83 |
| median detection delay | 9 s | 1.5 s | **7 s** | 7 s | 7 s | 7 s |
| technique / location acc. | 0.84 / 0.87 | 0.82 / 0.79 | **0.81 / 0.87** | same | same | same |
| appropriate response | 1.00 | 0.97 | **1.00** | 1.00 | 1.00 | 1.00 |
| appropriate, strict | 1.00 | 0.94 | **1.00** | 0.97 | 1.00 | 1.00 |
| median response delay | 43 s | 0 s | **8 s** | 8 s | 8 s | 8 s |
| incidents with a human request | 0.23 | 0.18 | **0.19** | 0.19 | 0.19 | 0.97 |
| false incidents / day | 51.2 | 106.7 | **39.1** | 39.1 | 39.1 | 39.1 |
| disruptive actions / day | 81.9 | 185.8 | **56.7** | 43.8 | 54.9 | 75.7 |
| human requests / day | 3.7 | 6.2 | **8.7** | 5.2 | 7.2 | 32.2 |
| alarm time share on normal | 0.031 | 0.162 | **0.041** | 0.041 | 0.041 | 0.041 |

Paired per attack vs B0, all four m = 1.7 runs: detection and appropriate response lose #2 and gain
#34 (1/1, McNemar p = 1.0). PPO evaluation on held-out episodes (`k4_s*.json`): attack return
5.02 / 5.12 / 5.13, contained 0.95, no safety incident; false-alarm return −24.6 / −4.2 / −3.4.

Reading:
1. **At equal K1 false-alarm rate the M+inv chain keeps the v2.1 response quality** (same 31 attacks
   detected, all answered appropriately, 5 of 6 unseen test attacks vs 4 of 6) and lowers operator
   burden on false incidents (39 vs 51 per day, disruptive actions 57 vs 82), with faster response
   (8 s vs 43 s median). Only human requests per day are higher (8.7 vs 3.7).
2. **PPO retraining is not needed** (D7): detection, technique, response and delay are identical
   with all three retrained policies; only the false-alarm behaviour differs, and it differs more
   between PPO seeds (human requests 5.2–32.2 per day, disruptive 44–76) than between v2.1 PPO and the
   retrained ones. Seed s44 sends almost every incident to a human. The v2.1 policy lies inside the
   retrained range, so it is kept for the rest of the work.
3. Limits: one M seed (42), one live run per policy; B0's own PPO seed variance is not measured, so
   the human-request difference (8.7 vs 3.7) may be partly PPO seed noise; m is chosen on
   attack-period normal (operating-curve convention, not a deployable calibration).

**RQ7 answer (seed 42): yes at the matched operating point; at the default threshold the operator
burden doubles because of K1 drift false alarms (§1–2).**

## 6. M seeds 43 and 44 (protocol §5: ≥ 3 seeds), v2.1 PPO (added 2026-10-31)

Same steps as seed 42 (`scripts/run_rq7_seeds.sh`): prepare (K2-local retrained on the seed's M
features), live at m = 1, `07_chain_compare.py` (matched multiplier m* of that seed, raw K1 onsets
on attack-period normal equal to B0's), live at m*. m* = 1.7 / 2.45 / 1.75 for seeds 42 / 43 / 44.
The two seeds ran in parallel with Phase 5; latency from these runs is not used.

| | B0 | s42 m=1 | s42 m=1.7 | s43 m=1 | s43 m=2.45 | s44 m=1 | s44 m=1.75 |
|---|---|---|---|---|---|---|---|
| detection, all 36 | 0.86 | 0.94 | 0.86 | 0.92 | 0.83 | 0.89 | 0.89 |
| detection, unseen test 6 | 0.67 | 1.00 | 0.83 | 0.83 | 0.67 | 0.83 | 0.83 |
| median detection delay s | 9 | 1.5 | 7 | 0 | 2.5 | 1.5 | 6 |
| technique acc. | 0.84 | 0.82 | 0.81 | 0.94 | 0.90 | 0.84 | 0.81 |
| location acc. | 0.87 | 0.79 | 0.87 | 0.79 | 0.83 | 0.81 | 0.81 |
| appropriate response | 1.00 | 0.97 | 1.00 | 0.97 | 1.00 | 1.00 | 0.97 |
| appropriate, strict | 1.00 | 0.94 | 1.00 | 0.97 | 1.00 | 1.00 | 0.97 |
| median response delay s | 43 | 0 | 8 | −16 | 5 | 4 | 6 |
| incidents with a human request | 0.23 | 0.18 | 0.19 | 0.18 | 0.10 | 0.12 | 0.12 |
| false incidents / day | 51.2 | 106.7 | 39.1 | 122.5 | 47.0 | 117.1 | 46.5 |
| disruptive actions / day | 81.9 | 185.8 | 56.7 | 367.2 | 123.2 | 218.3 | 105.9 |
| human requests / day | 3.7 | 6.2 | 8.7 | 9.7 | 8.9 | 9.2 | 8.9 |
| alarm time share on normal | 0.03 | 0.16 | 0.04 | 0.42 | 0.08 | 0.21 | 0.05 |

(Negative median response delay, s43 m = 1: the response comes from an incident already open on a
false alarm before the attack starts.)

Paired per attack vs B0 (McNemar exact, B0-only / M-only):

| run | detection | appropriate response |
|---|---|---|
| s42 m=1.7 | lost #2, gained #34, p = 1.0 | lost #2, gained #34, p = 1.0 |
| s43 m=2.45 | lost #2, p = 1.0 | lost #2, p = 1.0 |
| s44 m=1.75 | gained #34, p = 1.0 | lost #2, gained #34, p = 1.0 |
| s45 m=2.25 (Phase 8.1) | lost #19, gained #34, p = 1.0 | lost #2, #19, gained #34, p = 1.0 |
| s46 m=2.25 (Phase 8.1) | lost #2, #17, p = 0.5 | lost #2, #17, p = 0.5 |
| pooled, 5 seeds | 5/3, p = 0.73 | 7/3, p = 0.34 |

Reading over three seeds:
1. **Response quality is kept at the matched point in every seed**: detection 30–32 of 36 vs 31,
   appropriate response 0.97–1.00 vs 1.00, no significant per-attack difference (only #2 and #34
   change); response is faster (5–8 s vs 43 s median).
2. **Operator burden is only partly kept.** False incidents per day are slightly below B0 in all
   seeds (39–47 vs 51). Disruptive actions per day are lower in seed 42 only (57 vs 82) and higher in
   seeds 43/44 (123 / 106). Human requests per day are higher in all seeds (8.7–8.9 vs 3.7). The
   seed-42 statement "fewer disruptive actions" (§5) does not hold over seeds.
3. At the default threshold every seed doubles or more the false incidents (107–123 / day) and the
   disruptive actions (186–367 / day), as in §1.

**RQ7 answer (3 M seeds): at the matched K1 operating point the chain keeps the v2.1 response
quality (detection, technique, appropriate response) and answers faster; operator burden is mixed:
fewer false incidents, but more human requests in all seeds and more disruptive actions in 2 of 3
seeds. At the default threshold operator burden is not kept.**
