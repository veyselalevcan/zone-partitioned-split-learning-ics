# Zone-partitioned split learning for ICS anomaly detection

Zone-partitioned split learning and cross-campaign federated anomaly detection for industrial control systems, evaluated on SWaT. The internal project name, used in DESIGN.md and in the result files, is FL-WGAN-GP-GRAD-RLv2.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)
![Protocol: fixed in advance](https://img.shields.io/badge/protocol-fixed%20in%20advance-6250d6.svg)
![Seeds: 5](https://img.shields.io/badge/seeds-42--46-1baf7a.svg)
![Paper: submitted to IEEE OJIES](https://img.shields.io/badge/paper-submitted%20to%20IEEE%20OJIES-eda100.svg)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24684448.svg)](https://doi.org/10.5281/zenodo.24684448)

This repository contains the code, configuration, design document and per-seed results for a protocol-fixed evaluation of federated anomaly detection on the iTrust SWaT water-treatment testbed, with WADI as a case study and HAI 20.07 as a second-plant check. Two federation settings are tested.

1. **Inside one plant (vertical / split learning).** The plant is cut into IEC 62443 zones. Each zone keeps its own sensors and runs its own detector. Only compact embeddings, scores and a few conduit signals cross the zone boundary.
2. **Across campaigns (horizontal FL).** Each zone model is federated with the same zone at two later SWaT campaigns, A10 (Dec 2023) and A11 (Feb 2026). They come from the same testbed, so this is a proxy for, not a test of, federation across independent plants.

The detector output then feeds the GRAD-RL response chain: technique classification, attack graph and risk, a PPO response policy, a rule shield and a human-approval gate. This lets the evaluation check whether the detection changes keep the end-to-end response quality.

The protocol, hypotheses, thresholds and statistical tests were written into [`DESIGN.md`](DESIGN.md) before the corresponding runs. Each entry is dated and the git history keeps those dates. "Pre-registered" in this README and in the paper is meant in this internal sense: the plan was fixed in a version-controlled design document, not filed with an external registry. Negative results are reported against the protocol, not removed.

> **Paper.** V. Alevcan, N. Mateus-Coelho and L. M. Campos, "Zone-Partitioned Split Learning for Anomaly Detection in Industrial Control Systems: A Protocol-Fixed Evaluation of Detection, Resilience and Leakage", submitted to the IEEE Open Journal of the Industrial Electronics Society (OJIES). The link and DOI will be added here once the paper is published; see [Citation](#citation).

## At a glance

![Results at a glance](docs/figures/fig_overview.png)

- **(a)** At one false alarm per hour, zone-local detectors miss 8.4 of 36 SWaT attacks compared with a central detector. Split learning recovers 4.0 of them with LSTM autoencoders (p = 0.002) and with Transformer autoencoders (p = 0.020). With four documented conduit signals, the LSTM zone design is non-inferior to the central detector.
- **(b)** The gain needs zones that follow the process stages. With random tag groups of the same sizes it disappears (+0.5 against +5.0 attacks; contrast p = 0.003).
- **(c)** On the second testbed (HAI 20.07), zone-local detectors already match the central detector. Under the pre-registered rule the fusion gain does not replicate, and the Split-Fusion point there is degenerate. On the monotone branch of the operating curve, split learning detects as many attacks as zone-local detectors with 8% instead of 29% of normal time in alarm.
- **(d)** In the range-based eTaPR score, the fusion variants have the highest eTaF1 on both plants.
- Not shown in the figure:
  - Losing a zone costs a bounded number of attacks, while a central detector depends on one link.
  - The embeddings can be inverted, so the design gives segmentation, not privacy.
  - Cross-campaign federation brings no detection gain.

## What is in this repository

![Repository map](docs/figures/fig_repo_map.png)

| You want to... | Go to |
|---|---|
| read the protocol, hypotheses and dated decisions | [`DESIGN.md`](DESIGN.md) |
| see every number behind the paper | [`ZFL/results/FINAL_SUMMARY.md`](ZFL/results/FINAL_SUMMARY.md) and the `*_summary.md` files |
| run the experiments | [How to reproduce](#how-to-reproduce) and [`ZFL/README.md`](ZFL/README.md) |
| reuse the zone models or the fusion layer | [`ZFL/zfl/`](ZFL/zfl) |
| redraw the README figures | `python docs/make_readme_figures.py` |

---

## Contents

- [At a glance](#at-a-glance)
- [What is in this repository](#what-is-in-this-repository)
- [Architecture](#architecture)
- [What is compared](#what-is-compared)
- [Evaluation protocol](#evaluation-protocol)
- [Main results](#main-results)
- [Paper tables and figures](#paper-tables-and-figures)
- [Repository layout](#repository-layout)
- [Installation](#installation)
- [Data](#data)
- [How to reproduce](#how-to-reproduce)
- [Runtime and hardware](#runtime-and-hardware)
- [Limitations](#limitations)
- [Citation](#citation)
- [Publications](#publications)
- [Funding](#funding)

---

## Architecture

![Architecture](docs/figures/fig_architecture.png)

**Inside one plant.** SWaT is split into five zones following its process stages:
- Z1: 4 tags
- Z2: 6 tags
- Z3: 9 tags
- Z4: 4 tags
- Z56: 13 tags

Each zone client runs:
- an LSTM encoder (hidden size 32) that maps a window of its own tags to an 8-dimensional embedding `h_z`;
- a local LSTM autoencoder, which gives the local score `s_z`;
- its intra-zone physics and logic invariants.

Across the conduit a zone sends only three things:
- its embedding `h_z` (8 float32 values per window);
- its local score and alarm bit;
- its invariant flags.

The Split-Fusion+Inv variant also sends four raw conduit signals.

At level 3, a fusion model F predicts each zone from the other zones (masked-zone prediction). The prediction error is the cross-zone inconsistency `c_z`. Training is split learning: gradients return over the conduit to the zone encoders (orange arrows in the figure). The plant score is `S = max(s_z, c_z)`.

**Across campaigns.** Each zone model is federated with the same zone at the later SWaT campaigns A10 (Dec 2023) and A11 (Feb 2026). The federation uses FedAvg, FedProx or FedPer, one federation per zone.

**Response.** The plant score and the zone go to the GRAD-RL v2.1 chain (folder [`GRAD-RL/`](GRAD-RL/)), which runs these stages in order:
- K2: technique classification
- K3: attack graph and CVSS 4.0-weighted risk
- IFTTT rules and shield
- K4: PPO response policy
- incident manager
- human-approval gate
- XAI report

## What is compared

Detection variants:

| variant | code id | description |
|---|---|---|
| **Central** | `B0` | Central detector on all tags plus 9 invariants (GRAD-RL v2.1 setting). Raw data leave the zones. |
| **Zone-Local** | `B1` | One autoencoder per zone, plant score = max over zones, only the 4 intra-zone invariants. |
| **Zone-Local+Inv** | `B2` | Zone-Local plus the 5 cross-zone invariants built on the 4 explicit conduit signals. |
| **Split-Fusion** | `M` | Vertical FL by split learning with masked-zone prediction, `S = max(s_z, c_z)`. No explicit cross-zone invariants. |
| **Split-Fusion+Inv** | `M+inv` | Split-Fusion plus the 5 cross-zone invariants. Used for the response-chain, resilience and leakage studies. |
| **Frozen-Fusion** | `M-frozen` | Split-Fusion with frozen zone encoders (decoupled-VFL ablation). |

The code id is the name used in the code, the result JSON files and the pre-registered [`DESIGN.md`](DESIGN.md).

Cross-campaign FL configurations:

| id | description |
|---|---|
| L | Local training on the 2015 site only. |
| C0 | FedAvg, up to 25 rounds, 1 local epoch, clients weighted by training windows. |
| C1 | C0 with up to 100 rounds (also evaluated at rounds 25 and 50). |
| C2 / C3 | C1 with 3 / 5 local epochs. |
| C4 | C1 with equal client weights. |
| C5 | C1 with FedProx (mu = 0.01). |
| C\* | Best configuration on 2015-site **validation loss only**. It was C4. |
| C\*-fedper | C\* with a personal output layer per site (FedPer). |

Each FL setting is run with 4 h and 16 h of 2015-site normal data. Phase 6 also used one full week.

## Evaluation protocol

All details and the dated changes are in [`DESIGN.md`](DESIGN.md).

- **Equal false-alarm rate.** Variants are compared at the same false alarms per hour (FA/h) on attack-period normal operation.
  - The threshold multiplier sweeps `geomspace(0.5, 32, 25)` with persistence 6 of 10.
  - The primary operating point is **1 FA/h**.
  - The alarm-on share (`on_share`) is reported next to FA/h as a companion metric.
- **Thresholds from validation normal data only.** Nothing is tuned on test attacks. The FL configuration C\* is chosen on validation loss.
- **Seeds.** Seeds 42–44 give the primary results; seeds 45–46 were added in the Phase 8 sensitivity study, for 5 seeds in total.
- **Statistics.**
  - Pooled McNemar tests.
  - Attack-level sign-flip permutation tests, where the attack is the unit.
  - Bootstrap 95 % confidence intervals.
  - Holm correction across the FL configurations.
  - Non-inferiority margin of −1 attack against Central.
- **Hypotheses H1–H5 and research questions RQ1–RQ7** are fixed in DESIGN §5.5.

## Main results

SWaT 2015 has 36 scored attacks. Unless stated otherwise, numbers are means over 5 seeds at 1 FA/h.

### 1. Detection at equal false alarms

![Operating curves](docs/figures/fig_operating_curves.png)

| variant | Central | Zone-Local | Zone-Local+Inv | Split-Fusion | Split-Fusion+Inv |
|---|---|---|---|---|---|
| attacks detected (of 36) | 29.2 | 20.8 | 27.0 | 24.8 | 29.2 |

- Zone-local detection (Zone-Local) loses about 8–10 attacks against the central model. The loss comes from drift false alarms in the small zone models.
- Split learning recovers about half of that loss: Split-Fusion − Zone-Local = +4.0, attack-level permutation p = 0.002, Holm-adjusted 0.006 (hypothesis H1 holds for this part).
- Split-Fusion alone stays below Central. Split-Fusion with the four explicit conduit invariants (Split-Fusion+Inv) reaches Central (+0.0, p = 1.0) without sending all raw tags across zones. This parity holds for the LSTM autoencoders; with Transformer autoencoders it is not shown (section 7).
- Localisation: Split-Fusion beats Zone-Local (+0.10) but does not beat the central model (H2 not met).

Range-based scores (eTaPR, Hwang et al. 2022; θp = 0.5, θr = 0.1, δ = 0; post-hoc, secondary, DESIGN.md §13.1; [`ZFL/results/etapr_summary.md`](ZFL/results/etapr_summary.md), script `26_etapr.py`):

| variant | Central | Zone-Local | Zone-Local+Inv | Split-Fusion | Split-Fusion+Inv | Frozen-Fusion |
|---|---|---|---|---|---|---|
| eTaR | 0.615 | 0.463 | 0.633 | 0.525 | **0.682** | 0.463 |
| eTaP | 0.601 | 0.337 | 0.392 | 0.524 | 0.573 | 0.337 |
| eTaF1 | 0.607 | 0.383 | 0.479 | 0.524 | **0.622** | 0.383 |

- Split-Fusion+Inv has the highest eTaF1 and eTaR of all variants at 1 FA/h.
- The fusion gain is consistent: Split-Fusion − Zone-Local = +0.14 eTaF1 and Split-Fusion+Inv − Zone-Local+Inv = +0.14, positive in all 5 seeds at 0.5, 1 and 2 FA/h.

![Per-attack detection matrix](docs/figures/fig_attack_matrix.png)

### 2. Resilience and leakage inside the plant

![Resilience and leakage](docs/figures/fig_resilience.png)

- **One zone offline (H3).** The loss is mostly graceful: 1–6 attacks, mostly attacks whose evidence lies only in that zone. H3 holds in 20 of 25 zone × seed cases.
- **A falsified zone (H4)** is not reliably exposed by `c_z`. It is ranked first in 0.56 (spoofing) and 0.31 (replay) of cases, against a target of 0.70. Replay does not hide attacks, because the mass-balance invariants still catch them.
- **Embedding inversion (H5).** The zone embeddings leak the zone signals: Z1 R² is 0.98, and still 0.57 with noise. Inside a plant the benefit is therefore **segmentation and graceful degradation in the IEC 62443 sense, not data privacy**. The embeddings must be treated as sensitive.

### 3. Cross-campaign federation

![FL ablation](docs/figures/fig_fl_ablation.png)

- No FL configuration beats local-only training at ≤ 1 FA/h. This holds for all of: 100 rounds, 3 or 5 local epochs, equal weights, FedProx and FedPer.
- The pre-registered confirmatory test uses C\* = C4 against local (attack-level permutation test, as in the paper):
  - −1.0 [−2.6, +0.0] (p = 0.50, Holm 1.0) with 4 h of local data;
  - −0.6 [−1.6, +0.0] (p = 0.50, Holm 1.0) with 16 h.
- C\*-fedper against local: +0.0 / −0.2 (p = 1.0 at both levels).
- The pooled McNemar test of the original protocol gives p = 0.125 and 0.25; it treats seeds of the same attack as independent and is reported only for comparison (`ZFL/results/attack_level_stats.md`).
- Four hours of normal data are already enough on SWaT, so data volume is not the bottleneck.

### 4. Communication cost

![Communication cost](docs/figures/fig_comm_cost.png)

All counts are float32, with no compression or protocol overhead.

| | Central | Zone-Local | Zone-Local+Inv | Split-Fusion | Split-Fusion+Inv |
|---|---|---|---|---|---|
| operation, per day | 12.4 MB | 3.5 MB | 5.9 MB | 31.4 MB | 33.9 MB |
| training, per run | 57.9 MB (raw data, once) | 0 | 0 | ≤ 1.3 GB (split learning) | as Split-Fusion |

- Split learning does not save bandwidth. Split-Fusion+Inv sends about 2.7 times the Central traffic in operation, because embeddings are wider than the raw zone tags.
- What it gains is that raw tags stay inside their zone, except for the four conduit signals.
- Each cross-campaign FL run costs 2.3–4 times the C0 traffic (75–130 MB per run).

### 5. End-to-end response chain (RQ7)

The GRAD-RL v2.1 chain on Split-Fusion+Inv was run at a K1 operating point matched to Central, over 5 seeds.

| metric | Central | Split-Fusion+Inv (mean) |
|---|---|---|
| detection, all 36 | 0.86 | 0.85 |
| appropriate response | 1.00 | 0.99 |
| median response delay | 43 s | 7 s |
| false incidents / day | 51.2 | 43.1 |
| human requests / day | 3.7 | 8.1 |

There is no significant per-attack difference in detection or response. The chain answers faster and raises fewer false incidents, but it asks the operator more often.

Chain actions per day of normal operation, by type ([`ZFL/results/chain_actions.md`](ZFL/results/chain_actions.md), script `27_chain_actions.py`; Auto = executed autonomously, Gate = requested from the operator; * = disruptive):

| action | mode | Central | Split-Fusion+Inv (mean) |
|---|---|---|---|
| block source * | Auto / Gate | 41.3 / 1.0 | 40.8 / 2.3 |
| restore PLC state * | Auto / Gate | 37.6 / 1.0 | 37.3 / 2.3 |
| emergency shutdown * | Auto / Gate | 0 / 1.0 | 0 / 1.3 |
| isolate PLC network * | any | 0 | 0 |
| alert operator | Auto / Gate | 17.8 / 0.7 | 34.5 / 2.2 |
| verify sensors | Auto | 8.7 | 18.4 |

Neither chain ever shuts the plant down or isolates a network on its own. Every emergency shutdown, in normal operation and in the 36 attack windows, goes through the human gate. The autonomous disruptive actions are reversible: source blocks and PLC-state restores, at the same rate on both detectors.

### 6. Clock skew between zones

Each zone was delayed by 0 to L seconds against the others.

- Split-Fusion+Inv loses 0.4 attacks at L = 2 s and 0.6 at L = 10 s.
- Non-inferiority to Central under skew is not shown. At 2 s the lower CI bound is −1.0, exactly on the margin.
- A deployment therefore needs zone clocks synchronised to about 2 s or better.

### 7. Encoder family: Transformer autoencoders

Post-hoc, secondary ([`DESIGN.md`](DESIGN.md) §14, model and reading rule fixed before the code; [`ZFL/results/transformer_summary.md`](ZFL/results/transformer_summary.md), scripts `28_transformer.py`, `29_transformer_stats.py`). Every LSTM autoencoder, the central one included, was replaced by a one-layer Transformer autoencoder of matching width; zones, fusion loss, thresholds, seeds and tests are unchanged, and the embedding sent over the conduit is still 8 floats.

| variant (Transformer) | Central | Zone-Local | Zone-Local+Inv | Split-Fusion | Split-Fusion+Inv |
|---|---|---|---|---|---|
| attacks detected (of 36) | 30.2 | 24.2 | 28.2 | 28.2 | 29.6 |
| eTaF1 | 0.625 | 0.411 | 0.531 | 0.526 | **0.653** |

- **The fusion gain replicates:** Split-Fusion − Zone-Local = +4.0 [+1.2, +7.2], attack-level permutation p = 0.020.
- **Non-inferiority to Central does not replicate:** Split-Fusion+Inv − Central = −0.6 [−2.8, +1.8]; the lower bound is below the −1 margin. The difference is not significant (p = 0.75), so parity is not shown rather than refuted. The central Transformer is about one attack stronger than the central LSTM.
- The parity claim of section 1 therefore holds for the LSTM family only.

### 8. Zone partition and a second plant (HAI 20.07)

Post-hoc, secondary ([`DESIGN.md`](DESIGN.md) §15, criteria fixed before the code; addendum §15.D; [`ZFL/results/partition_summary.md`](ZFL/results/partition_summary.md), [`ZFL/results/hai_summary.md`](ZFL/results/hai_summary.md), [`ZFL/results/hai_extra_summary.md`](ZFL/results/hai_extra_summary.md); scripts `30_hai.py` to `33_hai_extra.py`).

**Partition ablation (SWaT).** The five stage zones were replaced by five random tag groups of the same sizes (learned scores only, no invariants).

| at 1 FA/h | stage zones | random groups (mean of 5) |
|---|---|---|
| Zone-Local | 19.6 | 19.4 |
| Split-Fusion | 24.6 | 20.0 |
| fusion gain | +5.0 (p = 0.0005) | +0.5 (p = 0.63) |

- Contrast stage − random = +4.5 [+1.8, +7.4], p = 0.003: **the zone partition matters** (DESIGN 15.B3 reading rule).

**HAI 20.07** (51 tags, 38 attacks, zones = boiler, turbine, water treatment, HIL simulator; no invariants, so no +Inv variants and no response chain).

| at 1 FA/h | Central | Zone-Local | Split-Fusion | Frozen-Fusion |
|---|---|---|---|---|
| detected, pre-registered rule (of 38) | 31.8 | 36.0 | 38.0* | 36.6 |
| detected, monotone-branch rule | 29.2 | 35.8 | 35.4 | 36.6 |
| share of normal time in alarm (monotone) | 0.08 | 0.29 | 0.08 | 0.33 |
| eTaF1 (monotone) | 0.577 | 0.470 | **0.628** | 0.403 |

\* In alarm for all test-period normal time in every seed (alarm merging; eTaF1 = 0).

- Under the pre-registered rule the fusion gain **does not replicate** (+2.0, p = 0.25) and the effect of the gradients is not shown (+1.4, p = 0.50). The Split-Fusion point there is degenerate, so the monotone-branch reading was added in a dated entry (§15.D) before further analysis.
- Monotone rule: Split-Fusion = Zone-Local in attacks (−0.4, p = 0.63) with less than a third of the alarm time, and +6.2 [+2.2, +10.8] over Central (p = 0.009). Localisation is worse with the fusion (0.83 vs 1.00 for Zone-Local).
- Zone outage (monotone, 1 FA/h): 3.0 / 6.2 / 3.8 / 0 attacks lost for boiler / turbine / water treatment / simulator. Inversion R² (clipped at 0): 0.51 / 0.24 / 1.00 / 0.79.

### 9. WADI case study

WADI has 14 attacks and no invariants. Split-Fusion − Zone-Local is +1.6 (p = 0.115), so H1 is not met on WADI. The comparison with Central depends on how alarms are merged at the operating point, so WADI counts as a hint only.

### 10. Additional analyses (DESIGN 16)

Added after the main results to check points they left open; protocols fixed in [`DESIGN.md`](DESIGN.md) §16 before any code, outcomes in §16.G and §16.H. Scripts `34_calibration.py` to `39_followup_checks.py`.

**Operating-point calibration.** The main tables set the threshold multiplier on test-period normal operation (P0). It was re-set with four other rules: m = 1 (P1), validation normal (P2), the 6 h recalibration window (P3) and leave-one-day-out over the six calendar dates of the attack week (P4) ([`calib_summary.md`](ZFL/results/calib_summary.md), [`calib_hai_summary.md`](ZFL/results/calib_hai_summary.md)).

| at 1 FA/h, SWaT | P0 | P4 (leave one day out) |
|---|---|---|
| Split-Fusion − Zone-Local (H1) | +4.0 [+1.6, +6.8], p = 0.002 | +3.6 [+1.2, +6.4], p = 0.012 |
| Split-Fusion+Inv − Central (non-inferiority, margin −1) | 0.0 [−0.8, +1.0]: holds | 0.0 [−1.4, +1.6]: does not hold |

- P1 to P3 reach 3 to 5 FA/h on the test period; there the fusion gain over Zone-Local disappears (+0.4, +0.2, −1.4).
- The pre-registered tag-mean condition of H1 (DESIGN 5.5) is not met: +1.0, p = 0.71 (P4: +1.2, p = 0.65).
- HAI 20.07: the protocols agree within 1.8 attacks.

**Statistics robustness** ([`stat_robustness.md`](ZFL/results/stat_robustness.md)). H1 at P0 is positive in 4 of 5 seeds; 95% CI clustered by date [+1.2, +7.2], by stage [+0.8, +7.2], two-level bootstrap [+1.0, +7.6].

**Leakage attackers** ([`leakage_ext_summary.md`](ZFL/results/leakage_ext_summary.md)). Gradient boosting and a 5-window temporal MLP add at most +0.04 R² over the MLP inverter. The on/off or open/closed state of the 12 actuators is recovered from the embeddings with balanced accuracy 0.82 to 1.00.

**Packet loss and compute** ([`packet_loss_summary.md`](ZFL/results/packet_loss_summary.md), [`compute_cost.json`](ZFL/results/compute_cost.json)). Losing each zone message with probability q = 0.01 / 0.05 / 0.10 per window loses no attack (29.2 of 36) and raises FA/h from 0.94 to 1.08. Zone models have about 11k parameters, the fusion 9.2k, Central 50.5k; each runs in under 1 ms per window on one CPU thread.

**Response-chain latency** ([`chain_latency.md`](ZFL/results/chain_latency.md)). Median, Central vs Split-Fusion+Inv: first alarm 9 s vs 5.5 s, first response 43 s vs 7 s. Chain processing is 14 ms per decision (p99 59 ms). The chain is evaluated offline on recorded data.

**Follow-up checks** ([`followup_summary.md`](ZFL/results/followup_summary.md), DESIGN §16.H, exploratory). With tag-mean aggregation the invariants alone take Zone-Local from 22.0 to 27.8 attacks (−1.4 vs Central, p = 0.50), and the fusion adds +1.6 (p = 0.25), not shown. The +0.14 eTaF1 fusion gain also holds under max aggregation only (tag-mean: +0.024 and −0.005). The later SWaT campaigns A10 and A11 lie a median 1.23 and 1.26 sd from the 2015 training data, against 0.10 for 2015 test-period normal operation.

## Paper tables and figures

Each table and figure of the paper maps to one script and one result file. Run the scripts from `ZFL/`; result files are in [`ZFL/results/`](ZFL/results). [`ZFL/results/INDEX.md`](ZFL/results/INDEX.md) lists the script behind every result file.

| paper item | content | script(s) | result file(s) |
|---|---|---|---|
| Table (related work matrix) | comparison with prior work | none (literature) | none |
| Fig. (architecture) | zones, conduit, fusion, response chain | `22_paper_figures.py` | `docs/figures/fig_architecture.png` |
| Table (conduit) | what crosses the conduit, bytes per window | `19_comm_cost.py` | `comm_cost.md`, `comm_cost.json` |
| Table (invariants) | intra-zone and cross-zone invariants | none (configuration) | `GRAD-RL/knowledge/swat/invariants.yaml`, `ZFL/configs/zones_swat.yaml` |
| Table (variants) | the six detection variants | none (definition) | [What is compared](#what-is-compared) |
| Table (fixed before the runs) | protocol entries and their dates | none | [`DESIGN.md`](DESIGN.md) |
| Table (hypotheses) | H1 to H5 outcomes | `23_attack_level_stats.py`, `09_resilience_stats.py` | `attack_level_stats.md`, `resilience_summary.md`, `resilience_d16_summary.md` |
| Fig. (operating curves) | attacks detected against FA/h | `02_baseline_stats.py`, `05_vertical_stats.py`, `22_paper_figures.py` | `baselines_summary.md`, `vertical_summary.md`, `vertical_d16_summary.md` |
| Table (detection) | detection and localisation at 1 FA/h | `02_baseline_stats.py`, `05_vertical_stats.py`, `23_attack_level_stats.py` | as above, `attack_level_stats.md` |
| Table (calibration) | operating-point rules P0 to P4 | `34_calibration.py`, `35_stat_robustness.py` | `calib_summary.md`, `calib_hai_summary.md`, `stat_robustness.md` |
| Table (eTaPR) | range-based scores | `26_etapr.py` | `etapr_summary.md` |
| Fig. (attack matrix) | per-attack detection | `22_paper_figures.py` | `vertical_seed*.json` |
| Table (encoder family) | Transformer autoencoders | `28_transformer.py`, `29_transformer_stats.py`, `26_etapr.py --family T` | `transformer_summary.md` |
| Table (partition and HAI) | random partitions, HAI 20.07 | `30_hai.py` to `33_hai_extra.py` | `partition_summary.md`, `hai_summary.md`, `hai_extra_summary.md` |
| Fig. (resilience) | zone outage, falsified zone, inversion | `08_resilience.py`, `09_resilience_stats.py`, `22_paper_figures.py` | `resilience_summary.md`, `resilience_d16_summary.md` |
| Table (response chain) | GRAD-RL chain, Central against Split-Fusion+Inv | `07_chain_compare.py`, `24_rq7_table.py`, `27_chain_actions.py`, `38_chain_latency.py` | `rq7_5seed_table.md`, `RQ7_chain.md`, `chain_actions.md`, `chain_latency.md` |
| FL ablation (text and README figure) | cross-campaign FL configurations | `run_phase8_fl.py`, `20_fl_compact.py`, `21_fl_ablation_stats.py` | `phase8_fl_summary.md`, `phase8_fl_selection.json` |

`22_paper_figures.py` writes the paper figures to `paper/figures/`, a folder that is not part of this repository; the PNG copies used in this README are in `docs/figures/`. The supplementary tables of the paper are built from the same result files.

## Repository layout

```
DESIGN.md        protocol fixed before the runs, hypotheses, dated corrections (sections 1-16)
ZFL/             zone-partitioned and cross-campaign FL package (this work)
  zfl/           zones.py       zone partition, access to GRAD-RL
                 baselines.py   B0 / B1 / B2 evaluation
                 vertical.py    M, M+inv, M-frozen (split learning, masked-zone prediction)
                 horizontal.py  FedAvg / FedProx / FedPer per zone
                 l3_chain.py    GRAD-RL chain on top of M+inv
                 sites.py       SWaT A10 / A11 loader
                 extra.py       A12 and CISS 2019 loader
                 wadi.py        WADI loader
                 transformer.py Transformer AE variants (DESIGN 14)
                 hai.py         HAI 20.07 loader (DESIGN 15)
  scripts/       numbered pipeline 00-39 plus run_*.sh wrappers (see ZFL/README.md)
  configs/       zones_swat.yaml (zones, conduit signals, impact-label rule, model size)
  results/       per-seed result JSONs and Markdown reports behind every number and figure (FINAL_SUMMARY.md, INDEX.md)
  DATA_HASHES.md SHA-256 checksums of the input data files used
  requirements.txt  pinned packages of the ZFL code
GRAD-RL/         GRAD-RL v2.1 detection and response chain (K1-K4, invariants, rules, gate, XAI)
  gradrl/        library
  knowledge/     plant topology, MITRE ATT&CK for ICS procedures, IFTTT rules, invariants
  configs/       swat.yaml, grfics.yaml
  api/, dashboard/   FastAPI replay server and Streamlit operator dashboard
colab/           notebook used for the Phase 8.3 FL ablation on a Colab GPU
docs/figures/    figures used in this README
docs/make_readme_figures.py   draws fig_overview.png and fig_repo_map.png
requirements-exact.txt        every third-party package used, pinned to the tested version
CITATION.cff, .zenodo.json    citation and archive metadata
```

Not included:
- trained models and run logs (the scripts regenerate them);
- any SWaT, WADI or HAI data (see [Data](#data)).

## Installation

The code was tested with Python 3.13.7, on CPU. CUDA is optional: set `ZFL_DEVICE=cuda`.

```bash
git clone https://github.com/veyselalevcan/zone-partitioned-split-learning-ics.git
cd zone-partitioned-split-learning-ics
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-exact.txt
```

[`requirements-exact.txt`](requirements-exact.txt) pins every third-party package to the version used for the paper (Python 3.13.7): numpy 2.4.2, pandas 3.0.3, scipy 1.17.0, scikit-learn 1.8.0, torch 2.11.0 (CPU build), PyYAML 6.0.3, xgboost 3.2.0, stable-baselines3 2.8.0, gymnasium 1.2.3, networkx 3.6.1, joblib 1.5.3, matplotlib 3.10.8, openpyxl 3.1.5 and psutil 7.2.2. FastAPI, uvicorn, requests and Streamlit are needed only for the optional replay API and dashboard in `GRAD-RL/`. `ZFL/requirements.txt` and `GRAD-RL/requirements.txt` list the packages of each folder separately.

ZFL imports the sibling package `gradrl` from `../GRAD-RL`, so keep both folders side by side. No package is installed with `pip install -e`; the scripts add the paths themselves.

## Data

SWaT and WADI are licensed by iTrust, Centre for Research in Cyber Security, Singapore University of Technology and Design. **They are not redistributed here.** Request them from iTrust; their licence terms apply. HAI 20.07 is published by its authors (Shin et al., USENIX CSET 2020) and is not redistributed here either.

By default the code expects a folder `data/` next to the repository folder:

```
<parent>/
  zone-partitioned-split-learning-ics/   this repository
  data/
    SWaT_Dataset_Normal_v1.csv           SWaT 2015 normal (A1)
    swat2015/SWaT_Dataset_Attack_v0.csv  SWaT 2015 attack, converted from the official xlsx
    WADI_14days_new.csv                  WADI A1 (2017) normal
    WADI_attackdataLABLE.csv             WADI A1 (2017) attack
    itrust/
      swat_tag_map_2015_2019plus.csv     tag map from the 2015 names to the 2019+ names
      SWaT_A10_Dec2023/                  SWaT A10 historian export
      SWaT_A11_Feb2026/                  SWaT A11, one CSV per day
      SWaT_A12_Mar2026/                  SWaT A12 and its attack list
      CISS2019_A1/                       CISS 2019 and its attack list
    hai-20.07/                           HAI 20.07: train1.csv, train2.csv, test1.csv, test2.csv
```

| data | set in | override |
|---|---|---|
| SWaT 2015 normal and attack CSV | `GRAD-RL/configs/swat.yaml` (`normal_csv`, `attack_csv`, relative to `GRAD-RL/`) | edit the YAML |
| WADI A1 (2017) | `ZFL/zfl/wadi.py` | `ZFL_DATA` (the `data/` folder) |
| SWaT A10, A11, A12, CISS 2019, tag map | `ZFL/zfl/sites.py` (`ITRUST`, also used by `extra.py` and `13_extra_labels.py`) | `ZFL_ITRUST`, else `$ZFL_DATA/itrust` |
| HAI 20.07 (public release by its authors) | `ZFL/zfl/hai.py` | `ZFL_HAI`, else `$ZFL_DATA/hai-20.07` |

The tag map `swat_tag_map_2015_2019plus.csv` (columns `tag2015`, `tag2019plus`) renames the columns of the later SWaT releases to the 2015 tag names; build it from the tag lists that iTrust ships with each release. [`ZFL/DATA_HASHES.md`](ZFL/DATA_HASHES.md) gives the SHA-256 checksums of the SWaT 2015 and HAI 20.07 files used, so you can check that your copies match.

The attack labels are derived from the official attack lists:
- SWaT attack catalogue: `GRAD-RL/scripts/00_prepare_swat.py`
- cross-stage labels: `ZFL/scripts/00_cross_stage_labels.py`
- A12 and CISS 2019 labels: `13_extra_labels.py`
- WADI labels: `15_wadi_labels.py`

## How to reproduce

Run the scripts from the `ZFL/` folder in this order. Each script's arguments, output files and phase are listed in [`ZFL/README.md`](ZFL/README.md).

```bash
cd ZFL
python scripts/00_cross_stage_labels.py
for s in 42 43 44 45 46; do
  python scripts/01_baselines.py --seed $s         # B0, B1, B2
  python scripts/04_vertical.py  --seed $s         # M, M+inv, M-frozen
done
python scripts/02_baseline_stats.py
python scripts/05_vertical_stats.py
bash scripts/run_rq7_seeds.sh                      # GRAD-RL chain on M+inv (RQ7)
bash scripts/run_phase5.sh                         # resilience and leakage (H3-H5)
bash scripts/run_phase6.sh                         # cross-campaign FL, Phase 6 setting
python scripts/run_phase8_fl.py --configs L,C0,C1,C2,C3,C4,C5   # FL ablation (GPU recommended)
python scripts/run_phase8_fl.py --select           # choose C* on validation loss, then run C*-fedper
python scripts/20_fl_compact.py && python scripts/21_fl_ablation_stats.py
bash scripts/run_wadi.sh                           # WADI case study
python scripts/19_comm_cost.py
python scripts/23_attack_level_stats.py            # attack-level permutation tests, Holm
for s in 42 43 44 45 46; do for L in 2 10; do
  python scripts/25_clock_skew.py --seed $s --lag $L   # clock-skew sensitivity
done; done
python scripts/25_clock_skew.py --summary
for s in 42 43 44 45 46; do python scripts/26_etapr.py --seed $s; done
python scripts/26_etapr.py --summary               # eTaPR (DESIGN 13.1)
python scripts/27_chain_actions.py                 # chain actions by type (DESIGN 13.2)
for s in 42 43 44 45 46; do
  python scripts/28_transformer.py --seed $s      # Transformer AE variants (DESIGN 14)
  python scripts/26_etapr.py --seed $s --family T
done
python scripts/29_transformer_stats.py && python scripts/26_etapr.py --summary --family T
for s in 42 43 44 45 46; do                         # partition ablation and HAI (DESIGN 15)
  python scripts/31_partition.py --seed $s --partition stage
  for r in 1 2 3 4 5; do python scripts/31_partition.py --seed $s --partition $r; done
  python scripts/30_hai.py --seed $s
  python scripts/33_hai_extra.py --seed $s
done
python scripts/32_hai_partition_stats.py && python scripts/33_hai_extra.py --summary
for s in 42 43 44 45 46; do                         # additional analyses (DESIGN 16)
  python scripts/34_calibration.py --seed $s
  python scripts/34_calibration.py --seed $s --hai
  python scripts/36_leakage_ext.py --seed $s
  python scripts/37_packet_loss.py --seed $s
done
python scripts/34_calibration.py --summary && python scripts/34_calibration.py --summary --hai
python scripts/35_stat_robustness.py
python scripts/36_leakage_ext.py --summary
python scripts/37_packet_loss.py --compute && python scripts/37_packet_loss.py --summary
python scripts/38_chain_latency.py
python scripts/39_followup_checks.py --drift
for s in 42 43 44 45 46; do python scripts/39_followup_checks.py --seed $s; done
python scripts/39_followup_checks.py --summary
cd .. && python ZFL/scripts/22_paper_figures.py    # figures (written to paper/figures/)
```

## Runtime and hardware

- All detection, resilience, chain and statistics runs used one Windows machine with 8 GB RAM, on CPU, one job at a time. The full Phase 2–7 runs and the 5-seed re-runs took several days in total.
- The cross-campaign FL ablation (Phase 8.3: L, C0 to C5, C\*, C\*-fedper, 5 seeds, 2 data levels) ran on a Google Colab T4 GPU through [`colab/phase8_fl.ipynb`](colab/phase8_fl.ipynb) and `ZFL/scripts/run_phase8_fl.py`. Set `ZFL_DEVICE=cuda` to use a GPU locally.
- The WADI and HAI loaders read large CSV files; 8 GB RAM is enough because they read only the needed columns, as float32.
- In operation each zone model (about 11k parameters) and the fusion model (9.2k) run in under 1 ms per window on one CPU thread ([`ZFL/results/compute_cost.json`](ZFL/results/compute_cost.json)).
- Seeds 42 to 46 are passed with `--seed`. GPU runs can differ from CPU runs in the last digits.

## Limitations

- The equal-FA/h tables use an operating point set on test-period normal operation. Under leave-one-day-out calibration the fusion gain holds but the parity with Central does not, and at the 3 to 5 FA/h reached by validation-based rules the fusion gain disappears (section 10).
- There is one main dataset: SWaT 2015, with 36 attacks. WADI is a 14-attack case study without invariants. HAI 20.07 is a secondary check without invariants; on it the fusion gain did not replicate under the pre-registered rule.
- Random partitions removed the fusion gain, but other physically meaningful partitions (for example from an IEC 62443-3-2 risk assessment) were not tested.
- FA/h counts alarm onsets, so merged alarms can hide near-permanent alarming. For this reason `on_share` is reported next to it.
- The main results use LSTM autoencoders. A Transformer autoencoder reproduced the fusion gain but not the parity with Central; convolutional and graph-based detectors were not tested.
- No adaptive attacker was tested. The inversion attackers are an MLP of one size, gradient boosting and an MLP over five consecutive embeddings; larger sequence models were not tried.
- The K4 response environment is replay-calibrated: the recorded data cannot react to actions.
- Cross-campaign FL was tested only between campaigns of one testbed with the same zone structure; federation across independent plants is untested.

## Citation

The paper is submitted to the IEEE Open Journal of the Industrial Electronics Society. Until it is published, please cite this repository. Version 1.0.0 (commit 69f7853) is archived on Zenodo: [10.5281/zenodo.24684448](https://doi.org/10.5281/zenodo.24684448); the DOI [10.5281/zenodo.24684447](https://doi.org/10.5281/zenodo.24684447) always resolves to the latest version. [`CITATION.cff`](CITATION.cff) holds the same data, and GitHub shows it under "Cite this repository".

```bibtex
@misc{alevcan2026zonesplit,
  author       = {Alevcan, Veysel and Mateus-Coelho, Nuno and Campos, Lu\'{i}s Miguel},
  title        = {Zone-Partitioned Split Learning for Anomaly Detection in Industrial Control Systems:
                  A Protocol-Fixed Evaluation of Detection, Resilience and Leakage},
  year         = {2026},
  version      = {1.0.0},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24684448},
  howpublished = {\url{https://github.com/veyselalevcan/zone-partitioned-split-learning-ics}},
  note         = {Submitted to IEEE Open Journal of the Industrial Electronics Society}
}
```

Authors:
- Veysel Alevcan, COPELABS, ECATI, Lusófona University, Lisbon, Portugal, and PDMFC SA, Lisbon, Portugal (corresponding author)
- Nuno Mateus-Coelho, COPELABS, FCNET, Lusófona University, Porto, Portugal, and CTS-UNINOVA, Universidade NOVA de Lisboa, Portugal
- Luís Miguel Campos, COPELABS, ECATI, Lusófona University, Lisbon, Portugal, and PDMFC SA, Lisbon, Portugal

## Publications

**This work**

| | Status | Link |
|---|---|---|
| V. Alevcan, N. Mateus-Coelho and L. M. Campos, "Zone-Partitioned Split Learning for Anomaly Detection in Industrial Control Systems: A Protocol-Fixed Evaluation of Detection, Resilience and Leakage" | submitted to IEEE Open Journal of the Industrial Electronics Society | will be added on publication |
| Code, protocol and per-seed results | this repository | [github.com/veyselalevcan/zone-partitioned-split-learning-ics](https://github.com/veyselalevcan/zone-partitioned-split-learning-ics) |

**Data sets used**

- SWaT and WADI: J. Goh *et al.*, "A Dataset to Support Research in the Design of Secure Water Treatment Systems," CRITIS 2016; C. M. Ahmed *et al.*, "WADI: A Water Distribution Testbed for Research in the Design of Secure Cyber Physical Systems," CySWATER 2017. Available from [iTrust, SUTD](https://itrust.sutd.edu.sg/) on request.
- HAI 20.07: H.-K. Shin *et al.*, "HAI 1.0: HIL-based Augmented ICS Security Dataset," USENIX CSET 2020, [presentation page](https://www.usenix.org/conference/cset20/presentation/shin).

**Related work by the authors**

- V. Alevcan *et al.*, "A Decentralized Federated WGAN-GP Framework for Anomaly Detection in Industrial Control Systems," *IEEE Access*, vol. 14, pp. 94646–94667, 2026. doi: [10.1109/ACCESS.2026.3704897](https://doi.org/10.1109/ACCESS.2026.3704897)
- V. Alevcan *et al.*, "Communication-Efficient Federated Anomaly Detection Across the IT/OT DMZ: A Deployment Architecture for Industrial Control Systems," in *Proc. IEEE ETFA*, 2026, pp. 1–6. doi: [10.1109/ETFA68377.2026.11725204](https://doi.org/10.1109/ETFA68377.2026.11725204)
- V. Alevcan *et al.*, "GRAD-RL: Autonomous Cyber-Physical Defense for Industrial Control Systems via Graph-Augmented Hybrid AI and MITRE ATT&CK-Aligned Threat Classification," submitted to *IEEE Access*, under review. Code: [github.com/veyselalevcan/GRAD-RL-Autonomous-Cyber-Physical-Defense-for-ICS](https://github.com/veyselalevcan/GRAD-RL-Autonomous-Cyber-Physical-Defense-for-ICS)

## Funding

This work was funded by the European Commission Marie Skłodowska-Curie Actions (MSCA) under Grant Nos. 101183162 (ANTIDOTE) and 101131292 (AIAS), and by the European Union's Horizon Europe research and innovation programme under Grant No. 101168490 (RECITALS). The RECITALS project is supported and managed by the European Cybersecurity Competence Centre (ECCC).

## License

The code is released under the [MIT License](LICENSE). The SWaT, WADI and HAI datasets are not covered by this license; their own licence terms apply.

## Contact

Veysel Alevcan: veysel.alevcan@pdmfc.com
