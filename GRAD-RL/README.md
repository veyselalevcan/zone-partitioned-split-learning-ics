# GRAD-RL v2: Graph-Augmented Hybrid AI for Autonomous ICS Cyber Defense

A clean re-implementation of the GRAD-RL chain:

```
telemetry ─► K1 LSTM-AE ─┬─► K2-local ─► K3 attack graph + CVSS 4.0 risk ─► IFTTT rules ─► K4 PPO ─► gate ─► XAI report
             "anomaly?"  │   "which      "how the technique moves over      "because…"     "what to   "autonomous
                         │   technique?"  the plant, cascade, risk 0-10"    + shield       do now"     or human?"
  physics / logic ───────┘
  invariants  "which tank/actuator breaks physics or PLC logic?"
```

* **K1** – LSTM autoencoder trained on normal data only. Per-feature normalised reconstruction
  error gives the culprit sensors; the asset that owns the top culprit is the attack location.
* **Invariant layer** – plant-design checks calibrated on normal data (actuator ⇒ flow, tank mass
  balance, PLC set-point logic). A physics violation points to spoofed measurements (T0856), a
  logic violation to unauthorised commands (T0855); both give an exact location. Robust to the SWaT
  regime change (0.09 % alarm rate on attack-period normal data).
* **K2** – stage-agnostic K2-local (invariant evidence, actuator/sensor share of the K1 error,
  off-mode actuators, …) for SWaT; global XGBoost over window statistics for GRFICS.
  TreeSHAP contributions explain each classification.
* **K3** – `networkx` directed graph of the plant (assets, Purdue levels, protocols, physical
  flow). Each technique is walked over the graph from the K1 location: precondition weaknesses
  (CWE, open or mitigated), most-probable propagation paths, CVSS 4.0-weighted impact per asset.
* **IFTTT rules** – `IF technique / weakness / hazard / confidence THEN consequence, mitigations,
  allowed actions, risk escalation`. The allowed actions form a shield around K4.
* **K4** – PPO agent (Stable-Baselines3) trained in a replay-calibrated environment in which
  actions change the outcome (blocking stops the attacker, restoring clears latched effects,
  hazard follows the recorded physical course of the real attack until the cause is cleared).
* **Gate** – risk ≥ 9.0 or an irreversible action → human approval; otherwise autonomous.
* **XAI** – one English report per decision (structured JSON + operator narrative).

## Risk model (GRAD-RL Eq. 4–7 with two corrections)

```
I_w(v) = 1 − (1−C)(1−I)(1−A)(1 − min(1, w_s·S))        CVSS 4.0 impact, Safety (human) weight w_s = 1.5
                                                        (= I_base^w / 6.42; correction 1: min(1, w_s·S))
u(v)   = min(1, P(v) · criticality(v) · I_w(v) · (1 + C_B(v)))   P: propagation prob., C_B: betweenness
E_c    = u_max + γ (1 − u_max)(1 − Π_{v≠max}(1 − u(v)))          exposure of technique c (γ = 0.3)
L_c    = Π exploitability of the weaknesses the impact steps keep using (residual 0.05 if mitigated)
R_c    = 10 · E_c · (0.5 + 0.5 L_c)
α      = max(0, score/τ − 1);  ᾱ = min(1, ln(1+α) / ln(1+α_sat))   correction 2: bounded α (α_sat = 99)
R      = (1 + ᾱ)/2 · Σ_c p_K2(c) · R_c          K2 "Normal" mass → UNKNOWN when K1 alarms (never zero risk)
R_final = max(R, rule escalation)                e.g. hazard index ≥ 0.85 → 9.5
```

Mitigating a weakness or adding a safeguard in `knowledge/<dataset>/topology.yaml` changes the
risk immediately (e.g. SWaT T0855 on stage 2: 9.10 → 5.03 when CWE-306 is mitigated on PLC-2).

## Datasets

| | SWaT (primary) | GRFICSv3 (own testbed) |
|---|---|---|
| Source | iTrust A1, Dec 2015 – Jan 2016: `SWaT_Dataset_Normal_v1`, `SWaT_Dataset_Attack_v0`, `List_of_attacks_Final` | `grad_rl_final_dataset.csv` (72 h, May 2026) |
| Rows / features | 923 319 / 51 | 90 728 / 13 |
| Attacks | 36 with physical impact, mapped to T0855 (11), T0856 (17), T0855+T0856 (8) | 7 episodes: T0813, T0836 ×2, T0813+T0836, T0856, T0814 ×2 |
| Split | normal week: 85 % train / 15 % val; attacks split **attack-wise** per technique (23 train, 7 val, 6 test); attack-day normal rows = test (15 min post-attack grace excluded) | chronological per episode (60/20/20); T0814 (24 samples) test-only |

`scripts/00_prepare_swat.py` converts the official attack list into `knowledge/swat/attacks.yaml`
(attack points, stages, technique, *Actual Change*).

## How to run

```bash
pip install -r requirements.txt
python scripts/00_prepare_swat.py                       # SWaT attack catalogue
python scripts/01_train_detectors.py --config swat      # K1 + K2  (~8 min CPU)
python scripts/02_evaluate_detectors.py --config swat   # metrics + evidence for K4
python scripts/03_train_k4.py --config swat             # K4 PPO + baselines (~4 min)
python scripts/04_replay_demo.py --config swat --attacks 7 1 37
python scripts/05_live_test.py --config swat             # stream the whole attack period (~1 h)
python scripts/06_statistics.py --config swat            # ablations + significance tests
python scripts/07_live_analysis.py --config swat         # per-attack decisions of the live test
# same with --config grfics  (GRFICS: --period all)

# browser demo
uvicorn api.server:app --port 8000
streamlit run dashboard/app.py                           # http://localhost:8501
```

Outputs: `artifacts/<dataset>/` (models), `results/<dataset>/detectors.json`, `k4.json`,
`replays/attack_<id>.json` (full XAI reports per decision).

## Results

This folder holds the GRAD-RL v2.1 chain used as the response layer of FL-WGAN-GP-GRAD-RLv2 (see the
top-level README). Trained models and result files are not shipped; the scripts above write them to
`artifacts/<dataset>/` and `results/<dataset>/` (`detectors.json`, `k4.json`, `statistics.json`,
`live_analysis.json`). The GRAD-RL results themselves are reported in the GRAD-RL paper (under review).

## Limitations (read before reporting results)

1. **SWaT regime change.** NaCl dosing (P201) never ran in the normal week but runs from 30 Dec.
   K1 and K2 exclude AIT201/P201 and features constant in normal training. The 6 h maintenance
   window (`split.recalibration`) is taken from attack-period normal data; it is excluded from all
   evaluation, and results are reported with and without it. The need for it was diagnosed on
   attack-period data.
2. **SWaT K2** does not generalise to unseen attack points; K3 therefore folds K2 uncertainty into
   the risk (expected value over classes) instead of trusting the top class.
3. **K4 environment** is replay-calibrated: hazard follows recorded data; action effects
   (stop probability 0.9, re-latching 0.9, recovery 15 %/step, costs) are modelling assumptions.
   During a replay the recorded data cannot react to actions, so the agent repeats actions.
4. **SWaT set points**: L/H inferred from PLC switching in the normal data and confirmed by attack
   descriptions; LL 250 / HH 1200 confirmed for LIT301 and LIT101-LL, the others by analogy
   (see `configs/swat.yaml`). Most SWaT test attacks had *Actual Change = No*, so the K4
   comparison on SWaT is low-stakes; PPO's advantage appears on GRFICS where the hazard is real.
5. **GRFICS** has one episode per technique: K2 and K4 cannot be evaluated on unseen attacks.
   T0856 is not observable in field telemetry; its K1/K2 signal is a between-session A_purge shift.
6. **CVSS** values are CVSS 4.0-style impact metrics assigned per technique and asset in the
   knowledge base, not scores computed with the FIRST calculator.

## Layout

```
configs/            swat.yaml, grfics.yaml (all hyper-parameters, splits, limits)
knowledge/<ds>/     topology.yaml (assets, CWE, safeguards, edges), procedures.yaml (MITRE
                    techniques), rules.yaml (actions + IFTTT rules), attacks.yaml (SWaT list)
gradrl/             data, k1_detector, invariants, k2_classifier, k2_local, k3_graph, rules, hazard,
                    k4_env, k4_agent, gate, pipeline, xai
knowledge/swat/invariants.yaml   physics / control-logic invariants
api/, dashboard/    FastAPI replay server and Streamlit operator dashboard
scripts/            00 prepare SWaT, 01 train, 02 evaluate, 03 K4, 04 replay demo, 05 live test,
                    06 statistics/ablations, 07 live-test analysis
```
