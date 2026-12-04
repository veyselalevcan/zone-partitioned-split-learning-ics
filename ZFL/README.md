# ZFL: zone-partitioned and cross-plant federated anomaly detection for ICS

ZFL is a Python package for anomaly detection on industrial control system (ICS) data from the iTrust SWaT and WADI testbeds.

- It splits a plant into process zones (SWaT: Z1, Z2, Z3, Z4, Z56) and trains one LSTM autoencoder per zone.
- Vertical FL ("M"): zone encoders send embeddings to a shared head that predicts a masked zone from the other zones (split learning). Variants add explicit cross-zone invariants or freeze the zone encoders.
- Horizontal FL: per-zone FedAvg between the SWaT 2015 plant and two later SWaT sites (A10, A11), compared with training on the 2015 site alone, including FedProx, equal client weights and FedPer.
- Baselines: B0 (central detector), B1 (zone-local only) and B2 (B1 plus cross-zone invariants).
- Extras: resilience tests (zone dropout, falsified zone, embedding inversion), the GRAD-RL v2.1 response chain run on top of the vertical detector (RQ7), a WADI case study, and a communication-cost count.
- Evaluation compares variants at equal false alarms per hour (FA/h), with per-attack McNemar tests and bootstrap confidence intervals.

The design decisions and the pre-registered protocol are in `../DESIGN.md`. The overview and main results are in the top-level `../README.md`. The per-seed result JSONs and reports are in `results/` (`FINAL_SUMMARY.md`, `INDEX.md`); trained models and logs are not part of the repository, and the scripts below write them to `artifacts/` and `logs/`.

ZFL imports the sibling package `gradrl` from `../GRAD-RL` (v2.1 detectors, invariants, data loading). It is not copied into ZFL; see `zfl/zones.py`.

## Folder layout

```
ZFL/
  zfl/        library: zones.py (zone partition, access to GRAD-RL), baselines.py (B0/B1/B2 evaluation),
              vertical.py (M model), horizontal.py (FedAvg / FedProx / FedPer), l3_chain.py (GRAD-RL chain on M+inv),
              sites.py (SWaT A10 / A11 loader), extra.py (A12 and CISS 2019 loader), wadi.py (WADI loader),
              transformer.py (Transformer AE variants of K1 and M, DESIGN 14)
  scripts/    numbered scripts 00..29, plus run_*.sh and run_phase8_fl.py (see the table below)
  configs/    zones_swat.yaml (zone partition, conduit signals, impact-label rule, zone LSTM-AE size)
  results/    (created by the scripts) JSON results per seed, Markdown reports, chain live-run folders
  artifacts/  (created by the scripts) trained models
  logs/       (created by the shell scripts) stdout of the runs
```

Folders next to ZFL that the scripts use: `../GRAD-RL` (library and config), `../labels` (attack labels written by scripts 00, 13 and 15), `../colab` (notebook for the FL ablation; the code bundle `code.zip` it expects is a zip of this repository).

## Variants

Detection variants (DESIGN.md 5.1; WADI uses B0, B1 and M only):

| id | description |
|---|---|
| B0 | Central K1 detector on all tags plus 9 invariants (GRAD-RL v2 setting, re-run). |
| B1 | Zone-local only: 5 zone autoencoders, plant score is the maximum over zones, only the 4 local invariants. |
| B2 | B1 plus the 5 cross-zone invariants that use the 4 explicit conduit signals. |
| M | Vertical FL: zone encoders plus a shared head with masked-zone prediction; score S = max(s_z, c_z); no explicit cross-zone invariants. |
| M+inv | M plus the 5 cross-zone invariants. Chosen for the chain, resilience and leakage studies. |
| M-frozen | M with frozen zone encoders (ablation of the joint training). |

`-mean` suffixes (B1-mean, B2-mean, M-mean and so on) are the tag-mean aggregation variants of the same models, reported next to the max aggregation (DESIGN.md 5.5).

Horizontal FL runs (script 11 and run_phase8_fl.py; levels: amount of 2015-site normal data: `full`, `16` h, `4` h):

| id | description |
|---|---|
| L | Local training on the 2015 site alone (variant key `local-<level>`). |
| C0 | Phase 6 setting: FedAvg, up to 25 rounds, patience 4, 1 local epoch, clients weighted by training windows. |
| C1 | C0 with up to 100 rounds and patience 10. Checkpoints at round 25 and 50 are also evaluated (C1@25, C1@50). |
| C2 | C1 with 3 local epochs. |
| C3 | C1 with 5 local epochs. |
| C4 | C1 with equal client weights. |
| C5 | C1 with FedProx, mu = 0.01. |
| C* | The configuration with the lowest mean 2015-site validation loss per level, chosen on validation data only. It was C4 at both levels (`results/phase8_fl_selection.json`). |
| C*-fedper | C* with FedPer: the output layer of each zone autoencoder stays local per site. (Plain `fedper` under C0 was also run in Phase 6.) |

## How to run

Run every command from the ZFL folder (`cd ZFL`). The shell scripts set `PYTHONIOENCODING=utf-8`, write logs to `logs/`, and expect `python` to be an environment with `requirements.txt` installed. Seeds are given with `--seed`; the shell scripts loop over seeds. Arguments below are taken from each script's argparse section and from the `run_*.sh` files. "None" means the script takes no arguments.

| Phase | Script(s) | Main arguments | Output files |
|---|---|---|---|
| 2: cross-stage labels (DESIGN 5.2) | `00_cross_stage_labels.py` | none | `../labels/cross_stage_2015.csv`, `.json` |
| 2: baselines B0/B1/B2 | `01_baselines.py` | `--seed` (42), `--epochs`, `--tag`, `--eval-only`, `--latent` | `results/baselines<tag>_seed<s>.json`, `artifacts/B0`, `artifacts/B1` |
| 2: baseline statistics (gate G2) | `02_baseline_stats.py` | `--tag` | `results/baselines<tag>_summary.json`, `.md` |
| 2: B1 false-alarm diagnostic | `03_b1_diagnostics.py` | `--seed` | `results/b1_diagnostics_seed<s>.json` |
| 3-4: vertical M, M+inv, M-frozen | `04_vertical.py` | `--seed`, `--epochs`, `--tag`, `--eval-only`, `--latent` | `results/vertical<tag>_seed<s>.json`, `artifacts/M`, `artifacts/M-frozen` |
| 3-4: vertical statistics (gate G3) | `05_vertical_stats.py` | `--tag` | `results/vertical<tag>_summary.json`, `.md` |
| 4: RQ7 GRAD-RL chain on M+inv | `06_l3_chain.py`, `07_chain_compare.py`; wrappers `run_rq7_matched.sh`, `run_rq7_ppo.sh`, `run_rq7_seeds.sh` | 06: `--seed`, `--stage prepare/evidence/k4/live/all`, `--approve-delay` (10), `--k1-mult` (1.0), `--ppo` (v21 or a PPO seed), `--timesteps` (1000000); 07: `--seed` | `results/chain_M_seed<s><run>/live/` (decisions.csv, incidents.jsonl), `results/chain_compare_seed<s>.json`, `artifacts/L3`, `results/k4_s<k>.json` for retrained PPO |
| 4: chain analysis (outside ZFL) | `../GRAD-RL/scripts/07_live_analysis.py` (called from the `run_*.sh` files) | `--config swat --live <chain folder>/live --out <file>` | `results/live_analysis_M_seed<s><run>.json` |
| 5: resilience and leakage (D8, D9, D10) | `08_resilience.py`; `09_resilience_stats.py`; wrapper `run_phase5.sh` | 08: `--seed`, `--parts d8,d9,d10`, `--tag`; 09: optional positional tag, for example `_d16` | `results/resilience<tag>_seed<s>.json`, `results/resilience<tag>_summary.md` |
| 6: site transfer check (gate G4) | `10_g4_check.py` | `--seed`, `--drop` (tag prefix, for example AIT) | `results/g4_check[_no<drop>]_seed<s>.json` |
| 6: horizontal FL (RQ6) | `11_horizontal.py`; `12_horizontal_stats.py`; wrappers `run_phase6.sh`, `run_fedper.sh` | 11: `--seed`, `--levels` (full,16,4), `--variants` (local,fed,fedper), `--config` (C0-C5), `--out` (file suffix), `--rounds` (smoke test); 12: none | `results/horizontal<out>_seed<s>.json`, `results/horizontal_summary.json`, `.md` |
| 6b: A12 and CISS 2019 labels | `13_extra_labels.py` | none | `../labels/extra_attacks.csv` |
| 6b: A12 and CISS 2019 evaluation; wrapper `run_phase6b.sh` | `14_extra_eval.py` | `--seed` | `results/extra_eval_seed<s>.json` |
| 7: WADI labels | `15_wadi_labels.py` | none | `../labels/wadi_attacks.csv` |
| 7: WADI case study | `16_wadi_vertical.py`; `17_wadi_stats.py`; `18_wadi_monotone.py`; wrapper `run_wadi.sh` | 16: `--seed`, `--epochs`, `--tag`, `--eval-only`; 17, 18: none | `results/wadi<tag>_seed<s>.json`, `artifacts/WADI`, `results/wadi_summary.json`, `.md`, `results/wadi_monotone.md` |
| 8.1, 8.2, 8.4: more seeds, re-evaluation, latent 16 | `run_phase8_local.sh` (calls 01, 04, 06, 07, 08, 16, 11 and the statistics scripts) | none (edit the loops for other seeds) | the per-seed JSON files above, with `_d16` tag for latent 16 |
| 8.3: FL ablation (Colab) | `run_phase8_fl.py` (calls 11) | `--configs` (default L,C0,C1,C4,C5; C2,C3 were run in a second notebook), `--seeds` (42-46), `--select` (choose C*, then run C*-fedper) | `results/horizontal_p8<config>_seed<s>.json`, `results/phase8_fl_selection.json`, `logs/p8fl_*.log` |
| 8.3: FL ablation summary | `20_fl_compact.py`, then `21_fl_ablation_stats.py` | none | `results/phase8_fl_compact.json`, `results/phase8_fl_summary.json`, `.md` |
| 8.5: communication cost | `19_comm_cost.py` | none | `results/comm_cost.json`, `.md` |
| DESIGN 11: attack-level tests | `23_attack_level_stats.py` | none | `results/attack_level_stats.json`, `.md` |
| DESIGN 16.A: operating-point calibration P0-P4 | `34_calibration.py` | `--seed`, `--hai`, `--summary` | `results/calib[_hai]_seed<s>.json`, `results/calib[_hai]_summary.json`, `.md` |
| DESIGN 16.B: statistics robustness | `35_stat_robustness.py` | none (reads the stored JSONs and the calib JSONs) | `results/stat_robustness.json`, `.md` |
| DESIGN 16.C: leakage attackers and actuator states | `36_leakage_ext.py` | `--seed`, `--summary` | `results/leakage_ext_seed<s>.json`, `results/leakage_ext_summary.json`, `.md` |
| DESIGN 16.D: conduit packet loss and compute | `37_packet_loss.py` | `--seed`, `--compute`, `--summary` | `results/packet_loss_seed<s>.json`, `results/packet_loss_summary.json`, `.md`, `results/compute_cost.json` |
| DESIGN 16.E: response-chain latency | `38_chain_latency.py` | none (reads the saved chain decision logs) | `results/chain_latency.json`, `.md` |
| DESIGN 16.H: follow-up checks (tag-mean contrasts, tag-mean eTaPR, campaign drift) | `39_followup_checks.py` | `--drift`, `--seed`, `--summary` | `results/followup_drift.json`, `results/followup_etapr_seed<s>.json`, `results/followup_summary.json`, `.md` |

Notes:
- Script 22 (`22_paper_figures.py`) draws the paper figures from the result JSONs; 24 (`24_rq7_table.py`) builds the 5-seed RQ7 table; 25 (`25_clock_skew.py`) runs the clock-skew sensitivity of DESIGN 12 (`--seed`, `--lag`, then `--summary`). 26 (`26_etapr.py`) computes eTaPR from the saved models at the stored operating points (DESIGN 13.1; `--seed`, then `--summary`); 27 (`27_chain_actions.py`) counts the chain actions by type and mode from the saved decision logs (DESIGN 13.2). 28 (`28_transformer.py`) trains and evaluates the Transformer AE variants B0-T, B1-T, B2-T, M-T and M+inv-T (DESIGN 14; `--seed`, `--variants`, `--smoke`); 29 (`29_transformer_stats.py`) gives their attack-level tests and the DESIGN 14.4 reading rule, and `26_etapr.py --family T` their eTaPR. 30 (`30_hai.py`) trains and evaluates H-B0, H-B1, H-M and H-Mfrozen on HAI 20.07 (DESIGN 15.A; loader `zfl/hai.py`; `--seed`, `--eval-only`, `--smoke`); 31 (`31_partition.py`) runs the random-partition ablation on SWaT (DESIGN 15.B; `--seed`, `--partition 1..5|stage`); 32 (`32_hai_partition_stats.py`) gives the attack-level tests and reading rules 15.A7 / 15.B3, with the monotone-branch rule of 15.D; 33 (`33_hai_extra.py`) runs HAI zone outage, embedding inversion and eTaPR at both rules (`--seed`, then `--summary`).
- The order for a full reproduction is 00, then 01-03, 04-05, 06-07 (with the GRAD-RL analysis), 08-09, 10-12, 13-14, 15-18, then the Phase 8 scripts, then 19 and 23.
- `run_phase8_local.sh` mixes the Phase 8 parts that ran on the local CPU; the FL ablation was not part of it.
- On Colab, `run_phase8_fl.py` writes the per-run `horizontal_p8*.json` files to the results folder given to it; copy them to `results/` before running 20 and 21.

## Data

SWaT and WADI are licensed by iTrust (Singapore University of Technology and Design). They are not redistributed with this package. They must be requested from iTrust, and the licence terms of iTrust apply. No raw dataset rows are included here.

All data sit in one folder `data/` next to the repository folder (`<parent>/data/`, where `<parent>` holds the repository folder `zone-partitioned-split-learning-ics/`). The environment variable `ZFL_DATA` points the ZFL code to another folder; `ZFL_ITRUST` and `ZFL_HAI` override the two subfolders below. The GRAD-RL config uses paths relative to `../GRAD-RL`, so edit `../GRAD-RL/configs/swat.yaml` if the SWaT 2015 files are elsewhere.

| Data | Expected path | Set in |
|---|---|---|
| SWaT 2015 normal (A1) | `data/SWaT_Dataset_Normal_v1.csv` | `../GRAD-RL/configs/swat.yaml` (`normal_csv`, relative to `../GRAD-RL`), selected by `configs/zones_swat.yaml` |
| SWaT 2015 attacks (A1, converted from the official xlsx) | `data/swat2015/SWaT_Dataset_Attack_v0.csv` | `../GRAD-RL/configs/swat.yaml` (`attack_csv`) |
| SWaT later releases: A10 (Dec 2023), A11 (Feb 2026), A12 (Mar 2026), CISS 2019, and the tag map `swat_tag_map_2015_2019plus.csv` | `data/itrust/` (subfolders `SWaT_A10_Dec2023`, `SWaT_A11_Feb2026`, `SWaT_A12_Mar2026`, `CISS2019_A1`) | `zfl/sites.py` (`ITRUST`, also used by `zfl/extra.py` and `scripts/13_extra_labels.py`); `ZFL_ITRUST` overrides it |
| WADI A1 (2017, iTrust 2019 release) | `data/WADI_14days_new.csv`, `data/WADI_attackdataLABLE.csv` | `zfl/wadi.py` (`ZFL_DATA`) |
| HAI 20.07 (train1, train2, test1, test2) | `data/hai-20.07/` | `zfl/hai.py`; `ZFL_HAI` overrides it |

Attack labels derived by the scripts are written to `../labels/` (`cross_stage_2015.csv`, `extra_attacks.csv`, `wadi_attacks.csv`). The attack definitions for SWaT 2015 are in `../GRAD-RL/knowledge/swat/attacks.yaml`. To use other locations, set the environment variables above.

## Reproducibility

- **Seeds.** Main runs use seeds 42, 43 and 44 (primary results, Phases 2-7). Phase 8 adds seeds 45 and 46, so the 5-seed pool is 42-46. The seed is passed with `--seed` and used for model training (in 01 it is written into the K1 config). The bootstrap confidence intervals in the statistics scripts use a fixed generator seed of 0. Tables and McNemar tests are pooled over seeds.
- **Thresholds.** Alarm thresholds and operating points are taken from validation normal data only (Phase8_ablation.md, "Common protocol"). Variants are compared at equal FA/h, using a curve over the threshold multiplier m in geomspace(0.5, 32, 25) with persistence 6 of 10. Nothing was tuned on test attacks. The FL configuration C* was chosen on 2015-site validation loss only.
- **Fixed before running.** The protocol of each phase was written into DESIGN.md before the corresponding results existed; later additions (5 seeds, monotone-branch rule, FL ablation) are marked there as Phase 8 and reported next to the primary results.
- **CPU versus Colab GPU** (from `results/Phase8_ablation.md`): the Phase 2-7 runs and the local part of Phase 8 (`run_phase8_local.sh`: 5 seeds, re-evaluation, latent 16) ran on a local CPU, one job at a time because of 8 GB RAM. The FL ablation of Phase 8.3 (L, C0-C5, C* selection, C*-fedper; 5 seeds, 2 levels) ran on Colab with a T4 GPU through `run_phase8_fl.py`. The scripts 19, 20 and 21 also ran on Colab, and their outputs were copied to `results/` (`phase8_fl_summary.md`, `phase8_fl_selection.json`, `comm_cost.md`, `comm_cost.json`). The Phase 6 C0 runs were done on local CPU and Colab (communication-cost table in the same report).
- **Result files.** `results/` holds the JSON and Markdown outputs of the runs (no raw data); the chain live-run folders and the Colab log CSV are not included.
- **Environment.** Versions are pinned in `requirements.txt` (Python 3.13.7). The sibling `../GRAD-RL` package has its own requirements file.
