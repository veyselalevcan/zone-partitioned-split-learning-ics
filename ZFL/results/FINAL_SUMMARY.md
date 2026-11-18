# FL-WGAN-GP-GRAD-RLv2: final summary of RQ1–RQ7 and H1–H5 (2026-11-03)

This file collects the answers from the phase reports. It adds no new runs.

All results:
- use 3 seeds (42–44);
- compare variants at equal FA/h (operating curve, persistence k = 6, n = 10);
- take thresholds from validation normal only;
- test per-attack differences with pooled McNemar and give bootstrap CIs.

Sources:
- `G2_assessment.md`, `G3_assessment.md`
- `RQ7_chain.md`
- `RQ4_RQ5_resilience.md`
- `RQ6_horizontal.md`, `Phase6b_extra.md`
- `WADI_case_study.md`

**Phase 8 addendum (2026-11-05, completed 2026-11-09).** Phase 8 is a sensitivity study, and its report is `Phase8_ablation.md`. The numbers below stay the 3-seed primary results. With 5 seeds (42–46) every conclusion holds:
- **H1:** M − B1 is +4.0 (pooled p < 0.001; attack-level permutation p = 0.002, Holm 0.006); M − B0 is −4.4; M+inv − B0 is +0.0 (p = 1.0); localisation M − B1 is +0.10.
- **H3–H5:** H3 holds in 20 of 25 cases; H4 gives 0.55 / 0.30; H5 gives Z1 R² 0.98.
- **RQ7 at m\*:** no significant per-attack difference over 5 seeds.
- **RQ6:** no FL configuration beats local at ≤ 1 FA/h. The configurations tested are 100 rounds, 3 or 5 local epochs, equal client weights, FedProx and FedPer.
  - The pre-registered confirmatory test uses C\* = C4 (equal weights), chosen on 2015-site validation loss only. C\* vs local at 1 FA/h is −1.0 (p = 0.125) at 4 h and −0.6 (p = 0.25) at 16 h (pooled McNemar). The attack-level permutation test used in the paper gives p = 0.50 at both levels (Holm 1.0); see `attack_level_stats.md`.
  - C\*-fedper vs local is +0.0 / −0.2 (p = 1.0, pooled and attack-level).
  - Every FL run costs 2.3–4× the C0 traffic (75–130 MB per run).
- **Zone latent d = 16:** detection does not change and leakage is larger.
- **Alarm merging:** it does not affect any SWaT result, but WADI's B0 > M is an artefact of it.

## Hypotheses

| | Criterion (DESIGN §5.5, fixed before results) | SWaT 2015 | WADI A1 (case study) |
|---|---|---|---|
| H1 (reframed) | M − B1 ≥ +3 at 1 FA/h, p < 0.05 | met: +4.7, p < 0.001 | not met: +2.3, p = 0.09; post-hoc monotone branch −0.7 |
| | M ≥ B0 − 1 at 1 FA/h | M: not met (−5.0). M+inv: met (−0.3) | M: not met under the fixed rule (−5.0, alarm-merging artefact). Post-hoc: M > B0 (+3.7, p = 0.013) |
| | localisation M − B1 > 0 | met: +0.12 [+0.01, +0.22] | not met: 0.63 vs 0.86 |
| G3 | M ≥ B0 − 1 at equal FA/h | M+inv passes and was chosen for Phases 4–5 | – (no invariants on WADI) |
| H2 | localisation M > central K1 | not met: −0.04, CI spans 0 | not met |
| H3 | graceful degradation with one zone offline | met in 12 of 15 zone×seed cases; each of the 3 exceptions loses 1 attack more than the bound | – |
| H4 | falsified zone ranked first by c_z in ≥ 0.70 of cases | not met: 0.56 spoofing, 0.31 replay | – |
| H5 | embedding inversion R² ≤ 0.5 in every zone | not met: Z1 R² 0.98, still 0.57 with noise k = 2 | – |

## Research questions

**RQ1 (vertical, cross-stage detection):** Partly.
- On SWaT the split-learning model M alone stays 5 attacks below the central K1 at 1 FA/h.
- M with the 4 explicit conduit invariants (M+inv) matches it (−0.3, p = 1.0) without sending raw tags across zones.
- On cross-zone attacks M is within 0.3 of B0. The remaining gap is on intra-zone attacks.
- On WADI the result depends on how the operating point is chosen, so it counts only as a hint.

**RQ2 (zone-local only):** B1 loses about 10 of 36 attacks at 1 FA/h on SWaT.
- The loss comes from drift false alarms in small zone models (analyser drift in Z4/Z2), and it hits intra-zone attacks relatively more (about 40 %) than cross-zone ones (about 17 %).
- SWaT shows no specific cross-zone blindness.
- Split learning recovers about half of this loss (M − B1 +4.7).
- Frozen zone encoders (Decoupled VFL) recover none of it.

**RQ3 (localisation):** Zone scores do not beat the central K1 on SWaT (0.74 vs 0.80).
- M does beat zone-local B1 on SWaT (+0.12).
- On WADI fusion lowers localisation.

**RQ4 (resilience):**
- Dropout of one zone is mostly graceful: 1–6 attacks lost, mostly within the attacks whose evidence is only in that zone.
- A lying zone is not reliably exposed by c_z, which tends to point to the downstream zone where the effect appears.
- Replay does not hide attacks, because the explicit mass-balance invariants catch it.

**RQ5 (privacy inside a plant):** The zone embeddings leak the zone signals (Z1 R² 0.98).
- Within one plant the claim is therefore segmentation and resilience in the IEC 62443 zone/conduit sense, not data privacy.

**RQ6 (horizontal, cross-plant):** No.
- Per-zone FedAvg with the later SWaT campaigns A10 (Dec 2023) and A11 (Feb 2026) (corrected 2026-11-11; earlier text said "SWaT 2019") gives no detection gain at equal FA/h for 4 h, 16 h or a full week of local data, and it lowers zone localisation.
- FedPer (personal output layer) also gives no detection gain. At 4 h it restores window FPR (0.29 → 0.08) and localisation.
- Little data is not the bottleneck on SWaT: 4 h of normal data are enough.
- A12 / CISS 2019 is not discriminative because of day drift.

**RQ7 (end-to-end GRAD-RL chain):**
- At the matched K1 operating point the chain on M+inv keeps the v2.1 response quality: detection 30–32 of 36, appropriate response 0.97–1.00, no significant per-attack difference.
- It answers faster (5–8 s vs 43 s).
- Operator burden is mixed: fewer false incidents, more human requests (all seeds), more disruptive actions (2 of 3 seeds).
- At the default threshold operator burden is not kept.

## What the thesis can claim
1. Zone-partitioned detection with split learning plus explicit conduit invariants reaches central-model detection at equal FA/h on SWaT and feeds the full GRAD-RL chain without loss of response quality.
2. The benefit inside a plant is segmentation and graceful degradation, not privacy. The embeddings must be treated as sensitive.
3. Cross-plant FedAvg and FedPer bring no detection gain on SWaT. The amount of data is not the bottleneck. The likely cause is the different operating points of the sites; no experiment tests this directly.
4. The negative results are fixed against protocols written before the runs: H2, H4, H5, RQ6, and H1 on WADI.

## Reporting decisions (2026-11-10, after all runs)
These change wording only. No protocol and no number changes.
1. **H1 is reported as partly met.** The criteria of DESIGN §5.5 were fixed for pure M. M meets two of three (M − B1 and localisation) and misses B0 parity (−4.4 over 5 seeds). Only M+inv reaches B0 parity (+0.0, p = 1.0), and M+inv was chosen at G3 after the M results were seen. H1 is not rewritten for M+inv.
2. **FA/h stays primary; `on_share` is a mandatory companion.** The alarm-on share was added after the results, so it is not promoted to primary. It is reported next to FA/h in every table. On SWaT both rules choose the same points. The thesis recommends it as a co-primary metric for future protocols.
3. **Horizontal FL is not rerun.** A new confirmatory test needs unseen attacks and another plant with a compatible zone structure. The uncorrected gain at 2 FA/h (C1, 16 h: +1.8, p = 0.004, 64 comparisons) is a lead for future work, not a result.

## Clock-skew sensitivity (DESIGN §12, run 2026-11-10, secondary)
Saved models, each zone delayed by 0–L s, 5 seeds; full table in `clock_skew_summary.md`.
- The effects are small. At 1 FA/h, M+inv loses 0.4 attacks (L = 2 s) and 0.6 attacks (L = 10 s) against its own synchronised run. M loses 1.2 at 10 s (CI −2.4 to −0.2, perm p = 0.11). B0, B1 and B2 change by 0.2 or less at 1 FA/h.
- **Non-inferiority of M+inv vs B0 under skew is not shown** by the §12 rule. At L = 2 s, the difference is −0.4 and the CI low is −1.0, exactly on the margin, so the strict rule (> −1) fails. At L = 10 s, the difference is −0.8 and the CI low is −1.8.
- M − B1 holds under skew: +4.0 (perm p = 0.002) at 2 s and +2.8 (p = 0.057) at 10 s, at 1 FA/h.
- Reading: the cross-zone parts (conduit fusion, cross-zone invariants) are the parts that skew can hurt. Zone-local detectors cannot be hurt, by construction. A deployment needs zone clocks synchronised to about 2 s or better to keep B0 parity.

## eTaPR (DESIGN §13.1, run 2026-11-11, post-hoc, secondary)
Saved models and stored operating points (`at_x.m`), 5 seeds (42–46), θp = 0.5, θr = 0.1, δ = 0; all windows of the 36 scored attacks plus the test normal windows. Script `26_etapr.py`, full table in `etapr_summary.md`.
- At 1 FA/h, eTaF1: B0 (Central) 0.607, B1 (Zone-Local) 0.383, B2 (Zone-Local+Inv) 0.479, M (Split-Fusion) 0.524, **M+inv (Split-Fusion+Inv) 0.622 (highest)**, M-frozen 0.383. M+inv also has the highest eTaR (0.682).
- M − B1 and M+inv − B2 are both about +0.14 eTaF1 at 1 FA/h, positive in all 5 seeds and at all 3 operating points (0.5, 1, 2 FA/h).
- M+inv − B0 is +0.015 at 1 FA/h (3 of 5 seeds positive): parity, not superiority.
- B1 has low eTaP (0.34 at 1 FA/h): its alarms are long and mostly wrong. This supports reporting `on_share` / eTaP next to FA/h.

## Chain actions by type (DESIGN §13.2, run 2026-11-11, post-hoc, secondary)
B0 decisions from GRAD-RL v2.1 `live` (matches `live_analysis_v2.1.json`); M+inv chain at m\*, seeds 42–46. Script `27_chain_actions.py`, full table in `chain_actions.md`. Normal operation covers 4.04 days.
- Neither chain shuts down or isolates a network on its own. Every EMERGENCY_SHUTDOWN goes through the human gate, in normal operation and in attack windows.
- Autonomous disruptive actions per normal day: B0 78.9, M+inv 78.1, all BLOCK_SOURCE + RESTORE_PLC_STATE (reversible).
- Gated disruptive requests per normal day: 3.0 → 5.9.
- All disruptive actions per normal day: B0 81.9, M+inv 84.0 (per seed 56.7–123.2). False incidents per day: 51.2 → 43.1.

## Encoder-family robustness: Transformer AE (DESIGN §14, run 2026-11-11/12, post-hoc, secondary)
Same partitioning, fusion objective, thresholds and evaluation; the LSTM-AE of every model replaced by a 1-layer Transformer AE (sizes fixed in §14.1), seeds 42–46, local CPU. No fallback lr was needed. Scripts `28_transformer.py`, `29_transformer_stats.py`, `26_etapr.py --family T`; tables in `transformer_summary.md`, `etapr_T_summary.md`.
- Detected at 1 FA/h (mean): Central-T 30.2, Zone-Local-T 24.2, Zone-Local+Inv-T 28.2, Split-Fusion-T 28.2, Split-Fusion+Inv-T 29.6.
- **Fusion gain replicates** (§14.4 rule): M-T − B1-T = +4.0 [+1.2, +7.2] at 1 FA/h, attack-level permutation p = 0.020 (majority McNemar 0/7, p = 0.016). Also +4.8 (p = 0.010) at 0.5 FA/h; +0.2 at 2 FA/h, as with the LSTM.
- **Non-inferiority does not replicate** (§14.4 rule): M+inv-T − B0-T = −0.6 [−2.8, +1.8] at 1 FA/h; the CI low is below −1. The point estimate is small and the test is not significant (p = 0.75), so this is "not shown", not "inferior". Central-T is about 1 attack stronger than the LSTM central detector.
- eTaF1 at 1 FA/h: Central-T 0.625, Zone-Local-T 0.411, Zone-Local+Inv-T 0.531, Split-Fusion-T 0.526, **Split-Fusion+Inv-T 0.653 (highest)**. M-T − B1-T +0.115 and M+inv-T − B2-T +0.123, positive in 5/5 seeds at all three operating points; M+inv-T − B0-T +0.028 (4/5 seeds).
- Across family (descriptive only): the Transformer variants detect as many or more attacks than their LSTM counterparts at 1 FA/h; Zone-Local varies most across seeds (21–30).
- Communication: operation unchanged; split-learning training 1150 MB per run (LSTM 1267 MB).
- Reading for the paper: the fusion gain is not specific to the LSTM-AE; parity with the central detector is shown for the LSTM-AE only.

## Partition ablation and second plant HAI 20.07 (DESIGN §15, run 2026-11-17/18, post-hoc, secondary)
Scripts `30_hai.py`, `31_partition.py`, `32_hai_partition_stats.py`, `33_hai_extra.py`; tables in `partition_summary.md`, `hai_summary.md`, `hai_extra_summary.md`. Seeds 42–46, local CPU, learned scores only (no invariants).
- **Partition (SWaT, §15.B3 rule): the zone partition matters.** Fusion gain at 1 FA/h: stage zones +5.0 (p = 0.0005), random groups of the same sizes +0.5 on average (p = 0.63; per partition −2.2 to +2.2). Contrast +4.48 [+1.84, +7.36], p = 0.0026. Zone-Local alone is not hurt by random groups at 1 FA/h (−0.16). At 2 FA/h the contrast vanishes (+0.6, p = 0.53). The monotone rule changes 2 of 180 points.
- **HAI, pre-registered rule (§15.A7): fusion gain does not replicate** (H-M − H-B1 +2.0, p = 0.25); gradients not shown (H-M − H-Mfrozen +1.4, p = 0.50). The H-M point is degenerate: m = 0.5 and on_share 1.000 in all seeds (alarm merging, eTaF1 0).
- **HAI, monotone rule (§15.D addendum, secondary):** detected at 1 FA/h Central 29.2, Zone-Local 35.8, Split-Fusion 35.4, Frozen-Fusion 36.6; on_share 0.08 / 0.29 / 0.08 / 0.33. H-M − H-B1 −0.4 (p = 0.63); H-M − H-B0 +6.2 [+2.2, +10.8] (p = 0.009). eTaF1 at 1 FA/h 0.577 / 0.470 / **0.628** / 0.403 (H-M > H-B1 in 4/5 seeds, > H-Mfrozen in 5/5); at 2 FA/h Central is highest (0.507 vs 0.459).
- Localisation against the target processes (default threshold): Zone-Local 1.00, Frozen-Fusion 0.97, Central 0.89, Split-Fusion 0.83.
- Zone outage (H-M, monotone, 1 FA/h): lost 3.0 boiler, 6.2 turbine, 3.8 water treatment, 0 simulator; 16 of 21 zone–attack pairs lost target the offline process; loss exceeds the evidence-only-in-zone count for boiler and water treatment.
- Inversion R² (clipped at 0, k = 0): boiler 0.51, turbine 0.24, water treatment 1.00, simulator 0.79; with 10 % of the attacker data almost unchanged.
- Reading for the paper: on HAI zone-local models do not lose against Central, so there is no gap to close; the fusion matches them with less alarm time. The SWaT fusion gain needs the stage partition.

## Common limits
1. There is one main dataset (SWaT 2015, 36 attacks). WADI has 14 attacks with no invariants and no target list. HAI 20.07 (38 attacks) is a secondary check without invariants.
2. FA/h counts alarm onsets, so merged alarms can hide near-permanent alarming (Phase 6b, WADI). The alarm-on share was added after the results.
3. No adaptive attacker was tested (D9). The inversion attack uses one MLP size (D10).
4. Everything ran on CPU on one 8 GB machine, with a training stride of 5 on SWaT and 10 on WADI.
