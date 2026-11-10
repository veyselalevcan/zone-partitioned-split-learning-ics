# Phase 8: ablation and sensitivity study (DESIGN §10), final of 2026-11-09

Status: all of Phase 8 is complete. 8.3 covers L, C0–C5, the C\* selection and C\*-fedper (5 seeds × 2 levels each, Colab T4). 8.5 was rerun with the final round counts.
The primary results stay those of Phases 2–7 (`FINAL_SUMMARY.md`). Phase 8 checks whether they hold under 5 seeds, a second operating-point rule, other FL settings and a larger latent. Its protocol was fixed in DESIGN §10 before any run. Nothing was tuned on test attacks.

Common protocol:
- Thresholds come from validation normal only.
- Variants are compared at equal FA/h (curve m ∈ geomspace(0.5, 32, 25), persistence 6 of 10).
- Tests are pooled McNemar over seeds, with bootstrap 95 % CI of the summed per-attack difference.
- Seeds are 42–46.

Sources:
- `baselines_summary.md`, `vertical_summary.md`, `vertical_d16_summary.md`
- `resilience_summary.md`, `resilience_d16_summary.md`
- `horizontal_summary.md`, `wadi_summary.md`
- `phase8_fl_summary.md` (+ `.json`, made from `phase8_fl_compact.json` by `scripts/20_fl_compact.py` and `scripts/21_fl_ablation_stats.py`)
- `Phase8_interim_report.md` (full context)

## 8.1 Five seeds

All 3-seed conclusions hold. At 1 FA/h on SWaT 2015, detected of 36:

| comparison | 3 seeds | 5 seeds [95 % CI] | McNemar |
|---|---|---|---|
| M − B1 | +4.7 | +4.0 [+1.6, +6.8] | 1/21, p < 0.001 |
| M − B0 | −5.0 | −4.4 [−7.8, −1.4] | 25/3, p < 0.001 |
| M+inv − B0 | −0.3 | +0.0 [−0.8, +1.0] | 3/3, p = 1.0 |
| localisation M − B1 | +0.12 | +0.10 [+0.03, +0.18] | – |

Other 8.1 results:
- **Resilience.**
  - H3 holds in 20 of 25 cases. Each exception loses one attack more than the bound.
  - H4 is not met: spoofing 0.55, replay 0.30.
  - H5 is not met: Z1 R² 0.98, and still 0.57 at noise k = 2.
- **Horizontal (Phase 6 setting).** FedAvg − local at 1 FA/h is −1.2 at 4 h (p = 0.07). It is within ±0.6 at 16 h and full.
- **WADI.** M − B1 is +1.6 (p = 0.115), so H1 is not met, as before.
- **RQ7 at m\* = 2.25, seeds 45 and 46.**
  - Detection 0.86 / 0.81 and appropriate response 0.97 / 1.00, so quality is kept.
  - False incidents (38.6 / 44.3 per day) are below B0 (51.2).
  - Human requests (6.9 / 7.2) are above B0 (3.7).
  - Per attack vs B0 at m\* there is no significant difference. Seed 45 loses #19 and gains #34; seed 46 loses #2 and #17. Pooled over 5 seeds:
    - detection 5/3 (B0-only / M-only), p = 0.73;
    - appropriate response 7/3, p = 0.34.

## 8.2 Alarm-on share and the monotone-branch rule

On SWaT both rules choose the same points, so no result is an alarm-merging artefact. FA/h hides one cost: B1 and M-frozen are in alarm 11 % of normal time at "1 FA/h", against 1 % for B0 and 3 % for M/M+inv.

On WADI, B0 reaches 1 FA/h by being in alarm 56 % of the time. On the monotone branch B0 detects 1.4 of 14 and M detects 5.4. The WADI "B0 > M" result is therefore an onset-metric artefact (case study only).

## 8.3 FL ablation (RQ6), Colab T4, seeds 42–46

Configurations (one factor changed from C0 at a time):

| config | change |
|---|---|
| C0 | Phase 6 setting: 25 rounds, patience 4, 1 local epoch |
| C1 | 100 rounds, patience 10 (also checkpoints @25 and @50) |
| C2 | C1 + 3 local epochs |
| C3 | C1 + 5 local epochs |
| C4 | C1 + equal client weights |
| C5 | C1 + FedProx μ = 0.01 |
| L | local 2015-site training only |

**Detection, config − local at 1 FA/h (primary point), detected of 36, pooled McNemar over 5 seeds:**

| config | 4 h | 16 h |
|---|---|---|
| C0 | −1.0 [−3.0, +0.4], p = 0.18 | +0.2 [−0.6, +1.0], p = 1.0 |
| C1 | −1.0 [−3.0, +0.4], p = 0.13 | +0.4 [−0.4, +1.4], p = 0.63 |
| C1@25 | −1.0, p = 0.18 | +0.2, p = 1.0 |
| C1@50 | −0.6, p = 0.38 | +0.2, p = 1.0 |
| C2 (3 local epochs) | +0.0 [−0.6, +0.6], p = 1.0 | −0.2 [−1.2, +0.6], p = 1.0 |
| C3 (5 local epochs) | +0.0 [−0.8, +1.0], p = 1.0 | −0.2 [−1.4, +1.0], p = 1.0 |
| C4 (equal weights) = C\* | −1.0 [−2.6, +0.0], p = 0.13 | −0.6 [−1.6, +0.0], p = 0.25 |
| C5 (FedProx) | −0.4 [−1.2, +0.0], p = 0.69 | −0.4 [−1.4, +0.4], p = 0.73 |
| C\*-fedper (C4 + FedPer) | +0.0 [−1.4, +1.6], p = 1.0 | −0.2 [−1.0, +0.4], p = 1.0 |

Local reaches 28.6 at 4 h and 28.0 at 16 h. At 0.5 FA/h every difference lies between −0.6 and 0. The monotone rule gives the same numbers as the primary rule.

**At 2 FA/h (secondary point) FL is above local:**
- C1 at 4 h: +1.4, p = 0.039.
- C1 at 16 h: +1.8, p = 0.004.
- C2 at 16 h: +1.2, p = 0.031.
- C3 at 4 h: +1.0, p = 0.062; C\*-fedper at 16 h: +1.4, p = 0.065.
- The other configurations: +0.6 to +1.0, not significant.

This gain does not appear at ≤ 1 FA/h. It is not corrected for multiplicity (8 configs × 4 points × 2 levels), so it does not count as a gain.

**Operating statistics (default threshold, mean over seeds):**

| run | window FPR 4 h | zone acc. 4 h | window FPR 16 h | zone acc. 16 h | FL rounds 4 h / 16 h |
|---|---|---|---|---|---|
| local | 0.065 | 0.82 | 0.161 | 0.74 | – |
| C0 | 0.288 | 0.70 | 0.280 | 0.69 | 24 / 24 |
| C1 | 0.258 | 0.70 | 0.267 | 0.73 | 76 / 87 |
| C2 | 0.180 | 0.73 | 0.282 | 0.74 | 69 / 65 |
| C3 | 0.189 | 0.74 | 0.266 | 0.77 | 56 / 70 |
| C4 | 0.218 | 0.75 | 0.236 | 0.72 | 89 / 89 |
| C5 | 0.298 | 0.69 | 0.221 | 0.78 | 97 / 88 |
| C\*-fedper | 0.216 | 0.75 | 0.298 | 0.72 | 90 / 85 |

The global model raises the window FPR on the 2015 site. At 4 h it raises it 3–5×, and it also lowers zone localisation (0.69–0.75 vs 0.82). FedPer restored both in Phase 6 (C0 setting, 25 rounds). On top of C4 it does not: C\*-fedper keeps window FPR 0.22 / 0.30 and zone accuracy 0.75 / 0.72, the same as C4. With equal weights and about 90 rounds the shared layers already fit the 2015 site, so a personal output layer adds nothing. Note that FL rounds and site loss for C1@25/@50 are those of the full C1 run, because the checkpoints share its training log.

**Convergence (C1, mean 2015-site validation loss over 5 seeds):**

| round | 1 | 10 | 25 | 50 | 100 |
|---|---|---|---|---|---|
| 4 h | 0.924 | 0.830 | 0.848 | 0.837 | 0.811 |
| 16 h | 1.225 | 0.861 | 0.673 | 0.479 | 0.274 |

At 4 h the 2015-site loss is flat after about 5 rounds. At 16 h it is still falling at round 100, yet detection at 1 FA/h does not change (C1@25 ≈ C1@50 ≈ C1). A lower reconstruction loss on the 2015 site does not translate into detection.

**C\* selection (`phase8_fl_selection.json`).** The criterion, fixed in DESIGN §10, is the mean 2015-site validation loss at each zone's best federated-validation round. It uses validation data only. C4 (equal weights) has the lowest value at both levels, so C\* = C4:

| level | C0 | C1 | C2 | C3 | C4 | C5 |
|---|---|---|---|---|---|---|
| 4 h | 0.843 | 0.790 | 0.745 | 0.748 | **0.294** | 0.745 |
| 16 h | 0.670 | 0.269 | 0.322 | 0.255 | **0.130** | 0.319 |

That is expected: equal weights give the small 2015 client a third of the update. C\*-fedper reaches 0.140 / 0.139.

**Confirmatory test, C\* vs local at 1 FA/h (pre-registered):**
- 4 h: −1.0 [−2.6, +0.0], McNemar 6/1 (local-only / C\*-only), p = 0.125.
- 16 h: −0.6 [−1.6, +0.0], McNemar 3/0, p = 0.25.
- C\*-fedper: +0.0 at 4 h (4/4, p = 1.0) and −0.2 at 16 h (3/2, p = 1.0).

The configuration with the best 2015-site validation loss is not better than local training. If anything it is slightly worse, and C\*-fedper only brings it back to local.

**Conclusion for RQ6.** The null result is not caused by the round budget, the number of local epochs (1, 3 or 5), client weighting, FedProx or a personal output layer. No configuration beats local training at ≤ 1 FA/h, and all of them cost window FPR at both levels and localisation at 4 h. A lower 2015-site validation loss (C4: 0.13 vs 0.67 for C0 at 16 h) does not turn into detection. This is the same pattern as the C1 convergence curve.

## 8.4 Zone latent d = 16

**Detection at 1 FA/h (5 seeds, d = 16 vs d = 8):**

| variant | d = 16 | d = 8 |
|---|---|---|
| B0 (unchanged) | 29.2 | 29.2 |
| B1 | 20.2 | 20.8 |
| M | 24.6 | 24.8 |
| M+inv | 29.0 | 29.2 |
| M+inv-mean | 29.4 | 29.4 |

At d = 16:
- M − B1 is +4.4, p < 0.001.
- M − B0 is −4.6.
- Localisation M − B1 has a CI lower bound of +0.02.
- So H1 reads exactly as at d = 8. The latent size is not what limits M.

**Embedding inversion (D10), zone mean R², seeds 42–46:**

| noise k | Z1 d16 | Z1 d8 | Z2 d16 | Z2 d8 | Z3 d16 | Z3 d8 |
|---|---|---|---|---|---|---|
| 0 | 0.99 | 0.98 | 0.62 | 0.66 | 0.69 | 0.73 |
| 1 | 0.93 | 0.87 | 0.64 | 0.62 | 0.65 | 0.55 |
| 2 | 0.75 | 0.57 | 0.52 | 0.42 | 0.48 | 0.29 |

H5 is not met at either size. With noise, d = 16 leaks clearly more than d = 8: Z1 0.75 vs 0.57 at k = 2, because more dimensions carry the same per-dimension SNR. Detection with noise at k = 2 loses 1 attack per seed at d = 16 (28–29 detected).

The extra 8 dimensions buy no detection and cost privacy and bandwidth: 131 vs 91 floats/s in operation (8.5, first run). d = 8 stays the right choice.

## 8.5 Communication cost

`comm_cost.md`, final run on 2026-11-09 with 5 seeds, float32, no compression. It is computed on Colab from the Colab FL JSONs, plus the round and epoch counts of the local vertical and Phase 6 result files.

| variant | per day in operation | floats/s | training per run |
|---|---|---|---|
| B0 | 12.4 MB | 36 | 57.9 MB (raw training data, once) |
| B1 / B2 | 3.5 / 5.9 MB | 10 / 17 | 0 |
| M / M+inv | 31.4 / 33.9 MB | 91 / 98 | 1.3 GB (upper bound) |
| M d16 / M d16+inv | 45.3 / 47.7 MB | 131 / 138 | 1.9 GB (upper bound) |
| FedAvg / FedPer C0 | – | – | 30–32 MB (about 24 rounds) |

Horizontal FL costs about 1.33 MB per round, counted over all 5 zones and 3 clients, with download and upload. FedPer keeps the output layer local. Exact per-zone counts from the rounds actually run:

| config | rounds 4 h / 16 h | MB per run 4 h / 16 h |
|---|---|---|
| C0 (FedAvg, Phase 6 CPU + Colab, 10 runs) | 24 / 24 | 32.0 / 32.0 |
| C1 | 76 / 87 | 101.8 / 116.0 |
| C2 | 69 / 65 | 92.0 / 86.5 |
| C3 | 56 / 70 | 75.1 / 93.3 |
| C4 = C\* | 89 / 89 | 118.8 / 118.9 |
| C5 | 97 / 88 | 129.8 / 117.1 |
| C\*-fedper | 90 / 85 | 117.7 / 110.4 |

That is 2.3–4× the C0 traffic, for no detection gain. More local epochs (C2, C3) stop earlier and cost the least of C1–C5, but the local computation per round is 3–5× larger.

## Run log

- C3: seeds 42–45 ran on 2026-11-06. The session stopped when the free GPU quota ran out, and s45 L16 and seed 46 were finished on 2026-11-09.
- `run_phase8_fl.py --select` (C\* = C4 at both levels) and the 10 C\*-fedper jobs ran on 2026-11-09.
- `20_fl_compact.py`, `21_fl_ablation_stats.py` and `19_comm_cost.py` ran on Colab. Their outputs are copied to `results/` and are byte-identical: `phase8_fl_summary.md`, `phase8_fl_selection.json`, `comm_cost.{md,json}`.
- The full per-run JSONs stay on Drive (`FL-WGAN-GP-GRAD-RLv2_colab/results/horizontal_p8*.json`).
