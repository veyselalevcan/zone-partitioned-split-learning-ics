#!/usr/bin/env bash
# Phase 8 (DESIGN 10), local CPU part, one job at a time (8 GB RAM):
#   8.2 re-evaluation of the saved seed 42-44 models (on_share, monotone rule; no retraining)
#   8.1 seeds 45 and 46 for baselines, vertical, resilience, WADI, horizontal C0 and the RQ7 chain
#   8.4 zone latent d = 16 (B1, M, M+inv, D10) for seeds 42-46
# The FL ablation (8.3, C1-C5) runs separately. Run from ZFL/: bash scripts/run_phase8_local.sh
export PYTHONIOENCODING=utf-8
run() {  # log name, command...
  local name=$1; shift
  "$@" > logs/p8_$name.log 2>&1 || echo "FAILED $name"
  echo "$(date +%H:%M) $name"
}

analyse() {  # seed, run suffix
  (cd ../GRAD-RL && python scripts/07_live_analysis.py --config swat --live ../../../ZFL/results/chain_M_seed$1$2/live \
    --out ../../../ZFL/results/live_analysis_M_seed$1$2.json) > logs/p8_analysis_s$1$2.log 2>&1
}

# 8.2 re-evaluation (seed 42 baselines already done in the smoke test)
for s in 43 44; do run eval_b_s$s python scripts/01_baselines.py --seed $s --eval-only; done
for s in 42 43 44; do run eval_v_s$s python scripts/04_vertical.py --seed $s --eval-only; done
for s in 42 43 44; do run eval_w_s$s python scripts/16_wadi_vertical.py --seed $s --eval-only; done

# 8.1 seeds 45, 46
for s in 45 46; do
  run b_s$s python scripts/01_baselines.py --seed $s
  run v_s$s python scripts/04_vertical.py --seed $s
  run r_s$s python scripts/08_resilience.py --seed $s
  run w_s$s python scripts/16_wadi_vertical.py --seed $s
  run h_s$s python scripts/11_horizontal.py --seed $s --variants local,fed,fedper
  run chain_prep_s$s python scripts/06_l3_chain.py --seed $s --stage prepare
  run chain_live_s$s python scripts/06_l3_chain.py --seed $s --stage live
  analyse $s ""
  run chain_cmp_s$s python scripts/07_chain_compare.py --seed $s
  m=$(python -c "import json;print(json.load(open('results/chain_compare_seed$s.json'))['matched']['m_star'])")
  run chain_live_s${s}_m python scripts/06_l3_chain.py --seed $s --stage live --k1-mult $m
  analyse $s "_m$(python -c "print(f'{$m:g}')")"
done

# 8.4 d = 16
for s in 42 43 44 45 46; do
  run b_d16_s$s python scripts/01_baselines.py --seed $s --latent 16 --tag _d16
  run v_d16_s$s python scripts/04_vertical.py --seed $s --latent 16 --tag _d16
  run r_d16_s$s python scripts/08_resilience.py --seed $s --parts d10 --tag _d16
done

# statistics over all seeds present
run stats_b python scripts/02_baseline_stats.py
run stats_v python scripts/05_vertical_stats.py
run stats_v_d16 python scripts/05_vertical_stats.py --tag _d16
run stats_r python scripts/09_resilience_stats.py
run stats_h python scripts/12_horizontal_stats.py
run stats_w python scripts/17_wadi_stats.py
echo done
