# FL-WGAN-GP-GRAD-RLv2: status report for an external reviewer (2026-11-04, 18:45)

This report collects everything run so far: the primary results of Phases 0–7 and the partial results of Phase 8 (the ablation / sensitivity study). It closes with what is still open and why. It was written so that someone new to the project can analyse it.

Interim status:
- Phase 8 is **not finished**.
- Numbers marked *interim* can still change when the missing runs are added.
- Nothing in this report was tuned on test attacks.

---

## 1. What the project is

**Context.** The thesis builds a cyber-defence chain for industrial control systems (ICS), called GRAD-RL v2.1 (published, frozen). It has these levels:
- L1: data;
- L2/K1: an LSTM autoencoder anomaly detector (K1) over all plant tags;
- K2: technique classification;
- K3: a risk score;
- K4: a PPO response policy;
- L3: the live chain.

This project, FL-WGAN-GP-GRAD-RLv2, asks whether the **central** K1 detector can be replaced by **federated** detection, without losing detection quality at the same false-alarm rate.

**Two federated settings:**

1. **Vertical, inside one plant (main contribution).**
   - The plant is split into IEC 62443 *zones*. SWaT has 6 process stages, grouped as Z1, Z2, Z3, Z4 and Z56.
   - Each zone owns its tags and trains a small LSTM autoencoder: hidden 32, latent d = 8.
   - **M** is split learning. Each zone sends only its embedding h_z (d floats per second) to a fusion model F. F returns a prediction p_z, and every zone gets an anomaly score s_z and a contribution score c_z.
   - **M+inv** adds 4–9 explicit conduit invariants, i.e. mass-balance checks between stages.
   - The baselines are below.

   | variant | what it is |
   |---|---|
   | B0 | central K1 over all tags (the v2.1 reference) |
   | B1 | zone autoencoders only, no exchange |
   | B2 | B1 + cross-zone invariants |
   | M-frozen | zone encoders frozen, only F trained (the "Decoupled VFL" design) |
   | `-mean` suffix | aggregation of zone scores by tag-weighted mean instead of max |

2. **Horizontal, across plants (RQ6).**
   - Per-zone FedAvg between the SWaT 2015 site and two SWaT 2019 sites, A10 (Dec 2023, about 50 k training windows) and A11 (about 7 k).
   - The question is whether a site with little normal data (4 h or 16 h) gains from federation.
   - **FedPer** keeps the output layer personal.

**Data.**
- SWaT 2015: 36 attacks, the main dataset.
- WADI A1: 14 attacks, used as a case study. It has no invariants and no documented target list.

**Evaluation protocol (fixed in `DESIGN.md` before any result):**
- Thresholds are calibrated on validation normal only.
- Each variant gets an *operating curve*: threshold multipliers m in geomspace(0.5, 32, 25) and persistence k = 6 of n = 10.
- Variants are compared at **equal false alarms per hour (FA/h)**: 0.5, 1 and 2 FA/h. "Detected at 1 FA/h" means the most detections among curve points with FA/h ≤ 1.
- Per-attack differences are tested with pooled McNemar (exact). Differences get bootstrap 95 % CIs.
- Seeds: 42–44 for Phases 2–7; 42–46 for Phase 8.
- Everything ran on CPU on one 8 GB laptop, except the Phase 8.3 FL ablation, which ran on a Colab T4 GPU.

Research questions:

| RQ | question |
|---|---|
| RQ1 | Does vertical FL (M) detect cross-stage attacks as well as central K1? |
| RQ2 | What is lost with zone-local detection only? |
| RQ3 | Localisation: which zone is attacked? |
| RQ4 | Resilience: zone dropout and falsified zones |
| RQ5 | Privacy of the zone embeddings |
| RQ6 | Does cross-plant FL help a data-poor site? |
| RQ7 | Does the full GRAD-RL chain keep its response quality on top of M+inv? |

---

## 2. Primary results (Phases 0–7, 3 seeds, unchanged)

Full text: `FINAL_SUMMARY.md`.

| hypothesis (criterion fixed before results) | SWaT 2015 | WADI (case study) |
|---|---|---|
| H1: M − B1 ≥ +3 at 1 FA/h, p < 0.05 | met (+4.7, p < 0.001) | not met (+2.3, p = 0.09) |
| H1: M ≥ B0 − 1 at 1 FA/h | M not met (−5.0); **M+inv met (−0.3)** | not met under the fixed rule |
| H1: localisation M − B1 > 0 | met (+0.12) | not met |
| H2: localisation M > central K1 | not met | not met |
| H3: graceful degradation with one zone offline | met in 12 of 15 cases | – |
| H4: the falsified zone is ranked first by c_z in ≥ 70 % of cases | not met (0.56 / 0.31) | – |
| H5: embedding inversion R² ≤ 0.5 | not met (Z1 R² 0.98) | – |
| RQ6: cross-plant FL gives a gain | no gain at 4 h / 16 h / full | – |
| RQ7: chain quality kept at the matched operating point | yes for detection and response quality; operator burden mixed | – |

What the thesis can claim from these results:
1. Zone split learning plus explicit conduit invariants (M+inv) reaches central detection at equal FA/h on SWaT and feeds the full chain.
2. The benefit inside a plant is segmentation and resilience, not privacy.
3. Cross-plant FL gives no detection gain.

**The reason for Phase 8.** The negative and borderline results raised one question: are they real, or are they artefacts of
- too few seeds,
- the FA/h metric (alarm merging),
- the FL settings (25 rounds, 1 local epoch), or
- the latent size?

The user approved Phase 8 on 2026-11-03. It has 5 seeds, all ablation items and the communication cost. Its protocol was fixed in `DESIGN.md` §10 before any Phase 8 run.

---

## 3. Phase 8 status at a glance

| item | what | status |
|---|---|---|
| 8.1 | seeds 45, 46 for baselines, vertical, resilience, WADI, horizontal (Phase 6 setting) and the RQ7 chain | **done** |
| 8.2 | alarm-on share (`on_share`) + monotone-branch operating-point rule; saved seed 42–44 models re-evaluated | **done** for baselines, vertical, WADI; horizontal via Colab C0/L |
| 8.3 | FL ablation C0–C5 on Colab GPU, levels 4 h / 16 h, seeds 42–46 | **50 of 70 jobs done** (L, C0, C1 incl. @25/@50, C4, C5). C2: 1 of 10. C3: 0 of 10. C* selection and C*-fedper not run |
| 8.4 | zone latent d = 16 | **failed (out of memory)**, to rerun |
| 8.5 | communication cost | script done; numbers below are from the first run and will be refreshed at the end |
| report | `Phase8_ablation.md` | not written; this file is the interim version |

---

## 4. Phase 8.1: five seeds (42–46), SWaT 2015

Source files:
- `baselines_summary.md`, `vertical_summary.md`, `resilience_summary.md`, `horizontal_summary.md`, `wadi_summary.md`. All were regenerated on 2026-11-04 over 5 seeds.
- The 3-seed versions are in git (commit c827f15) and in `bak_phase8/`.

### 4.1 Detection at equal FA/h (detected of 36, mean ± sd over 5 seeds)

| point | B0 | B1 | B2 | M | M+inv | M-frozen | M+inv-mean |
|---|---|---|---|---|---|---|---|
| 0.5 FA/h | 28.8 ± 0.4 | 18.6 ± 0.5 | 25.8 ± 0.4 | 22.6 ± 1.9 | 27.8 ± 1.2 | 18.6 ± 0.5 | 27.8 ± 0.7 |
| 1 FA/h | 29.2 ± 0.7 | 20.8 ± 1.9 | 27.0 ± 0.9 | 24.8 ± 2.3 | 29.2 ± 1.3 | 20.8 ± 1.9 | 29.4 ± 1.0 |
| 2 FA/h | 30.4 ± 0.5 | 29.2 ± 2.9 | 31.2 ± 1.5 | 28.6 ± 1.4 | 30.6 ± 1.0 | 29.2 ± 2.9 | 30.2 ± 0.4 |

Key paired comparisons at 1 FA/h (5 seeds; 3-seed value in brackets):

| comparison | difference [95 % CI] | McNemar (ref-only / new-only) |
|---|---|---|
| M − B1 | +4.0 [+1.6, +6.8] (3 seeds: +4.7) | 1/21, p < 0.001 |
| M − B0 | −4.4 [−7.8, −1.4] (−5.0) | 25/3, p < 0.001 |
| M+inv − B0 | **+0.0 [−0.8, +1.0]** (−0.3) | 3/3, p = 1.0 |
| M+inv − B1 | +8.4 [+4.2, +13.0] | 0/42, p < 0.001 |
| M-frozen − B1 | +0.0 | 0/0 |
| B1 − B0 | −8.4 [−13.4, −4.0] | 44/2, p < 0.001 |

Zone localisation (paired, attacks detected by both):

| comparison | difference [95 % CI] |
|---|---|
| M − B1 | +0.10 [+0.03, +0.18] (3 seeds: +0.12) |
| M − B0 | −0.06 [−0.13, +0.02] |
| M-frozen − B0 | −0.22 [−0.31, −0.13] |

**Reading.**
- Every 3-seed conclusion holds with 5 seeds.
- H1 as written (on M alone) stays not met: M − B0 is −4.4.
- M+inv now matches B0 exactly at 1 FA/h (+0.0, p = 1.0).
- Split learning recovers about half of the zone-local loss: M − B1 +4.0, while B1 − B0 is −8.4.
- Frozen encoders recover nothing.
- All cross-zone attacks (17) are detected by every variant at the default threshold; the losses are on intra-zone attacks.

### 4.2 Resilience (RQ4/RQ5, 5 seeds)

**D8, one zone offline (H3).**
- Holds in **20 of 25** zone × seed cases (3 seeds: 12 of 15).
- In every exception one attack more is lost than the "evidence only in that zone" bound: #34 and #21 with Z1 offline, #17 with Z3 offline.
- 1–6 attacks are lost per zone, mostly the ones whose evidence lies only in that zone.

**D9, falsified zone (H4).** The falsified zone is ranked first by c_z in:
- 0.55 of cases for spoofing,
- 0.30 of cases for replay.

H4 needs 0.70, so it is **not met**. A replay does not hide attacks: on the replay attack set, detection goes from 17–20 (full) to 21 in every seed, because the mass-balance invariants catch it.

**D10, embedding inversion (H5).**

| noise k | Z1 R² | other zones |
|---|---|---|
| 0 | 0.98 | 0.11–0.73 |
| 2 | 0.57 | – |

A 10 % attacker gets about the same R². H5 is **not met**: the zone embeddings leak the zone signals.

### 4.3 Horizontal FL, Phase 6 setting (C0), CPU, 5 seeds

FedAvg − local at 1 FA/h:

| level | difference [95 % CI] | p |
|---|---|---|
| full | +0.2 [−0.4, +0.8] | 1.0 |
| 16 h | −0.6 [−1.6, 0] | 0.51 |
| 4 h | −1.2 [−3.2, 0] | 0.07 |

At 2 FA/h the effect is mixed: full −2.8 (p = 0.001), 16 h +2.0 (p = 0.013).

FedPer − FedAvg at 4 h, 1 FA/h: +1.2 (p = 0.031). FedPer restores the window FPR of local training (0.07 vs 0.29) and the zone accuracy (0.81 vs 0.67).

RQ6 ("no gain from FL") holds with 5 seeds.

### 4.4 WADI case study, 5 seeds

At 1 FA/h:

| comparison | difference [95 % CI] | p |
|---|---|---|
| M − B1 | +1.6 [−0.2, +3.4] | 0.115 (H1 not met, as with 3 seeds) |
| M − B0 | −5.8 | < 0.001 |

But see §5: the WADI B0 point is an alarm-merging artefact.

### 4.5 RQ7 chain, M+inv seeds 45 and 46 (v2.1 PPO)

The matched multiplier m* (K1 onsets on attack-period normal equal to B0's) is 2.25 for both seeds.

| | B0 | s45 m=1 | s45 m*=2.25 | s46 m=1 | s46 m*=2.25 | seeds 42–44 at m* |
|---|---|---|---|---|---|---|
| detection, all 36 | 0.86 | 0.92 | 0.86 | 0.89 | 0.81 | 0.83–0.89 |
| appropriate response | 1.00 | 0.97 | 0.97 | 1.00 | 1.00 | 0.97–1.00 |
| median response delay s | 43 | −13.5 | 11 | −11.5 | 5 | 5–8 |
| false incidents / day | 51.2 | 115.6 | 38.6 | 130.2 | 44.3 | 39–47 |
| disruptive actions / day | 81.9 | 260.1 | 62.1 | 280.4 | 72.3 | 57–123 |
| human requests / day | 3.7 | 9.2 | 6.9 | 7.2 | 7.2 | 8.7–8.9 |
| alarm time share on normal | 0.03 | 0.26 | 0.04 | 0.20 | 0.05 | 0.04–0.08 |

**Reading.**
- Over 5 seeds, at the matched point, detection and appropriate response stay close to B0.
- Response is faster.
- False incidents are below B0 in all 5 seeds.
- Disruptive actions are below B0 in 3 of 5 seeds (42, 45, 46).
- Human requests are above B0 in all 5 seeds.
- At the default threshold (m = 1) operator burden is 2–3 × B0.

Open point: the per-attack McNemar vs B0 at m* for seeds 45/46 is not yet computed. Only the m = 1 pairing exists: seed 45 gained #14 and #34; seed 46 gained #34; no losses.

---

## 5. Phase 8.2: alarm-on share and the monotone-branch rule

**Why.** FA/h counts alarm *onsets*. At low thresholds alarms merge into long on-periods, so FA/h can be low while the detector is almost always in alarm.

**What was done.**
- Every curve point now also stores `on_share`: the share of test-normal windows in alarm.
- A second, pre-registered rule takes the best point only on the "monotone branch" of the curve: multipliers at or above the FA/h peak, so no merged alarms.

Detected / on_share at 1 FA/h, 5 seeds:

| dataset | variant | primary rule: detected | primary rule: on_share | monotone rule: detected | monotone rule: on_share |
|---|---|---|---|---|---|
| SWaT | B0 | 29.2 | 0.012 | 29.2 | 0.012 |
| SWaT | B1 | 20.8 | **0.111** | 20.8 | 0.111 |
| SWaT | B2 | 27.0 | 0.111 | 27.0 | 0.111 |
| SWaT | M | 24.8 | 0.034 | 24.8 | 0.034 |
| SWaT | M+inv | 29.2 | 0.034 | 29.2 | 0.034 |
| SWaT | M-frozen | 20.8 | 0.111 | 20.8 | 0.111 |
| WADI (of 14) | B0 | 13.0 | **0.558** | **1.4** | 0.003 |
| WADI | B1 | 5.6 | 0.004 | 5.6 | 0.004 |
| WADI | M | 7.2 | 0.115 | 5.4 | 0.004 |
| WADI | M-mean | 13.4 | **0.561** | 4.4 | 0.004 |

**Reading.**
- **SWaT.** Both rules give identical points, so the SWaT results are not affected by alarm merging. B1 and M-frozen are, however, in alarm 11 % of normal time at "1 FA/h", against 1 % for B0 and 3 % for M/M+inv. This is an additional cost of zone-local detection that FA/h hides.
- **WADI.** B0 and M-mean reach their 1 FA/h point by being in alarm 56 % of the time. On the monotone branch:
  - B0 detects only 1.4 of 14;
  - the zone variants detect 4.4–5.6;
  - M − B0 is +4.0.

  The WADI "B0 beats M by 5.8" result is therefore an artefact of the onset-based metric. This confirms the post-hoc analysis in `wadi_monotone.md`, now as a pre-registered secondary rule. WADI remains a case study: 14 attacks, no invariants.

---

## 6. Phase 8.3: FL ablation (RQ6), Colab T4 GPU

**Goal.** Is the RQ6 null result caused by the FL settings?

**Design.** One factor at a time from the Phase 6 setting:

| id | rounds cap / patience | local epochs | client weights | algorithm |
|---|---|---|---|---|
| C0 | 25 / 4 (Phase 6) | 1 | training windows | FedAvg |
| C1 | 100 / 10 | 1 | training windows | FedAvg |
| C2 | 100 / 10 | 3 | training windows | FedAvg |
| C3 | 100 / 10 | 5 | training windows | FedAvg |
| C4 | 100 / 10 | 1 | equal | FedAvg |
| C5 | 100 / 10 | 1 | training windows | FedProx, μ = 0.01 (fixed, not tuned) |

Run details:
- C1 also keeps its best model within the first 25 and 50 rounds (C1@25, C1@50).
- L = local training of the 2015 site only. L and C0 were rerun on Colab so that all compared runs share one runtime.
- Clients: 2015 (12 240 training windows at 4 h, 48 960 at 16 h), A10 (49 985), A11 (7 150).

Raw numbers per seed: `phase8_fl_colab_logs.csv`. They were taken from the job logs in Drive; the full JSON results, with convergence histories and per-site validation loss, are in Drive `FL-WGAN-GP-GRAD-RLv2_colab/results/` and not yet copied to this machine.

**Mean over seeds 42–46** (detected of 36; zone acc. = zone localisation accuracy at the default threshold):

| level | config | @0.5 FA/h | @1 FA/h | @2 FA/h | monotone @1 | zone acc. |
|---|---|---|---|---|---|---|
| 4 h | **L (local)** | 27.6 | **28.6** | 29.2 | 28.6 | **0.82** |
| 4 h | C0 | 27.6 | 27.6 | 30.2 | 27.6 | 0.70 |
| 4 h | C1 | 27.4 | 27.6 | 30.6 | 27.6 | 0.70 |
| 4 h | C1@25 | 27.6 | 27.6 | 30.0 | 27.6 | 0.71 |
| 4 h | C1@50 | 27.4 | 28.0 | 30.4 | 28.0 | 0.72 |
| 4 h | C4 | 27.4 | 27.6 | 30.0 | 27.6 | 0.75 |
| 4 h | C5 | 27.4 | 28.2 | 30.2 | 28.2 | 0.69 |
| 4 h | C2 (seed 42 only) | 29 | 29 | 29 | 29 | 0.67 |
| 16 h | **L (local)** | 27.6 | **28.0** | 29.8 | 28.0 | 0.74 |
| 16 h | C0 | 27.0 | 28.2 | 30.8 | 28.2 | 0.69 |
| 16 h | C1 | 27.2 | 28.4 | 31.6 | 28.4 | 0.73 |
| 16 h | C1@25 | 27.2 | 28.2 | 30.8 | 28.2 | 0.68 |
| 16 h | C1@50 | 27.2 | 28.2 | 30.6 | 28.2 | 0.72 |
| 16 h | C4 | 27.0 | 27.4 | 30.6 | 27.4 | 0.72 |
| 16 h | C5 | 27.4 | 27.6 | 29.6 | 27.6 | 0.78 |

**FL − local at 1 FA/h, per seed (42…46), summed over seeds:**

| level | config | per-seed differences | sum over seeds |
|---|---|---|---|
| 4 h | C0 | −2, +1, −2, −2, 0 | −5 |
| 4 h | C1 | 0, −1, −2, −1, −1 | −5 |
| 4 h | C1@50 | 0, 0, −2, −2, +1 | −3 |
| 4 h | C4 | −2, +1, −2, −2, 0 | −5 |
| 4 h | C5 | −2, +1, −2, 0, +1 | −2 |
| 16 h | C0 | −2, +2, 0, −1, +2 | +1 |
| 16 h | C1 | 0, +1, +1, −1, +1 | +2 |
| 16 h | C4 | 0, −2, 0, −1, 0 | −3 |
| 16 h | C5 | −2, −1, 0, −1, +2 | −2 |

**Interim reading.**
1. **No FL configuration improves on local training** at 0.5 or 1 FA/h. All mean differences lie within about ±1 attack of 36.
   - At 4 h every configuration is at or below local.
   - At 16 h C1 (longer training) is +0.4, which is within noise.
   - The pooled McNemar tests are not yet computed. The confirmatory test is C* vs local.
2. **Longer training does not help.** C1@25, C1@50 and C1 (up to 100 rounds) give the same detection. C1@25 reproduces C0 almost exactly, which is a sanity check: same 25-round budget.
3. **Equal client weights (C4) and FedProx (C5) do not help either.** Equal weights were meant to stop A10 from dominating.
4. **Federation consistently lowers zone localisation at 4 h**: 0.67–0.75 vs 0.82 for local. FedPer restored it in Phase 6.
5. At 2 FA/h FL is mostly slightly above local, by −0.2 to +1.8. This point was not the protocol's primary point, and it has no counterpart at ≤ 1 FA/h.
6. Reproduction check: Colab L / C0 vs the CPU Phase 6 runs. For example, local-4 seed 42 gives 30 vs 30 detected at the default threshold, and FA/h 1.39 vs 1.35. The small differences come from GPU non-determinism.

**Interim conclusion for RQ6:** the "no gain" result is not an artefact of the round budget, client weighting or the FedProx correction. More local epochs (C2/C3) are still missing.

---

## 7. Phase 8.4: latent size d = 16

All three d = 16 jobs for seed 42 failed with `ArrayMemoryError` (360 MiB allocation): baselines B1 d16, vertical M d16 (because the B1 d16 artefact was missing) and resilience D10. The laptop had 0.4 GB of free RAM at the time. Phase 8.4 has no result yet, and the queue was stopped to avoid more failed runs.

---

## 8. Phase 8.5: communication cost (first run; final run pending)

float32, no compression. SWaT, 5 zones.

| variant | operation per day | floats / s | training per run |
|---|---|---|---|
| B0 central | 12.4 MB | 36 | 57.9 MB (raw training data, once) |
| B1 / B2 zone-local | 3.5 / 5.9 MB | 10 / 17 | 0 |
| M (split learning) | 31.4 MB | 91 | ≈ 1.2 GB (upper bound, h_z + gradients) |
| M+inv | 33.9 MB | 98 | ≈ 1.2 GB |
| M d16 | 45.3 MB | 131 | – |
| horizontal FedAvg, per run (5 zones, 3 clients) | – | – | 31–33 MB (about 24 rounds) |

**Reading.** M sends more data in operation than central B0, because the fusion prediction p_z goes back to every zone. Its benefit is therefore segmentation and resilience, not bandwidth. The cost of the C1–C5 runs (up to 100 rounds) will be added from the Colab JSONs.

---

## 9. Threats to validity and caveats

1. **One main dataset.** SWaT 2015 has 36 attacks, so detection differences of 1–2 attacks are within seed noise. WADI is a case study: 14 attacks, no invariants.
2. **FA/h counts onsets.** §5 shows that this can hide near-permanent alarming. `on_share` should be reported next to every FA/h number.
3. **FL ablation runtime.** The 8.3 runs use a GPU and the Phase 2–7 runs use a CPU. 8.3 compares Colab runs only with Colab runs.
4. **Small zone models** (about 11 k parameters each) and a training stride of 5 on SWaT (10 on WADI).
5. **No adaptive attacker** (D9). The inversion attacker uses one MLP size (D10).
6. **The RQ7 PPO policy is v2.1's.** PPO seed variance was measured only for seed 42.
7. Phase 8 is a sensitivity study added after the primary results. Its protocol was fixed before any Phase 8 run, but it is not part of the original pre-registration.

---

## 10. What remains, and why

| # | task | why it is needed | effort |
|---|---|---|---|
| 1 | Finish C2 (9 jobs) and C3 (10 jobs) on Colab GPU when the free GPU quota resets | More local epochs per round is the most common remedy for client drift. Without them the ablation cannot say that "FL settings do not matter" | about 3 h of GPU; needs one Drive approval by the user |
| 2 | Run `run_phase8_fl.py --select`: C* = lowest mean 2015-site validation loss per level, then C*-fedper | The pre-registered confirmatory test is C* vs local, chosen on validation only, not on test results | about 30 min of GPU |
| 3 | Copy the Colab result JSONs from Drive into `results/` and add pooled McNemar / CI for every config vs L, plus convergence curves | The tables above are means from logs; the significance tests and convergence plots need the JSONs | small |
| 4 | Rerun 8.4 d = 16 (B1, M, M+inv, D10 for 5 seeds) with free RAM: close other programs, or run on Colab CPU | Checks whether the choice d = 8 limits M (D2 sensitivity), and whether a larger embedding leaks more (R²) | about 6–8 h on CPU |
| 5 | Per-attack McNemar vs B0 at m* for RQ7 seeds 45/46 | Completes the 5-seed RQ7 table in the same form as seeds 42–44 | small |
| 6 | Rerun `19_comm_cost.py` with all results, including C1–C5 rounds and d = 16 | Final cost / benefit table | small |
| 7 | Write `Phase8_ablation.md` (3- and 5-seed numbers side by side), update `FINAL_SUMMARY.md` and `PLAN.md`, commit | Final reporting; the Phase 2–7 results stay primary | small |

Questions an external reviewer might weigh:
- Should H1 be stated for M+inv rather than M? It was reframed in Phase 3. M+inv meets the B0 criterion with 5 seeds: +0.0 at 1 FA/h.
- Should the thesis report `on_share` as a co-primary metric from now on?
- With RQ6 clearly null, is the cross-plant setting worth more effort? Candidates are a plant with a different operating point, or personalised FL beyond FedPer.

---

## 11. File index

| file | content |
|---|---|
| `DESIGN.md` §5.5, §10 | protocol, hypotheses and Phase 8 design (fixed before runs) |
| `results/FINAL_SUMMARY.md` | Phases 0–7 answers (3 seeds) |
| `results/*_summary.md` | regenerated over 5 seeds on 2026-11-04 |
| `results/RQ7_chain.md`, `results/live_analysis_M_seed*.json`, `results/chain_compare_seed*.json` | chain results |
| `results/WADI_case_study.md`, `results/wadi_monotone.md` | WADI case study |
| `results/phase8_fl_colab_logs.csv` | 8.3 per-seed numbers (from the Colab job logs) |
| Drive `FL-WGAN-GP-GRAD-RLv2_colab/results/horizontal_p8*.json` | 8.3 full results |
| `results/comm_cost.md` | 8.5 (first run) |
| `logs/p8_*.log` | local Phase 8 logs |
