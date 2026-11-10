# Index of reports and result files

This index maps every Markdown report in this folder to the script that writes it and to the JSON files it is built from. It was made by reading the scripts' output paths and input globs. Paths are relative to `ZFL/`. `<s>` is the seed, `<tag>` is an optional suffix (`_d16` for zone latent 16, `_smoke` for smoke tests).

Status of a mapping:
- **confirmed**: the script writes the file (output path in the code) and reads the listed inputs (glob or path in the code).
- **unconfirmed**: no script writes this report, or the link was taken only from the report text or from matching headers. Hand-written reports are in this group.

## Table 1: reports

| Report | Written by | Built from (JSON in `results/` unless stated) | Status |
|---|---|---|---|
| `attack_level_stats.md` | `scripts/23_attack_level_stats.py` (also writes `attack_level_stats.json`) | `baselines<tag>_seed*.json`, `vertical<tag>_seed*.json`; which tags were used for the committed file: unconfirmed | confirmed (script and inputs); tags unconfirmed |
| `baselines_smoke_summary.md` | `scripts/02_baseline_stats.py --tag _smoke` (also writes `baselines_smoke_summary.json`) | `baselines_smoke_seed42.json` | confirmed by the tag mechanism in the code; that this exact command was run is unconfirmed |
| `baselines_summary.md` | `scripts/02_baseline_stats.py` (also writes `baselines_summary.json`) | `baselines_seed42.json` to `baselines_seed46.json`; labels `../labels/cross_stage_2015.csv` | confirmed |
| `comm_cost.md` | `scripts/19_comm_cost.py` (also writes `comm_cost.json`) | `vertical_seed*.json`, `vertical<tag>_seed*.json`, `horizontal*_seed*.json` (this glob also matches `horizontal_p8*_seed*.json`, which are not in this folder); model shapes from GRAD-RL data and `gradrl` | confirmed; which `<tag>` values were read is unconfirmed |
| `FINAL_SUMMARY.md` | no script (hand-written) | cites reports only: `G2_assessment.md`, `G3_assessment.md`, `RQ7_chain.md`, `RQ4_RQ5_resilience.md`, `RQ6_horizontal.md`, `Phase6b_extra.md`, `WADI_case_study.md`, `Phase8_ablation.md`; no JSON file named | unconfirmed |
| `G2_assessment.md` | no script (hand-written) | `baselines_summary.md`, `b1_diagnostics_seed42.json` (written by `scripts/03_b1_diagnostics.py`) | unconfirmed |
| `G3_assessment.md` | no script (hand-written) | `vertical_summary.md`, `baselines_summary.md` | unconfirmed |
| `horizontal_summary.md` | `scripts/12_horizontal_stats.py` (also writes `horizontal_summary.json`) | `horizontal_seed42.json` to `horizontal_seed46.json` | confirmed |
| `Phase6b_extra.md` | no script (hand-written) | `extra_eval_seed42.json`, `extra_eval_seed43.json`, `extra_eval_seed44.json` (written by `scripts/14_extra_eval.py`); labels from `scripts/13_extra_labels.py` | unconfirmed |
| `Phase8_ablation.md` | no script (hand-written) | the summary reports `baselines_summary.md`, `vertical_summary.md`, `vertical_d16_summary.md`, `resilience_summary.md`, `resilience_d16_summary.md`, `horizontal_summary.md`, `wadi_summary.md`, `phase8_fl_summary.md`; `phase8_fl_selection.json`; `phase8_fl_compact.json` and `horizontal_p8*.json` (both not in this folder, kept on Drive) | unconfirmed |
| `phase8_fl_summary.md` | `scripts/21_fl_ablation_stats.py` (code also writes `phase8_fl_summary.json`, which is not in this folder) | `phase8_fl_compact.json` (written by `scripts/20_fl_compact.py` from `horizontal_p8*_seed*.json`); neither input is in this folder | confirmed in code; inputs not available here |
| `Phase8_interim_report.md` | no script (hand-written) | text cites `chain_compare_seed*.json`, `live_analysis_M_seed*.json`, `horizontal_p8*.json` (not in this folder) | unconfirmed |
| `R10_G4_check.md` | no script (hand-written) | `g4_check_seed42.json`, `g4_check_noAIT_seed42.json` (written by `scripts/10_g4_check.py`) | unconfirmed |
| `resilience_d16_summary.md` | `scripts/09_resilience_stats.py _d16` (tag passed as the first positional argument) | `resilience_d16_seed42.json` to `resilience_d16_seed46.json` | confirmed by the tag mechanism; exact command unconfirmed |
| `resilience_summary.md` | `scripts/09_resilience_stats.py` | `resilience_seed42.json` to `resilience_seed46.json` | confirmed |
| `RQ4_RQ5_resilience.md` | probably `scripts/09_resilience_stats.py` (its header "Phase 5: resilience and leakage of M+inv (seeds ...)" is the one the script writes, here with seeds 42-44; the script now writes `resilience_summary.md`) | `resilience_seed42.json` to `resilience_seed44.json` | unconfirmed (3-seed copy of an earlier output) |
| `RQ6_horizontal.md` | probably `scripts/12_horizontal_stats.py` (same header as the script's output, here with seeds 42-44; the script now writes `horizontal_summary.md`) | `horizontal_seed42.json` to `horizontal_seed44.json`; text also cites `baselines_seed42.json` | unconfirmed (3-seed copy of an earlier output) |
| `RQ7_chain.md` | no script (hand-written) | `chain_compare_seed42.json` (written by `scripts/07_chain_compare.py`), `live_analysis_M_seed42.json` and `live_analysis_v2.1.json` (the latter in `../GRAD-RL/results/swat/`), `k4_s*.json` (in the `chain_M_seed42_m1.7_ppo*` folders) | unconfirmed |
| `vertical_d16_summary.md` | `scripts/05_vertical_stats.py --tag _d16` (also writes `vertical_d16_summary.json`) | `vertical_d16_seed42.json` to `vertical_d16_seed46.json`, `baselines_d16_seed42.json` to `baselines_d16_seed46.json` | confirmed |
| `vertical_summary.md` | `scripts/05_vertical_stats.py` (also writes `vertical_summary.json`) | `vertical_seed42.json` to `vertical_seed46.json`, `baselines_seed42.json` to `baselines_seed46.json` | confirmed |
| `WADI_case_study.md` | no script (hand-written) | `wadi_seed42.json`, `wadi_seed43.json`, `wadi_seed44.json`, `wadi_summary.md`, `wadi_monotone.md` (named in the report) | unconfirmed |
| `wadi_monotone.md` | `scripts/18_wadi_monotone.py` | `wadi_seed42.json`, `wadi_seed43.json`, `wadi_seed44.json` (seeds fixed in the script) | confirmed |
| `wadi_summary.md` | `scripts/17_wadi_stats.py` (also writes `wadi_summary.json`) | `wadi_seed*.json` (seeds that contain all variants: 42 to 46 present); labels `../labels/wadi_attacks.csv` | confirmed |

23 reports are listed.

## Table 2: JSON files that no report or script references (possible orphans)

A file is listed if no ZFL script reads it and no report names it. Files that exist only as a machine-readable copy of a report are listed separately below the table.

| JSON file | Written by | Why it is listed | Status |
|---|---|---|---|
| `vertical_smoke_seed42.json` | `scripts/04_vertical.py --tag _smoke` | `05_vertical_stats.py --tag _smoke` could read it, but there is no `vertical_smoke_summary.*` and no report names it | possible orphan (smoke test); the intended use is unconfirmed |
| `live_analysis_M_seed42_m1.7.json` | `../GRAD-RL/scripts/07_live_analysis.py`, called from `run_rq7_ppo.sh` | no ZFL script reads it (`07_chain_compare.py` reads only `live_analysis_M_seed<s>.json`); reports name only the glob `live_analysis_M_seed*.json` | possible orphan; whether the RQ7 numbers were read from it is unconfirmed |
| `live_analysis_M_seed42_m1.7_ppo42.json`, `..._ppo43.json`, `..._ppo44.json` | same, from `run_rq7_ppo.sh` | same | possible orphan; unconfirmed |
| `live_analysis_M_seed43_m2.45.json`, `live_analysis_M_seed44_m1.75.json`, `live_analysis_M_seed45_m2.25.json`, `live_analysis_M_seed46_m2.25.json` | same, from `run_rq7_seeds.sh` and `run_phase8_local.sh` | same | possible orphan; unconfirmed |

Machine-readable copies written together with a report and read by no script (not orphans in the sense above): `attack_level_stats.json`, `baselines_summary.json`, `baselines_smoke_summary.json`, `comm_cost.json`, `horizontal_summary.json`, `vertical_summary.json`, `vertical_d16_summary.json`, `wadi_summary.json`.

Inputs of other scripts that are not orphans, for completeness: `baselines*_seed*.json`, `vertical*_seed*.json`, `resilience*_seed*.json`, `horizontal_seed*.json`, `wadi_seed*.json` (read by the statistics scripts); `chain_compare_seed*.json` (read by the `run_*.sh` files to get `m_star`); `extra_eval_seed*.json`, `g4_check*_seed42.json`, `b1_diagnostics_seed42.json`, `phase8_fl_selection.json` (named in reports); `live_analysis_M_seed<s>.json` (read by `07_chain_compare.py`).

## Other notes

- Files named in the reports or scripts but absent from this folder: `phase8_fl_compact.json`, `phase8_fl_summary.json`, `horizontal_p8*_seed*.json` (kept on Drive according to `Phase8_ablation.md`).
- Other files here that are not JSON or Markdown: `phase8_fl_colab_logs.csv`, and the folders `chain_M_seed*/` (live-run outputs of `06_l3_chain.py`), `bak_phase6/` and `bak_phase8/` (backups of earlier JSON files). The backup folders were not checked against any script.
- `scripts/22_*` does not exist; the numbered scripts are 00 to 21 and 23.
