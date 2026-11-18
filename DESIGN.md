# DESIGN — FL-WGAN-GP-GRAD-RLv2 (Phase 1)

Status: G1 APPROVED by the user on 2026-10-30 (all four open questions in §8 accepted). Phase 2 started.
G2 decided by the user on 2026-10-30: option A (H1 reframed, §5.5); evidence in `ZFL/results/G2_assessment.md`.
G3 decided by the user on 2026-10-30: option A, **M+inv (max aggregation) is the vertical design for Phase 4**; H1 for pure M partly met (vs B1 yes, M ≥ B0 − 1 no); evidence in `ZFL/results/G3_assessment.md`.
Reporting decisions by the user on 2026-11-10, after all runs (no protocol change, no new runs):
(1) H1 stays as written in §5.5 for pure M and is reported as partly met (2 of 3 criteria); the B0 parity
criterion is met only by M+inv, the design chosen at G3 after the M results were seen. H1 is not rewritten for M+inv.
(2) FA/h stays the primary operating-point metric. `on_share` was added after the results, so it is not
promoted to primary; it is reported next to FA/h in every results table.
(3) Horizontal FL is not rerun in this thesis. Other plants and personalised FL beyond FedPer are future work;
the "different operating points" explanation of the RQ6 null is a likely cause, not a tested one.
Inputs: PLAN.md (§3–§7), DATA_INVENTORY.md (G0 approved, section F), GRAD-RL v2.1 and FL-WGANGP in
`../FL-WGAN-GP-GRAD-RL` (read only).

Every decision below gives the choice, the main alternative and the reason. Items marked **(G1)** are
the ones the user should check explicitly.

## 0. What is reused unchanged from v2.1

| Part | Reused as is | Why it matters here |
|---|---|---|
| Data split | `configs/swat.yaml`: skip first 21 600 rows, 85/15 normal train/val, attack pattern [train, train, val, train, test] per technique, 900 s post-attack grace, recalibration window 30 Dec 02:10–08:10 | B0 numbers stay comparable |
| Window | 20 s at 1 Hz, train stride 5 | same detection granularity |
| Scaler | median/span with floor 0.05 of span, clip 25 | constant tags cannot dominate |
| Excluded tags | AIT201 (K1), AIT201 + P201 (K2) | regime change on 30 Dec |
| Threshold | q 0.999 × 1.10 on validation normal, persistence k = 6 of n = 10 | same FA behaviour |
| Maintenance | fine-tune on the 6 h recalibration window, excluded from evaluation | v1 showed it is required |
| K3, rules, gate, incident manager | unchanged, fed with L3 outputs | RQ7 compares like with like |
| Invariants | the 9 in `knowledge/swat/invariants.yaml` | split by zone in D4 |

The B0 reference numbers are the v1 maintained results (central: 31.3 ± 0.5 detected at default
threshold, 29.0 / 30.0 / 31.0 at 0.5 / 1 / 2 FA/h, K1 location 0.73; GRAD-RL v2 maintained 31 detected,
2.14 FA/h). B0 is re-run with the v2 code base so all variants share one evaluation script.

## D1. Zone partition **(G1)**

Choice: **5 zones**: Z1 = P1 (5 tags), Z2 = P2 (11), Z3 = P3 (9), Z4 = P4 (9), Z56 = P5 + P6 (13 + 4).

- Alternative A: 6 zones (one per PLC). P6 has 4 tags (FIT601, P601–P603), mostly constant in the
  normal week; after constant-tag removal it would be an almost empty client (R2).
- Alternative B: 3 zones (pre-treatment P1–P2, UF P3–P4, RO P5–P6). Too coarse: 5 of 9 invariants
  would become intra-zone and the vertical question (RQ1/RQ2) would mostly disappear.
- Reason for P5 + P6: P6 is the backwash/permeate stage fed by P5; 2015 attacks on P6 (#23 P602)
  are cross-stage anyway. In IEC 62443 terms both sit in the RO/permeate zone.
- Sensitivity run (one seed): 6 zones, to show the choice does not drive the result.

After exclusions (AIT201 and constant tags per zone, decided on train data only) the zone sizes are
recorded in the Phase-2 log.

## D2. Zone encoder, embedding, what crosses the conduit

Choice:
- Encoder per zone: LSTM, hidden 32, input = own zone tags (scaled), window 20 s. Embedding
  `h_z` = last hidden state projected to **d = 8**.
- Local detector per zone: the zone's own LSTM-AE (same architecture as K1, hidden 32, latent 8)
  → local score `s_z` (normalised error / zone threshold) and local culprit tags.
- Conduit message every second, per zone: `h_z` (8 floats), `s_z` (1), local alarm bit, intra-zone
  invariant flags, and the minimal derived quantities of D4. ≈ 12–15 floats/s/zone ≈ 60 B/s/zone.
- XAI tag ranking is sent only on demand (when L3 raises an incident), not continuously.

Alternatives: (a) send raw tags (= central, B0); (b) larger d (16/32). Reason for d = 8: small
enough to limit leakage (H5) and bandwidth, large enough for a 5–13-tag zone; d = 16 is run as
sensitivity. Encoder type alternatives (TCN, 1-D CNN) are not explored: v1 K1 is an LSTM-AE and
keeping the cell type isolates the effect of partitioning.

## D3. Training objective without labels **(G1)**

Choice: **(a) masked-zone prediction, split learning with gradients back to the zones.**

L3 fusion model `F`: for each zone z, predict `h_z(t)` and the zone's scaled tag vector at the last
step from the other zones' embeddings `{h_k : k ≠ z}`. Loss = Σ_z reconstruction error of zone z's
tags from the others (+ each zone's own AE loss). Random zone masking during training (D8).
Per-zone **inconsistency score** `c_z` = normalised error of predicting zone z from the others; it is
the vertical model's cross-zone evidence.

- Alternative (b) joint reconstruction of all zones from all embeddings: simpler, but each zone can
  reconstruct itself from its own embedding, so cross-zone dependence is not forced.
- Alternative (c) contrastive alignment (zones of the same time window as positives): attractive but
  less stable, needs negatives and more tuning; kept as future work.
- Alternative: frozen local encoders (no gradients to zones). Run as an ablation (M-frozen): it is
  operationally simpler (zones never receive anything) and tells whether split learning is needed.

Training is simulated in one process (no networking); communication is counted (bytes/round).
Literature to check in the first week of Phase 2 (R4): unsupervised/self-supervised VFL
(e.g. VFL with split autoencoders, FedOnce/"one-shot" VFL, masked-modality prediction in
multimodal anomaly detection). The check can change D3 only before any test-set evaluation.

## D4. Cross-stage invariants **(G1)**

Choice: **both** learned (D3) **and** explicit invariants, assigned by zone:

| Invariant | Zones | Placement | Quantity sent across the conduit |
|---|---|---|---|
| ACT_MV101_FIT101, LOGIC_MV101 | Z1 | local | – |
| ACT_MV201_FIT201 | Z2 | local | – |
| ACT_P3_FIT301 | Z3 | local | – |
| ACT_P1_FIT201 | Z1 actuators, Z2 flow | L3 | P101/P102 state (Z1), FIT201 (Z2) |
| BAL_T101 | Z1 level, Z1 in, Z2 out | L3 | FIT201 (Z2) |
| BAL_T301 | Z3 level/out, Z2 in | L3 | FIT201 (Z2) |
| BAL_T401 | Z4 level/out, Z3 in | L3 | FIT301 (Z3) |
| LOGIC_P101 | Z1 actuator, Z3 level | L3 | LIT301 (Z3) |

BAL_T101 uses FIT201 (Z2) as outflow, so it is cross-zone.

Result: 4 local invariants, 5 at L3. The explicit messages are 4 signals (P101/P102 state, FIT201,
FIT301, LIT301), i.e. a minimal, documented data flow that a plant engineer can audit (IEC 62443
conduit). This is baseline B2; M± invariants tests whether the learned path makes them redundant (R3).

## D5. Threshold calibration

- Zone thresholds: each zone calibrates `s_z` on its own validation normal (v2 rule).
- L3 thresholds: plant score `S = max(max_z s_z, max_z c_z)` with each term divided by its own
  validation quantile; calibrated at L3 from **sufficient statistics** sent by the zones
  (score histograms on validation normal, as in v1 FL-WGANGP), never from raw data.
- Operating curve: thresholds moved to 0.5 / 1 / 2 FA/h, measured on attack-period normal operation
  (96.9 h, as in v2). Default threshold = validation rule, reported separately.
- Alternative: learned fusion (logistic regression on validation) → rejected, it needs attack labels
  or tuning on test.

## D6. Maintenance / drift

Same procedure as v2/v1: after the confirmed regime change, fine-tune every zone model and F for
5 epochs on the 6 h recalibration window; recalibrate thresholds from the same window's statistics.
Zones that are not affected by the regime (all but Z2, where P201/AIT201 change) may skip the update;
reported as an option, default = all zones updated (simpler, same as B0).

## D7. GRAD-RL chain at L3 **(G1)**

Choice: **keep the K4 observation layout; no PPO retraining unless the input distribution shifts.**

The PPO observation is `[a_bar, alarm, K2 probs, risk/10, hazard, hazard≥0.85, tracked flags,
alerted, t/max]` — it never sees tags. M provides the same quantities:
- K1 ratio/alarm → plant score S and its alarm (D5).
- Localisation → zone with the highest `s_z` or `c_z`, then the culprit tag inside that zone from the
  zone's own XAI (sent on demand).
- K2-local features: invariant counts (local + L3), actuator share and top culprits from zone XAI,
  off-mode actuators (zone bit-vectors), sensor deviation at the asset → all computable at L3 from
  conduit messages + on-demand XAI. K2-local is retrained on M-based features (LOAO, as in v2).
- K3/rules/gate/incident manager: unchanged.
- Hazard index uses LIT101/301/401, which are sent in clear (LIT301 already crosses for D4; LIT101 and
  LIT401 are added to the hazard message: 2 more floats). **(G1: acceptable as safety telemetry?)**

Check before RQ7: compare the distribution of the PPO inputs (a_bar, K2 probs, risk) under B0 and M
on train episodes (KS test). If they differ materially, retrain PPO with 3 seeds and report both.

## D8. Resilience: zone dropout

- Training: each zone is masked with p = 0.15 per batch (embedding replaced by a learned "missing"
  token); F learns to predict from the remaining zones.
- Test (RQ4a): for each zone, re-run the test with that zone offline (no embedding, no invariants that
  need it). Report detection at 1 FA/h, per attack, versus full M. H3: graceful = loss ≤ number of
  attacks whose only evidence is in the missing zone.

## D9. Falsified zone (H4)

Threat model: one zone is compromised; the attacker controls that zone's outgoing message (embedding,
score, flags) but not the physics in the other zones. First case uses dataset attacks only: sensor
spoofing attacks in 2015 already make one zone report falsified values. Second case: replay attack on
the conduit (the zone replays its own normal-period embeddings during an attack in that zone).
Measure: does `c_z` of the falsified zone rise (other zones disagree)? Metric: detection of the
replayed-zone attacks at 1 FA/h, and the zone ranked first by `c_z`. No new attack recipes are
written into the knowledge base (PLAN rule 5).

## D10. Leakage of the embeddings (H5)

Attacker at L3 trains an inversion model (MLP, 2 hidden layers) from `h_z` to zone z's raw tags,
with access to a fraction of normal data (worst case 100 %, realistic 10 %). Metric: R² per tag and
mean over the zone on test normal + attack windows. Option: Gaussian noise on `h_z` (σ chosen so mean
R² ≤ 0.5) and the detection cost at 1 FA/h. Report honestly if R² is high: then the claim inside a
plant is segmentation/resilience, not privacy (R8).

## D11. Horizontal level (Phase 6)

Sites: SWaT 2015 (A1), A10 (105 h normal), A11 (16 h normal); July 2019 optional.
Per-zone FedAvg across sites: Z1 with Z1, … (tag map E3, 51 tags present everywhere; extra 2019+
tags ignored). Personalised parts: zone scaler and threshold per site; optional site-specific
output layer (FedPer) if FedAvg underperforms local.
Evaluation: attacks of 2015 test (36), plus A12 (attacks visible in the data, see below) and
CISS 2019 physical attacks, each scored at the site's own calibrated threshold.
WADI: separate vertical case study only (3 zones), no cross-plant FedAvg (R11).

**WADI case study protocol (fixed 2026-11-03, before any WADI detector exists).**
- Data (`zfl/wadi.py`): local WADI A1 files (= iTrust 2019 release, inventory A3). Time = first date
  + (Row − 1) s (Excel lost the hours); first 6 h of normal skipped; normal 85 % train / 15 % val,
  chronological; attack file = test; attacks = the 14 contiguous label segments (ids in time order);
  normal rows ≤ 900 s after an attack = grace, not scored; no recalibration window (no D6).
- Tags: stage tags 1_ / 2_ (+2A_, 2B_) / 3_ that vary in normal, without the FQ totalisers
  (cumulative counters): 85 tags. Zones W1 = stage 1 (12), W2 = stage 2 (66), W3 = stage 3 (7).
- Labels (`scripts/15_wadi_labels.py`, before any detector): §5.2 measured-impact rule with ranges from
  train normal, AIT* excluded as on SWaT; impact zones per attack; cross-zone = impact in ≥ 2 zones.
  No target list is on disk (attack_description.xlsx is only on the iTrust drive), so localisation
  is scored against the measured impact zones (correct if the alarm zone is one of them).
- Variants (`scripts/16_wadi_vertical.py`, seeds 42–44): **B0** central K1 (GRAD-RL v2 settings),
  **B1** zone LSTM-AEs (32/8), **M** vertical model (zone AEs + fusion F, as Phase 3), each with the
  max aggregation and M/B1 also with tag-mean (§5.5). Training stride 10 instead of 5 (85 tags vs 51:
  memory on the 8 GB CPU machine, R13); all other K1 / zone_k1 / vertical settings as SWaT. No invariants (no WADI knowledge base; writing
  one is out of scope), so B2 / M+inv and the GRAD-RL chain are not run.
- Metrics and tests as Phase 3 (05_vertical_stats rules): detection of 14 attacks at 0.5 / 1 / 2 FA/h
  and default threshold, FA/h, window FPR, zone localisation; M vs B1 and M vs B0 with pooled McNemar
  and bootstrap CI; the H1 (reframed) criteria are reported descriptively (14 attacks, low power);
  per-attack table for cross-zone attacks (H1-cross).
Gate G4: before Phase 6, check that a model calibrated on A10/A11 normal does not flag > 5 % of the
other site's normal windows (fixes R10, which came from the 2 h July-2019 normal period).

**G4 outcome (2026-11-02, user decision: option A).** `ZFL/results/R10_G4_check.md`: R10 came from
the short normal period (a 1.8 h A10 model flags 100 % of later A10 normal); the tag map is correct.
With per-site scaler and threshold, A11 → A10 flags 0.0 %, A10 → A11 15.1 %, while the same-site rate
16 h / one day later is 16–57 % (analyser and RO drift, Z4/Z56). The 5 % rule is replaced by
"cross-site ≤ same-site" (met); Phase 6 proceeds with D11 as designed (per-site scaler, threshold and
D6 maintenance) and compares variants at equal FA/h only.

**Phase 6 protocol (fixed 2026-11-02, before any horizontal run).**
- Model: zone LSTM-AEs (B1 architecture), plant ratio = max over zones (D5), detection with all 9
  invariants (B2 rule); invariants fitted on the 2015 site's own training data of each level.
- RQ6 "plant with little data": the 2015 site keeps only the first L hours of its normal week,
  L ∈ {full (= B1/B2 split), 16 h (A11 size), 4 h}; for 16 h / 4 h the last 15 % of the L hours is
  its validation data (v1 client rule). Recalibration window (30 Dec, D6) and test period unchanged.
- Variants per level: **local** (2015 site alone) and **FedAvg** (2015 site + A10 + A11, per zone,
  weights = training windows, 1 local epoch per round, ≤ 25 rounds, early stop on the federated
  validation loss with patience 4, gradient clipping 1.5, as v1). Each site uses its own scaler;
  after federation the 2015 site runs the same local maintenance and calibration as B1 (D6, D5).
- Metrics: detection of the 36 2015 attacks at 0.5 / 1 / 2 FA/h and at the default threshold,
  default FA/h, zone localisation; seeds 42–44; FedAvg vs local per level with pooled McNemar and
  bootstrap CI (05_vertical_stats rules). No success threshold is set for RQ6; effect sizes reported.
- A12 and CISS 2019 attack sets: Phase 6b, after their visible-attack labels (§6) are built.

**FedPer protocol (fixed 2026-11-03, before any FedPer run).** Trigger met: FedAvg underperforms
local (RQ6: full week −3.3 attacks at 2 FA/h, p = 0.006; zone localisation 0.81–0.82 → 0.67–0.69).
Variant **fedper** per level, otherwise exactly the Phase 6 FedAvg run (same sites, weights, rounds,
patience, clipping, seeds 42–44, then the same local maintenance D6 and calibration D5). Personal
part = the output layer of each zone LSTM-AE (`out`, hidden → zone tags; FedPer, Arivazhagan et al.
2019); encoder LSTM, latent layer and decoder LSTM are averaged. Every site's head starts from the
same initial weights, is trained only locally and never leaves the site; validation loss per site
uses its own head; the 2015 model after federation = shared layers + 2015 head. Metrics and tests as
Phase 6: fedper vs local per level (primary), fedper vs FedAvg (secondary), pooled McNemar and
bootstrap CI, no success threshold. Not rerun on A12/CISS (Phase 6b not discriminative).

**Phase 6b protocol (fixed 2026-11-03, before any 6b result).** Labels: `scripts/13_extra_labels.py`
→ `labels/extra_attacks.csv` (A12: 11 listed windows; CISS 2019: no per-row labels exist, the
"no attack" xlsx equals the day files, so windows = successful AL entries naming a process tag, end
= matching AR or +5 min, merged per day; IT-only entries left out). Normal rows: ≥ 30 min from every
listed entry/window, start-up hour skipped (A12 2.5 h, CISS 7.4 h). Visible = §5.2 rule with ranges
from the campaign's own normal rows. Evaluation `scripts/14_extra_eval.py`: per site local vs FedAvg
(site + A10 + A11), site scaler, invariants and threshold from the site's own normal (85/15), default
threshold only (D11); A12 holds out the last 15 % of its normal as test normal; CISS uses 2 folds by
days (27+28 ↔ 29+30 Aug). Seeds 42–44. Detection of visible attacks and FA/h; descriptive (small n).

## 5. Experimental protocol (frozen at G1)

### 5.1 Variants

| Id | Description |
|---|---|
| B0 | central K1 + 9 invariants (v2 maintained, re-run) |
| B1 | local-only: 5 zone AEs, plant score = max_z s_z, only the 4 local invariants |
| B2 | B1 + the 5 cross-zone invariants with the 4 explicit signals (D4) |
| M | vertical FL: zone encoders + F (masked-zone prediction), S = max(s_z, c_z), no explicit cross-zone invariants |
| M+inv | M + the 5 cross-zone invariants |
| M-frozen | M with frozen zone encoders (D3 ablation) |

### 5.2 Cross-stage labels (fixed before any detector result)

Two labels per 2015 attack, both written to `labels/cross_stage_2015.csv` in Phase 2 week 1, before
B1 is run:

1. **Documented**: cross-stage = targets in > 1 stage **or** the stated intent names an asset of another
   stage (tags such as P-501/T-401 or "Tank 301").
2. **Measured impact**: a zone has impact if at least one of its tags leaves the train-normal
   [q0.1, q99.9] range (continuous tags) or takes a state never seen in train normal (actuators) for
   ≥ 30 s during the attack or 300 s after it; tags already outside in the 300 s before are ignored;
   AIT201/P201 (regime) and all analysers AIT* (slow drift) excluded. Cross-zone if impact is seen
   outside the target zones or in ≥ 2 zones. Uses no detector output.

**Frozen result (2026-10-30, `labels/cross_stage_2015.csv/.json`, script `ZFL/scripts/00_cross_stage_labels.py`):**

| Label | Cross-zone attacks among the 36 scored | Ids |
|---|---|---|
| documented | 11 (train 6, val 2, test 3) | 8, 10, 11, 22, 23, 26, 27, 28, 30, 38, 39 |
| measured | 11 (train 5, val 4, test 2) | 6, 8, 10, 17, 23, 28, 35, 36, 37, 39, 40 |
| either | 17 | union of both |

Agreement documented vs measured: 24/36 (both 5, only documented 6, only measured 6).
K1 never sees attacks, so all 36 are detection test cases; the train/val/test split matters only for
K2/K4. Rule history (no detector existed at any point): rule 0 included the analysers; AIT502 alone
marked 6 attacks (incl. P1 level attacks) as Z56-affected → drift, not impact → excluded (rule 0 kept as
`cross_stage_2015_rule0.*`). The first version also required ≥ 2 affected zones, which contradicted
PLAN §5 ("impact on other stages"); corrected to "outside the target zones or ≥ 2 zones". #8 (DPIT301,
intent names a stage-4 asset) is documented cross-stage, so the documented count is 11, not the 10
written in the G1 draft.

Primary analysis uses label 1 (documented); label 2 is secondary. Both are reported.

### 5.3 Metrics

- Detection at default threshold and at 0.5 / 1 / 2 FA/h (operating curve), split intra- vs cross-zone.
- MTTD (median delay from labelled start).
- Localisation: correct zone (zone of the first-listed target) for detected attacks; K1 central
  location accuracy is the reference (0.68–0.80 in v1).
- Conduit bytes/s per zone; per-row latency at L3 (p50/p99).
- End-to-end (RQ7): the v2.1 live-test metrics (appropriate response, disruptive actions/day,
  approvals/day, response delay, latency).

### 5.4 Statistics

- 3 seeds (42–44) for every learned variant; 5 if the difference to B0 is within 1 attack.
- Paired per-attack comparisons: McNemar exact per seed and pooled over seeds (stratified by seed).
- Bootstrap 95 % CI over attacks (10 000 resamples) for detection and localisation.
- Effect sizes: difference in detected attacks and in proportion, with CI.
- **Power statement (R1)**: with 11 (documented) / 17 (either) cross-zone attacks, McNemar cannot reach p < 0.05 unless at
  least 6 discordant attacks all favour one side. The cross-stage part is therefore reported as
  effect size + per-attack case analysis; a pooled test over 2015 + A12 + CISS 2019 (cross-stage
  cases: +1 and +3) is secondary. This is stated in the thesis before results.
- Nothing is tuned on test attacks; thresholds from validation normal only; all hyper-parameters
  fixed on train/val attacks (as in v2).

### 5.5 Hypotheses and success criteria

| H | Test | Success |
|---|---|---|
| H1 | B1 vs B0 on cross-zone attacks; M vs B0 overall | B1 misses ≥ 2 cross-zone attacks that B0 detects; M ≥ B0 − 1 attack at 1 FA/h (all 36) |
| H2 | zone localisation of M vs B0 location accuracy | M > B0, bootstrap CI of the difference above 0 |
| H3 | D8 single-zone dropout | loss ≤ attacks with evidence only in the dropped zone |
| H4 | D9 replayed/falsified zone | c_z ranks the falsified zone first in ≥ 70 % of cases |
| H5 | D10 inversion | mean R² ≤ 0.5 with ≤ 1 attack lost at 1 FA/h (with noise if needed) |

G2 (after B1/B2): if B1 ≈ B0 (difference ≤ 1 attack on cross-zone attacks at every FA/h point),
the vertical hypothesis is weak → discuss pivot before building M.

**G2 outcome (2026-10-30, user decision: option A).** B1 detected the cross-zone attacks as well as B0
wherever it was not false-alarm limited (default threshold 17/17, 2 FA/h 16.3/17); its losses at
0.5 / 1 FA/h came from analyser drift in the small zone models (Z4: AIT401/AIT402, Z2: AIT202/203)
that the central model dilutes, and they hit intra- and cross-zone attacks alike (with the extended
curve of change 1: at 1 FA/h B1 loses ≈ 3 of 17 cross-zone and ≈ 7 of 19 intra-zone attacks; addendum §5 of
`ZFL/results/G2_assessment.md`). A specific cross-zone blindness is therefore not supported on SWaT 2015. H1 is reframed before any M result exists:

| H | Test | Success |
|---|---|---|
| H1 (reframed) | M vs B1 and M vs B0, all 36, at 0.5 / 1 FA/h; zone localisation M vs B1 | M − B1 ≥ +3 attacks at 1 FA/h (mean over seeds) with pooled McNemar p < 0.05; M ≥ B0 − 1 at 1 FA/h; localisation M − B1 > 0 (bootstrap CI above 0) |
| H1-cross (case analysis) | per-attack table of the 17 cross-zone attacks, plus A12 #7 and the CISS 2019 multi-stage cases | descriptive only (power statement §5.4) |

Changes made at G2 (rule history; all informed by attack-period normal data of the B1 runs, so they
are applied identically to every variant and reported as such):
1. Operating curve extended from multipliers 0.5–8 (17 points) to 0.5–32 (25 points, same ratio
   2^(1/4)); the old points are a subset. B1 never reached 1 FA/h within 0.5–8 in two seeds, so those
   points were empty rather than measured. Evaluation only, no model changes.
2. A second plant-score aggregation is reported next to the frozen D5 rule (max over zone ratios):
   **tag-mean**, i.e. the mean of the per-tag normalised errors over all 36 K1 tags (the central K1
   formula), divided by its own validation threshold; for M, S = max(local tag-mean ratio, cross tag-mean
   ratio). It is applied to B1, B2, M, M+inv and M-frozen alike. Both aggregations are reported; a claim
   for H1 must hold under the tag-mean aggregation, because under the max rule every variant that keeps
   the zone-local scores inherits B1's drift false alarms by construction.
3. Maintenance (D6) is not changed: moving the recalibration window would be tuning on the test period.

## 6. Data handling for the new SWaT campaigns

- A10: 1 s stamps rebuilt as minute + row index (inventory E); 5 h stand-alone + 100 h CrossOver
  with WADI → both periods kept, flagged; first 6 h skipped as start-up (same rule as 2015).
- A11: two 8 h days, first 1 h of each day checked for start-up transient.
- A12: attacks from `A12_list_of_attacks.csv`; each attack flagged `visible` by the measured-impact
  rule of §5.2 (no detector output). Attacks without visible effect are reported but not scored as
  misses. #1, #2, #11 showed no trace in a first look.
- CISS 2019: attack windows from AL/AR pairs with process-tag targets; same visibility rule; IT-only
  steps excluded.
- Value coding (MV 0/1/2, P 1/2) checked statistically per campaign before use.

## 7. Phase-2 work plan (after G1)

| Week | Output |
|---|---|
| 1 | Package skeleton `ZFL/`, copy of GRAD-RL v2.1, labels (§5.2) committed, literature check (D3) |
| 2 | B0 re-run, B1, B2 (3 seeds) → G2 |
| 3–4 | M, M+inv, M-frozen (3 seeds) → G3 |
| 5 | GRAD-RL chain on M, live test (RQ7) |
| 6 | Resilience, falsified zone, leakage (RQ4, RQ5) |
| 7+ | Horizontal (G4, RQ6), WADI case study |

## 8. Open questions for G1

1. D1: 5 zones with P5+P6 merged — OK?
2. D3: masked-zone prediction with gradients to zones as the main method, frozen encoders as ablation — OK?
3. D4/D7: 4 explicit cross-zone signals (P101/P102 state, FIT201, FIT301, LIT301) + 2 hazard levels
   (LIT101, LIT401) sent in clear — acceptable for the thesis framing?
4. §5.4: cross-stage result framed as effect size + case analysis (not as a significance claim) — OK?

## 9. Literature check for D3 (Phase 2, week 1)

Search-level check (abstracts only, full papers still to read):
- Unsupervised **vertical** FL for ICS time-series anomaly detection: no prior work found; ICS FL work is
  horizontal (e.g. Cong et al. 2021, Zhang et al. IEEE IoT-J 2021, PeFAD, arXiv 2605.27486 on hierarchical
  FL for industrial MTSAD, which names the lack of comparative federated/hierarchical studies as a gap).
  → The vertical setting is a genuine gap; claim it carefully after reading the full papers.
- Self-supervised VFL: SS-VFL (Castiglia et al., NeurIPS-W 2022), **Decoupled VFL** (Amalanshu et al.,
  arXiv 2403.03871: per-party autoencoders trained alone, then a transfer model; more robust when parties
  fail), split overcomplete autoencoders (Cha et al., JMIR Med Inform 2021), LASER-VFL (missing partitions).
  → DVFL is our **M-frozen** ablation; cite it as the reference design. LASER-VFL supports D8 (random
  zone masking). No change to D3.
- SWaT local vs central: distributed invariant detectors in PLCs (iTrust DaD) catch cross-stage effects
  through neighbour stages but miss attacks at the chain ends (stage 1 replay); a Boise State MSc thesis
  (2019) finds monolithic models better than per-process models on SWaT. A published SWaT attack taxonomy
  counts 6 multi-stage scenarios of 36 (our documented label: 11, because it also counts intent).
  → Supports H1's direction; B2 is close to the DaD idea and is the fair "engineered" baseline.

Sources: arxiv.org/pdf/2605.27486 · neurips.cc/virtual/2022/58107 · arxiv.org/pdf/2403.03871 ·
medinform.jmir.org/2021/6/e26598 · par.nsf.gov/biblio/10592991 · patent US 10911482 (DaD) ·
core.ac.uk/download/286534281.pdf

**Correction to §9 (2026-11-10, after full-text verification; details in paper/literature/related_work_notes.md §5).**
The text above is kept as written; these points replace it where they differ.
- "Cong et al. 2021" is **Huong et al. 2021**, Computers in Industry 132:103509, doi:10.1016/j.compind.2021.103509
  (Cong is the 7th author).
- "Zhang et al. IEEE IoT-J 2021" is **Liu et al. 2021**, IEEE IoT-J 8(8):6348-6358, doi:10.1109/JIOT.2020.3011726.
  K. Zhang et al. (federated variational learning for MTS anomaly detection) is IEEE IPCCC 2021,
  doi:10.1109/IPCCC51483.2021.9679367, not IoT-J.
- arXiv 2605.27486 (Nosrati et al. 2026) compares centralised, FedAvg and hierarchical FL for MTSAD on server
  metrics (ASD) and the authors' own discrete-automation data; not SWaT, not ICS attacks.
- Cha et al. 2021 uses overcomplete autoencoders fused centrally for a supervised task; drop "split".
- The SWaT taxonomy is **Goh et al. 2017** (CRITIS 2016, LNCS 10242, doi:10.1007/978-3-319-71368-7_8), Table 1:
  SSSP 26, SSMP 4, MSSP 2, MSMP 4, so 6 multi-stage of 36 is confirmed.
- Cite the DaD patent with Adepu & Mathur, AsiaCCS 2016 (doi:10.1145/2897845.2897855) and IEEE TDSC 18(1), 2021
  (doi:10.1109/TDSC.2018.2875008).
- Local vs central on SWaT is contested: Sapkota 2019 (Boise State thesis) favours monolithic models, mostly
  supervised; Kravchik & Shabtai 2018 (arXiv:1806.08110) report a per-stage ensemble at 32/36 vs 0.69-0.86 F1
  for one model, with thresholds tuned on test attacks. Cite both; the operating-point rule explains the gap.
- **"No prior vertical FL for ICS" is withdrawn.** Close prior work: Novikova et al. 2022 (Algorithms 15:104,
  supervised vertical FL on SWaT by stage), VFedAD (Lai et al., CIKM 2023, unsupervised vertical FL anomaly
  detection, not time series), Kesici et al. 2024 (IEEE TSG 15(6), supervised vertical split learning for FDI).
  The claim we keep: unsupervised, split-learned vertical detection on ICS process time series, partitioned by
  IEC 62443 zones, evaluated at equal false alarms per hour.

## 10. Phase 8: ablation and sensitivity (protocol fixed 2026-11-03, before any Phase 8 run)

Approved by the user on 2026-11-03 (all items + communication cost + 5 seeds). Everything below is a
sensitivity / ablation study added after the Phase 2–7 results. The Phase 2–7 results stay the
primary results; Phase 8 results are reported next to them, all configurations, none dropped.
Nothing is chosen on test attacks; any "best" configuration is chosen on validation normal only.

**8.1 Five seeds.** Seeds 45 and 46 are added to 42–44 for every main comparison, same code and
settings: baselines (01: B0, B1, B2, -mean), vertical (04: M, M+inv, M-frozen, -mean), resilience
(08: D8, D9, D10), horizontal (11: local / fed / fedper at full, 16 h, 4 h), WADI (16) and the RQ7
chain (06/07: prepare, live at m = 1, matched m*, live at m*, v2.1 PPO). The stats scripts read all
seeds present; the hypothesis criteria of §5.5 and the protocols above are applied unchanged to the
5-seed pool. Three-seed and five-seed numbers are both reported.

**8.2 Alarm-on share and a second operating-point rule.** `evaluate` additionally stores, for every
curve point, the share of test-normal windows in alarm (`on_share`). Two operating-point rules:
(a) primary, unchanged: most detections with FA/h ≤ target; (b) secondary (pre-registered here
after the Phase 6b / WADI observation): the same, restricted to multipliers at or above the FA/h
peak of the curve (monotone branch), i.e. no point where alarms have merged. Seeds 42–44 are
re-evaluated from the saved models (`--eval-only`, no retraining) to add `on_share`; horizontal
models were not saved, so seeds 42–44 of 11 are re-run (base configuration C0, see 8.3; the rerun
must reproduce the Phase 6 detections, otherwise the difference is reported).

**8.3 FL ablation (RQ6).** Per-zone FL of the 2015 site with A10 and A11, levels 4 h and 16 h (the
little-data premise of RQ6), seeds 42–46. One factor at a time from the Phase 6 setting:

| id | rounds cap / patience | local epochs | client weights | algorithm |
|---|---|---|---|---|
| C0 | 25 / 4 (Phase 6) | 1 | training windows | FedAvg |
| C1 | 100 / 10 | 1 | training windows | FedAvg |
| C2 | 100 / 10 | 3 | training windows | FedAvg |
| C3 | 100 / 10 | 5 | training windows | FedAvg |
| C4 | 100 / 10 | 1 | equal | FedAvg |
| C5 | 100 / 10 | 1 | training windows | FedProx, μ = 0.01 (fixed, not tuned) |

From the C1 run the models with the best federated validation loss within the first 25 and 50
rounds are also kept and evaluated (C1@25, C1@50), so the round-count question needs no extra run.
Every round stores the federated and per-site validation loss (convergence curves). Selection:
C* = configuration with the lowest mean 2015-site validation loss over seeds, per level; C* vs
local is the confirmatory FL-ablation test (pooled McNemar at 0.5 / 1 FA/h); all others are
descriptive. FedPer is run once more under C* (C*-fedper). Local baselines are the local-L runs of
the same seeds. If the CPU time of C2/C3 per run exceeds 6 h, they move to Colab CPU (user rule).

**8.4 Latent size d = 16 (D2 sensitivity).** B1 and M / M+inv with zone latent 16 (hidden 32
unchanged), seeds 42–46, compared with d = 8 at 0.5 / 1 FA/h and zone localisation; D10 inversion
R² is reported for d = 16 as well (a larger embedding may leak more).

**8.5 Communication cost (exact count, float32 = 4 bytes, no compression, no protocol overhead;
serialized `state_dict` size is reported as a check).**
- B0 central: training = all raw training samples of all K1 tags sent once to the centre;
  operation = all tags every second.
- B1 / B2: operation = one score per zone per second (+ for B2 the 5 conduit tags of D4 per
  second); training = nothing.
- M / M+inv (split learning): training = per step h_z up and ∂L/∂h_z down for every zone
  (batch × d × 2 per zone), times the steps actually run (epochs from the history × batches);
  operation = h_z (d floats per zone per second) + s_z, + conduit tags for M+inv.
- Horizontal FL: per round and zone, every client downloads and uploads the zone model
  (2 × parameters); FedPer counts the shared parameters only; total = rounds actually run.
Reported per day of operation and per training run, per zone and in total, next to detection at
1 FA/h (cost / benefit table). Script `19_comm_cost.py`, from the result files and model shapes.

**Order and resources:** one heavy job at a time (8 GB RAM); first 8.2 re-evaluation, then 8.1,
8.4, 8.3; 8.5 at the end from the files. A smoke run (1 epoch / 2 rounds) of every new code path
precedes the full runs. Report: `ZFL/results/Phase8_ablation.md`.

**8.3 runtime (user decision 2026-11-03, option 1).** The FL ablation C0–C5 (and C*-fedper) runs on
Google Colab with a GPU, in the user's Drive folder `FL-WGAN-GP-GRAD-RLv2_colab`, in parallel with the
local CPU queue (8.1, 8.2, 8.4). To keep the comparison inside one runtime, the local baselines of
8.3 (local-4, local-16) and C0 are re-run there for seeds 42–46; 8.3 compares Colab runs with Colab
runs only. Code: `ZFL_DEVICE=cuda` (default cpu leaves every earlier result unchanged), driver
`scripts/run_phase8_fl.py`; results `results/horizontal_p8<config>_seed<s>.json`.

## 11. Attack-level tests (added 2026-11-10, after all results; robustness analysis, no new runs)

Reason. The pooled McNemar test of §5.4 treats every seed x attack pair as an independent
observation, but the 36 attacks are the same in every seed. Its p-values can therefore be too small.
The bootstrap CI already resamples attacks (per-attack mean difference over seeds) and is not affected.
This section fixes, before the computation is run, the tests that use the attack as the unit.

Unit. For attack i, d_i = mean over seeds of (detected by new) - (detected by ref), in [-1, 1].
1. **Sign-flip permutation test** on sum(d_i), two-sided, paired over attacks. Exact enumeration when
   at most 20 attacks have d_i != 0, otherwise 200,000 random sign flips (seed 0).
2. **Majority-vote McNemar**: an attack counts as detected by a variant when at least half of the
   seeds detect it (>= 3 of 5); exact binomial test on the discordant attacks.
3. The attack-level bootstrap CI of §5.4, unchanged, reported next to both.

Comparisons (SWaT 2015, seeds 42-46, d = 8; d = 16 as sensitivity): M vs B1, M vs B0, M+inv vs B0,
M+inv vs B2, B1 vs B0, B2 vs B0, at 0.5 / 1 / 2 FA/h. The FL comparisons of §10 (each config vs local)
get the same tests once the per-attack file `phase8_fl_compact.json` is copied from Drive.

Confirmatory family and multiplicity. The pre-registered confirmatory tests are: M vs B1 at 1 FA/h
(H1), C* vs local at 1 FA/h for 4 h and for 16 h (RQ6). Holm correction over these three. All other
comparisons are secondary and reported uncorrected, labelled as such.

Non-inferiority. "M+inv matches B0" is stated as non-inferiority with the margin fixed in §5.5
(M+inv >= B0 - 1 attack at 1 FA/h): it holds when the lower bound of the 95 % bootstrap CI of
M+inv - B0 is above -1.

Decision rule, fixed now. Every number is reported next to the pooled McNemar result; nothing is
dropped. Where the attack-level tests and the pooled test disagree on significance at 0.05, the paper
states the claim according to the attack-level permutation test. The criteria of §5.5 are not changed:
H1 stays as evaluated there, and this section only says how robust its p-value is.
Script `23_attack_level_stats.py`; output `ZFL/results/attack_level_stats.{md,json}`.

## 12. Clock-skew sensitivity (added 2026-11-10, after all results; PLAN risk R5; evaluation only)

Question. SWaT rows are perfectly synchronised across stages. In a zone deployment each zone streams
over its own conduit, so the L3 view of the zones can be misaligned by a few seconds. How much does
detection at equal FA/h change for each design when the zones are misaligned?

Models and data. The saved seed 42-46 models of Phases 2-3 / 8.1 at d = 8 (B0, B1, B2, M, M+inv), no
retraining. Thresholds, scalers and invariant parameters stay those fitted on synchronised train /
validation data. Skew is applied to the raw and scaled feature arrays of every row before windowing,
within each contiguous split segment (the first L rows of a segment repeat the segment's first row).

Skew model. Zone z is delayed by an integer offset o_z seconds: x_z(t) is replaced by x_z(t - o_z).
For level L in {2, 10} s, offsets are drawn once per seed and level, uniform over {0, ..., L} per zone,
with numpy default_rng(10_000 + 100 * L + seed); the drawn offsets are stored in the result file.
The same offsets are applied to every variant, B0 included: the central detector receives the same
tags from the same PLCs, so it is exposed to the same misalignment. L = 0 is the existing result.

Outcome and tests. Detected attacks of 36 at 0.5 / 1 / 2 FA/h (same operating-point rule as 5.4, FA/h on
attack-period normal under the same skew), and on_share at the 1 FA/h point. For each level:
(a) each variant against its own L = 0 result; (b) M+inv vs B0, M vs B1, M+inv vs B2.
Tests as in 11: attack-level sign-flip permutation test, bootstrap 95 % CI, pooled McNemar for comparison.
All secondary; no multiplicity correction; nothing is dropped.

Reading rule, fixed now. "M+inv stays non-inferior to B0 under skew L" if the lower bound of the 95 % CI of
M+inv - B0 at 1 FA/h is above -1 (the 5.5 margin). Otherwise the paper reports the loss and the level at
which it appears. No design choice is changed in response to these results.

Cost. About 15-20 min CPU per seed and level (5 x 2 runs), one job at a time.
Script `25_clock_skew.py`; output `ZFL/results/clock_skew_seed<s>_L<L>.json` and `clock_skew_summary.{md,json}`.

## 13. Range-based scores and chain action breakdown (added 2026-11-10, after all results; post-hoc, secondary)

Reason. Reviewers of the OJIES draft asked (a) for a range-aware detection score next to the attack count
and FA/h, and (b) what the "disruptive actions" of the chain are, by type. Both are computed from saved
models and saved chain logs; nothing is trained, tuned or re-run, and no protocol choice changes.

13.1 eTaPR (Hwang et al., SAC 2022). Implemented from the authors' reference code (wshw4ng/eTaPR,
`eTaPR_pkg/etapr.py`, function API), parameters fixed now at the authors' defaults: theta_p = 0.5,
theta_r = 0.1, delta = 0 (no ambiguous section). Sequence: the attack-period windows that the protocol
scores (split test, plus the val/test windows of the 36 scored attacks; grace, recal and excluded windows
are left out and break ranges). Anomaly ranges: contiguous windows of one attack id; prediction ranges:
contiguous alarm windows (K1 persistence + invariants), with ranges also cut at episode changes.
Operating point: the multiplier already stored at 1 FA/h (`at_1.0.m`) for each variant and seed; also
0.5 and 2 FA/h. Variants B0, B1, B2, M, M+inv, M-frozen at d = 8, seeds 42-46.
Reported: eTaR, eTaP, eTaF1 (mean and range over seeds), eTaR_d, eTaP_d. Paired comparisons M vs B1 and
M+inv vs B0 on eTaF1: per-seed difference, mean, and the paired sign of the 5 seed differences; no
p-value is claimed as confirmatory. Script `26_etapr.py`; output `ZFL/results/etapr_summary.{md,json}`.

13.2 Chain action breakdown. From the saved `decisions.csv` of the chain runs in Table RQ7
(M+inv at m* per seed, v2.1 policy) and of B0 v2.1 (read-only GRAD-RL checkout, the run whose
normal-operation numbers equal `live_analysis_v2.1.json`). Normal-operation rows exactly as in
GRAD-RL `scripts/07_live_analysis.py` (cls Normal, split not grace/recal/excluded). Counted per day:
each non-MONITOR action by type and by mode (AUTONOMOUS / HUMAN_APPROVAL); disruptive = BLOCK_SOURCE,
RESTORE_PLC_STATE, ISOLATE_PLC_NETWORK, EMERGENCY_SHUTDOWN (unchanged definition). Same counts inside
attack windows (+300 s tail) for the 36 attacks. Descriptive only. Script `27_chain_actions.py`;
output `ZFL/results/chain_actions.{md,json}`.

Correction to 13.1 (2026-11-10, before any eTaPR result was produced): attack windows carry the K2
classifier split (train / val / test), so "val/test windows of the scored attacks" would drop 23 attacks.
The sequence is: normal windows of split test, plus all windows of the 36 scored attacks, which is the
set the detection count already uses.

## 14. Encoder-family robustness: Transformer zone encoder (added 2026-11-11, after all results; post-hoc, secondary)

Reason. D2 kept the LSTM cell for every encoder so that only the partitioning differs between variants,
and it did not explore other encoder types. A reviewer of the author's earlier FL-WGAN-GP paper asked why
older model families were used, and the same question is expected for this paper: is the partitioning
result specific to the LSTM-AE? This section tests one current encoder family, a Transformer autoencoder,
with the partitioning, fusion objective, scoring, thresholds and evaluation of §5 left unchanged. The
LSTM results of Phases 2-8 stay the primary results; nothing here replaces or re-selects them.

14.1 Model (fixed now; no search). A Transformer autoencoder (self-attention encoder; Vaswani et al.,
NeurIPS 2017) with the same interface as the LSTM-AE, so the conduit message and F are unchanged:
- Input projection Linear(n_tags -> d_model) plus a learned positional embedding over the 20 time steps.
- Encoder: 1 Transformer encoder layer (pre-norm, 2 heads, feed-forward 2 x d_model, dropout 0.1, GELU).
- Bottleneck: mean over time -> Linear(d_model -> latent). This latent is h_z, the embedding sent over the
  conduit, exactly as the LSTM last hidden state projected to d in D2.
- Decoder: latent -> Linear(latent -> d_model), repeated over the 20 steps, plus a second learned positional
  embedding, 1 Transformer encoder layer of the same shape, Linear(d_model -> n_tags).
- Sizes mirror the LSTM capacity: zone models d_model 32, latent 8 (LSTM hidden 32, latent 8); central model
  d_model 64, latent 16 (GRAD-RL K1 hidden 64, latent 16).
- Training exactly as the LSTM models: same loss, optimiser, lr 0.001, batch 512, epochs 20, patience 4,
  train stride 5, recalibration fine-tune 5 epochs (D6), same seeds. Dropout is off at evaluation.
- This is a generic Transformer AE, not a re-implementation of a published detector. TranAD (Tuli et al.,
  PVLDB 2022, doi:10.14778/3514061.3514067) is cited only as evidence that Transformer autoencoders are
  a current family on SWaT; its adversarial two-phase training has no latent bottleneck and is not used.
- Only fallback, fixed now: if a model's validation loss is NaN or does not fall below its epoch-1 value,
  that model is retrained once with lr 0.0001, and the change is reported. No other setting may change.

14.2 Variants (suffix -T; codes for code/JSON, reader names Central-T, Zone-Local-T, ...):
| Code | As | Change |
|---|---|---|
| B0-T | B0 | central K1 autoencoder replaced by the central Transformer AE; 9 invariants unchanged |
| B1-T | B1 | 5 zone Transformer AEs |
| B2-T | B2 | B1-T + the 5 cross-zone invariants (no new training) |
| M-T | M | zone Transformer AEs + F, split learning, masked-zone prediction (D3) |
| M+inv-T | M+inv | M-T + the 5 cross-zone invariants (no new training) |
M-frozen, d = 16, resilience (D8-D10), WADI, horizontal FL and the GRAD-RL chain are not re-run.
The GRAD-RL folders are not modified; the Transformer AE is a new class in `zfl/`, and B0-T wraps the
GRAD-RL K1 detector with this model through a ZFL-side subclass.

14.3 Data, thresholds, evaluation. Identical to §5: SWaT 2015, 36 scored attacks, seeds 42-46, d = 8,
thresholds q 0.999 x 1.10 on validation normal, operating curve geomspace(0.5, 32, 25), persistence 6 of 10,
operating points 0.5 / 1 / 2 FA/h by the primary rule (§10 8.2 a), on_share stored. Both plant
aggregations (max and tag-mean, §5.5) are reported. eTaPR (§13.1) is computed for the -T variants with the
same script and parameters.

14.4 Comparisons and reading rule (fixed now).
- Within-family (the robustness question): M-T vs B1-T, M+inv-T vs B0-T, M+inv-T vs B2-T, at 0.5 / 1 / 2 FA/h;
  tests of §11 (attack-level sign-flip permutation test, bootstrap 95 % CI, pooled McNemar shown next to them).
  All secondary; no multiplicity correction; not part of the Holm family of §11.
- "The fusion gain replicates" if M-T - B1-T at 1 FA/h is > 0 with attack-level permutation p < 0.05.
- "Non-inferiority replicates" if the lower bound of the 95 % CI of M+inv-T - B0-T at 1 FA/h is above -1
  (the §5.5 margin).
- Across-family (descriptive only): each -T variant vs its LSTM counterpart at 1 FA/h, mean and range over
  seeds. No claim of one family being better is made from it.
- If a criterion does not replicate, the paper reports the result and states that the finding is shown for
  the LSTM-AE family only. No model, size or setting is changed after any test result is seen.

14.5 Communication cost. Operation is unchanged (h_z is still d floats per zone per second). Split-learning
training traffic is counted with the §10 8.5 formula from the epochs actually run, and reported next to the
LSTM numbers.

14.6 Order and resources. A smoke run (1 epoch, seed 42, all -T variants) checks the code paths and
measures time per epoch; it is not evaluated on attacks. Full runs: local CPU, one job at a time. If the
smoke run projects more than 6 h per seed, all -T runs move to Colab GPU (user rule of §10); then all -T
variants run in that one runtime, and the across-family comparison is labelled as cross-runtime.
Scripts `28_transformer.py` (train/evaluate, `--seed`, `--variants`, `--smoke`) and
`29_transformer_stats.py`; output `ZFL/results/transformer_seed<s>.json` and `transformer_summary.{md,json}`.

## 15. Second plant (HAI 20.07) and partition ablation (added 2026-11-17, after all results; post-hoc, secondary)

Reason. Two expected reviewer objections are not covered by §1-14. (a) All primary results rest on one
plant (SWaT 2015); WADI (§D11) has 14 attacks and low power. (b) The fusion gain is attributed to the
IEC 62443 zone partition, but no other partition was tested, so the gain could come from any split of
the tags. Part A repeats the core vertical comparison on a second testbed; part B replaces the stage
partition of SWaT by random partitions of the same sizes. Everything below is fixed before any code or
run. The SWaT LSTM results of Phases 2-8 stay the primary results; nothing here replaces them.

### 15.A HAI 20.07 (second plant)

A1 Data (`zfl/hai.py`, read-only, official release files only). HAI 20.07 (Shin et al., HAI dataset,
ETRI/NSR; not iTrust): `train1.csv` (2019-09-11..15, 309,600 s), `train2.csv` (2019-11-01..04, 241,200 s),
`test1.csv` (2019-10-29..11-01, 291,600 s, 28 attacks), `test2.csv` (2019-11-04..06, 153,000 s, 10 attacks);
1 Hz, no gaps (checked 2026-11-17). The user-made `train.csv` / `test.csv` copies are not used.
- Tags: the 59 process tags minus the 8 constant in train (P1_PCV02D, P2_Auto, P2_Emgy, P2_On,
  P2_TripEx, P3_LH, P3_LL, P4_HT_PS) = 51 tags.
- Splits: each training file is one block; its last 15 % (chronological) is validation, the rest train.
  `train2.csv` contains 2 labelled attack segments (776 s); those rows and the 900 s after each are
  excluded from train and validation and are not scored. The test files are the test period; the 38
  label segments of `attack` are the attacks (ids in time order); normal rows within 900 s after an attack
  are grace (not scored). No start-up skip (the release has none) and no recalibration window (no D6).
- The official split interleaves in time (test1 lies between train1 and train2). This is the standard
  HAI split and is used as released; it is disclosed.

A2 Zones. One zone per HAI process: ZB = P1 boiler (30 tags), ZT = P2 turbine (8), ZW = P3 water
treatment (3), ZH = P4 hardware-in-the-loop simulator (10). Same rule as SWaT: zone = process stage.

A3 Labels and localisation (before any detector). `attack_P1..P3` give the target processes of each
attack. An attack is cross-zone if it targets ≥ 2 processes (13 of 38 by the 2026-11-17 count). Zone
localisation is correct if the alarm zone is one of the target processes; ZH is never a target. This is a
documented ground truth, which SWaT and WADI lacked.

A4 Variants (`scripts/30_hai.py`, seeds 42-46, d = 8, codes with prefix H-):
| Code | As | Note |
|---|---|---|
| H-B0 | B0 | central K1 over all 51 tags (GRAD-RL v2 K1 settings) |
| H-B1 | B1 | 4 zone LSTM-AEs (32/8), plant score max over zones |
| H-M | M | zone AEs + F, split learning, masked-zone prediction (D3) |
| H-Mfrozen | M-frozen | zone AEs trained alone, then F |
No invariants exist for HAI (no knowledge base; writing one is out of scope), so B2, M+inv and the
GRAD-RL chain (K2 is SWaT-specific) are not run. Tag-mean aggregation is reported next to max (§5.5).
Training settings as SWaT: window 20 s, stride 5, lr 0.001, batch 512, epochs ≤ 25, patience 4.
Only fallback, fixed now: if a run exceeds the 8 GB RAM, the training stride becomes 10 for all HAI
variants (as WADI, §D11), and this is reported.

A5 Resilience and leakage (descriptive, evaluation of the saved H-M models only): zone outage (D8, each
zone replaced by the missing token; attacks lost at 1 FA/h) and embedding inversion (D10, same MLP
attacker, R² per zone, k = 0 only). No H3/H4/H5 criterion is evaluated on HAI.

A6 Thresholds and evaluation exactly as §5 / §10 8.2: q 0.999 x 1.10 on validation normal,
persistence 6 of 10, operating curve geomspace(0.5, 32, 25) on test-period normal, operating points
0.5 / 1 / 2 FA/h by the primary rule, on_share stored; eTaPR (§13.1) with the same parameters.

A7 Tests and reading rule (fixed now; secondary, not in the Holm family of §11). Attack-level tests of
§11 (sign-flip permutation, bootstrap 95 % CI; pooled McNemar shown) at 0.5 / 1 / 2 FA/h for
H-M vs H-B1, H-M vs H-B0, H-M vs H-Mfrozen.
- "The fusion gain replicates on HAI" if H-M - H-B1 at 1 FA/h > 0 with permutation p < 0.05.
- "Gradients to the zones matter on HAI" if H-M - H-Mfrozen at 1 FA/h > 0 with p < 0.05.
- H-M - H-B0 is reported with its CI next to the -1 margin, descriptively only (no invariants, so the
  SWaT non-inferiority claim of M+inv is not tested here).
- Localisation of H-B0 / H-B1 / H-M against the target processes, with bootstrap CI over attacks.
- If a criterion fails, the paper says so and limits the claim to SWaT. Nothing is re-tuned after a result.

### 15.B Partition ablation on SWaT 2015

B1 Partitions. The stage partition of D1 (sizes Z1 4, Z2 6, Z3 9, Z4 4, Z56 13 of the 36 detector tags)
against R = 5 random partitions with the same sizes: tags shuffled with numpy seed 1000 + r (r = 1..5)
and cut in zone order. Fixed now; no partition is drawn twice or replaced.

B2 Variants (`scripts/31_partition.py`, seeds 42-46, d = 8): B1-R<r> (zone-local LSTM-AEs on the random
groups) and M-R<r> (split learning with F on the random groups), settings identical to B1 and M.
Invariants are not used in this comparison (their intra/cross split depends on the partition), so all
15.B comparisons use the learned scores only. The stage-partition reference is B1 and M without
invariant flags, re-evaluated from the saved artifacts `artifacts/B1`, `artifacts/M` (seeds 42-46; no
retraining).

B3 Tests and reading rule (fixed now; secondary).
- Fusion gain per partition: g_r = M-R<r> - B1-R<r> at 1 FA/h, with the §11 attack-level tests.
- Partition contrast: per attack, Δ = (M - B1)_stage - mean_r (M-R<r> - B1-R<r>), seed-averaged;
  bootstrap 95 % CI over attacks and sign-flip permutation test.
- "The zone partition matters" if Δ > 0 with permutation p < 0.05.
- "The fusion gain does not need the zone partition" if mean_r g_r > 0 with p < 0.05 and Δ is not
  significant. Any other outcome is reported as inconclusive.
- Also reported: B1-R vs B1 (does the zone-local loss depend on the partition?), at 0.5 / 1 / 2 FA/h.
- Zone localisation is not scored for random groups (no physical zone).

### 15.C Order, resources and reporting

1. Smoke runs (1 epoch, seed 42): `30_hai.py --smoke` and `31_partition.py --smoke --partition 1`;
   they check the code paths and time per epoch and are not evaluated on attacks.
2. Full runs on local CPU, one job at a time (estimate from the SWaT logs: about 10 min per M, a few
   minutes per zone set). If a projected run exceeds 6 h per seed, it moves to Colab (user rule, §10).
3. Statistics: `32_hai_partition_stats.py` -> `results/hai_summary.{md,json}`, `results/partition_summary.{md,json}`.
4. The paper gets one subsection (second plant and partition) and one table; abstract, limitations and
   conclusion are updated with the outcome, whatever it is. The HAI data are not redistributed; only
   result files are released.

### 15.D Addendum (2026-11-18, after the 15.A7 statistics and the first 15.A5 run, before any further code)

What was seen. Under the primary rule (most sensitive multiplier with <= 1 FA/h), H-M sits at the lowest
grid multiplier (m = 0.5) in all five seeds with on_share = 1.000: it is in alarm for the whole test-period
normal time, so it has almost no alarm onsets. Its 38/38 at 0.5 / 1 / 2 FA/h is alarm merging, not
detection (the WADI case of §D11 / 8.2). H-B1, H-B1-mean, H-Mfrozen and H-B0 also have on_share
0.2-0.4 in several seeds. The first eTaPR of H-M at this point is 0 (one prediction range covering all).
The first inversion run gave R^2 of order -1e9 for ZT (tags almost constant on the test period).

What is added (nothing is removed; the 15.A7 verdicts under the primary rule stay as computed).
1. Every HAI result is also reported under the monotone-branch rule of §8.2 (mono_x, already stored by
   `evaluate`). The 15.A7 attack-level tests are repeated under it, as secondary and uncorrected. The
   paper reports the primary-rule numbers, their on_share, and the monotone-rule numbers side by side and
   says which comparisons are degenerate. No reading rule is changed after the fact: the 15.A7 verdicts
   are quoted as they are, with the note that the primary-rule H-M point is degenerate.
2. 15.A5 outage: the full-model reference and each degraded model are read at both rules.
3. 15.A6 eTaPR: computed at the stored multipliers of both rules.
4. Inversion: the zone mean of per-tag R^2 clipped at 0 (as Fig. resilience of the SWaT results); the
   unclipped mean is stored too.
5. Partition ablation (15.B) on SWaT is not affected (SWaT selects the same points under both rules, §8.2);
   the check is repeated in `32_hai_partition_stats.py` and reported.

## 16. Revision analyses after an external review (added 2026-11-18, before any code or run of this section; commit b249295)

Reason. A pre-submission review (summary in `paper/REVIEW_ANALYSIS_2026-11-18.md`) raised the selection of the
operating point on test-period normal data (D5), the robustness of the attack-level statistics, the scope of
the leakage test, packet loss on the conduits and the latency of the response chain. Two own findings are
recorded here as facts, not as new analyses:
- X1. G2 change 2 (§5.5) required H1 to hold under the tag-mean aggregation. It does not (5 seeds, 1 FA/h:
  M-mean − B1-mean = +1.0 [−3.0, +5.0], permutation p = 0.71; computed 2026-11-18 from the stored JSONs).
  M+inv-mean − B0 = +0.2 [−0.6, +1.2]. The paper must report this; the H1 verdict becomes "partly met; the
  fusion gain holds under the max aggregation only".
- X2. D6 fine-tunes every model and recalibrates the base thresholds on a 6 h window of the attack week
  (excluded from scoring). This is test-week data and is disclosed next to every calibration result.
Everything below is post-hoc and secondary. No primary number or verdict of §1-15 is replaced. Seeds 42-46,
saved models, no retraining, no tuning after a result.

### 16.A Calibration protocols (`scripts/34_calibration.py`)

The base threshold (q 0.999 x 1.10 on validation normal, after D6) and the curve geomspace(0.5, 32, 25) stay;
only the source of the multiplier m changes. Target x in {0.5, 1, 2} FA/h; "most sensitive m with FA/h <= x
on the calibration data"; FA/h counts alarm onsets as in §5 (persistence 6 of 10, invariant flags OR-ed).
- P0 test-period normal (D5, the primary rule). Recomputed only as a check against the stored JSONs.
- P1 default, m = 1 (validation rule, D5 "reported separately").
- P2 validation normal: m from the validation-normal windows (normal week, 15 %).
- P3 recalibration window: m from the 6 h D6 window (what an operator can do after maintenance).
- P4 leave-one-day-out: folds are the calendar dates (plant local time stamps) of the test period; a date
  with < 12 h of scored normal joins the preceding date. For each fold, m comes from the scored normal of
  the other folds; the attacks whose first window lies in the fold and the fold's normal are scored with
  that m. Detection and onsets are summed over folds (no data point is scored with an m chosen on itself).
For every protocol and x: attacks detected (of 36), the realised test-period FA/h and on_share, per variant
B0, B1, B2, M, M+inv, M-frozen (max aggregation) and the -mean variants. Attack-level tests of §11 at
x = 1: M − B1, M − M-frozen, M+inv − B2, M+inv − B0 (margin −1 shown).
Reading rule (fixed now). "H1 is robust to calibration" if M − B1 > 0 with permutation p < 0.05 under P4
at x = 1. "Non-inferiority is robust to calibration" if the 95 % CI lower bound of M+inv − B0 is > −1 under
P4 at x = 1. P2 and P3 are reported descriptively (the realised test FA/h is expected to exceed x because of
the drift seen at the default threshold). If P4 changes a verdict, the paper says so in the abstract.
HAI (H-B0, H-B1, H-M, H-Mfrozen): P1, P2 and P4 (no D6 window on HAI), same rules, descriptive.

### 16.B Robustness of the attack-level statistics (`scripts/35_stat_robustness.py`, stored JSONs only)

For M − B1 and M+inv − B0 at 1 FA/h (P0) and, when available, P4:
1. Seed stability: the difference per seed and the number of seeds with a positive difference.
2. Cluster bootstrap over attack days (resample the 4 dates) and over target stages (resample the stage
   groups; an attack belongs to the stage of its first listed target point), 10,000 resamples each.
3. Two-level bootstrap: resample attacks, then seeds within the resample, 10,000 resamples.
4. Leave-one-day-out of attacks: the difference with each attack day removed.
5. Minimum detectable effect of the sign-flip test (alpha 0.05, two-sided) given the observed number of
   non-zero per-attack differences and their magnitudes (simulation, 10,000 draws).
6. Breakdown by attack type in the scheme of Goh et al., derived from the listed attack points of the
   attack table (no type column exists): single-stage single-point (1 point), single-stage multi-point
   (> 1 point, one stage), multi-stage (points in > 1 stage).
No reading rule: these qualify the §11 results and are reported as such.

### 16.C Leakage extensions (`scripts/36_leakage_ext.py`, M+inv / M saved models, k = 0)

1. Per-tag R^2 (clipped at 0) of the §D10 MLP attacker, all zones, as a table.
2. Actuator states: for every binary or ternary actuator tag (pumps P*, valves MV*), the accuracy and the
   balanced accuracy of the reconstructed state (nearest level), against the majority-class baseline.
3. A second attacker: gradient-boosted trees (sklearn HistGradientBoostingRegressor, defaults, one model
   per tag) on the same embeddings and splits. Report per-zone mean R^2 next to the MLP.
4. Temporal attacker: the MLP on the concatenation of the last 5 embeddings (stride 1) instead of one.
No new criterion; H5 stays as evaluated. If a stronger attacker raises R^2, that is reported as such.

### 16.D Conduit packet loss and compute cost (`scripts/37_packet_loss.py`)

1. Loss: each zone message (embedding, score, alarm bit, flags) is lost per window independently with
   probability q in {0.01, 0.05, 0.10} (numpy seed 2000 + seed). A lost zone is treated as offline for that
   window only (the D8 missing token, `absent` in the fusion; its local score is not available, its local
   invariant flags are 0). M+inv at the stored P0 multiplier: attacks detected, FA/h, on_share; difference to
   q = 0 with the §11 attack-level test. Cross-zone invariants that need a lost raw signal are 0 in that window.
2. Compute: single-thread CPU time per window (median of 1,000 batches of 1) and peak memory for one zone
   encoder + AE, the fusion F and the central K1, on the development machine; parameter counts.
Sub-second network latency is not simulated: at 1 Hz with 20 s windows it cannot change a window; the
clock-skew analysis (§12) covers offsets of 2 and 10 s.

### 16.E Response-chain latency breakdown (`scripts/38_chain_latency.py`, stored decision logs)

From the saved `decisions.csv` of the B0 chain and the five M+inv chains (§9, matched operating point m*),
per attack: time from attack start to (1) first detector alarm, (2) first chain decision, (3) first response
action, (4) human-gate request where present, and the median over attacks of each step. Descriptive.

### 16.F Order and reporting

1. 34 (calibration, SWaT then HAI), 2. 35 (statistics), 3. 36-38 in any order.
2. The paper gets: X1 in Table 2 and the hypothesis table; a pre-registration table (planned vs post-hoc
   for every analysis, with dates); one calibration table (P1-P4 at 1 FA/h); the statistics robustness as
   text plus one supplementary table; leakage, loss, compute and latency as short text plus supplementary
   tables. The federation study (RQ6) is shortened to one subsection; its details move to a supplement.

### 16.G Outcome (recorded 2026-11-18, after the runs; no rule changed)

- 16.A, 1 FA/h, 5 seeds. P4 (leave-one-day-out) reproduces P0 within 0.8 attacks per variant at 1.0-1.3 FA/h
  reached. Reading rule: H1 under P4 M - B1 = +3.6 [+1.2, +6.4], p = 0.012 -> robust to calibration.
  Non-inferiority under P4 M+inv - B0 = -0.0 [-1.4, +1.6] -> not robust to calibration (abstract says so).
  P1/P2/P3 (normal-week or 6 h window) reach 3-5 FA/h on test normal; all variants 30-33 attacks, M - B1
  +0.4 / +0.2 / -1.4 (n.s.). Tag-mean under P4: +1.2, p = 0.65. HAI: protocols within 1.8 attacks.
- 16.B H1 (P0): 4/5 seeds positive (seed 46: 0); CI by date [+1.2, +7.2], by stage [+0.8, +7.2], two-level
  [+1.0, +7.6]; p < 0.02 with any date removed. NI (P0): two-level CI [-1.6, +1.8] crosses the margin.
- 16.C Gradient boosting and a 5-window MLP do not raise zone R^2 (max +0.04). Actuator states recovered with
  balanced accuracy 0.82-1.00.
- 16.D No attack lost at q = 0.01/0.05/0.10 (29.2 of 36), FA/h 0.94 -> 1.08. Scoring note: 37 first scored
  only val/recal/test/attack windows, which broke persistence at split boundaries (one detection off in seeds
  44 and 45 against the stored JSON); rerun scoring every window, all five seeds match.
- 16.E Central vs M+inv: first response 43 s vs 7 s (GRAD-RL definition), alarm 9 vs 5.5 s, operator alert
  83 vs 51 s, human-gate request 67 s (8 attacks) vs 578 s (about 5 per seed); 14 ms median per decision.

### 16.H Follow-up checks of open points in the results (added 2026-11-18, before code; post-hoc, exploratory)

Reason. Three points were left open by the 16.G outcome and the earlier sections; we decided to check them
from saved models and data only (no retraining). All three are post-hoc and exploratory; no H1-H5 verdict
and no primary number changes with their outcome. Script `scripts/39_followup_checks.py`.

1. Tag-mean contrasts (from the stored calib JSONs, 1 FA/h, P0 and P4; also 0.5 and 2 FA/h): M+inv-mean vs
   B2-mean (does the fusion add to the invariants under tag-mean?) and B2-mean vs B0 (do the zone models with
   invariants alone reach the central detector under tag-mean?). Same attack-level test as 34 (sum of
   seed-mean differences, bootstrap CI over attacks, sign-flip p), uncorrected. Reading: CI excludes 0 and
   p < 0.05 -> a difference; otherwise "not shown".
2. eTaPR of the five tag-mean variants at their P0 multipliers (0.5 / 1 / 2 FA/h), same code and parameters
   as 26 (theta_p 0.5, theta_r 0.1, delta 0), with the detection count asserted against the calib JSON.
   Reported: eTaF1 per variant; paired per-seed eTaF1 differences M-mean - B1-mean, M+inv-mean - B2-mean.
3. Campaign drift, descriptive only: for the 36 detector tags, standardised mean shift
   |mean_site - mean_2015train| / sd_2015train on the training split of A10 and A11 and, for reference, on
   2015 test-period normal operation. Reported: median over tags and number of tags with shift > 1. This
   describes the difference in operating points between sites; it does not test it as the cause of the RQ6
   null result.
Outcome (2026-11-18, `results/followup_summary.md`).
1. Tag-mean contrasts at 1 FA/h: M+inv-mean - B2-mean +1.6 [+0.0, +4.0], p = 0.25 (P4: +1.6, p = 0.375);
   B2-mean - B0 -1.4 [-3.8, +0.0], p = 0.50. Neither difference is shown at 0.5, 1 or 2 FA/h. Under tag-mean
   the invariants carry the zone design from 22.0 (B1-mean) to 27.8 attacks; the fusion adds no shown gain.
2. eTaF1 at 1 FA/h (P0): B1-mean 0.492, M-mean 0.517, B2-mean 0.619, M+inv-mean 0.614, M-frozen-mean 0.500.
   Paired differences M-mean - B1-mean +0.024 (3/5 seeds positive), M+inv-mean - B2-mean -0.005 (2/5).
   The +0.14 eTaF1 fusion gain of section 13 holds under max aggregation only.
3. Drift: median shift 0.10 sd for 2015 test-period normal (9 of 36 tags > 1 sd), 1.23 for A10 (19 tags),
   1.26 for A11 (20 tags). Descriptive only.