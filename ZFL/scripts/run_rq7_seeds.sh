#!/usr/bin/env bash
# RQ7 for M seeds 43/44 (protocol §5: >= 3 seeds), same steps as seed 42 with the v2.1 PPO:
# prepare -> live at m = 1 -> analysis -> 07_chain_compare (m_star of this seed) -> live at m_star -> analysis.
# Seeds run in parallel; decisions are row-based, latency from these runs is not used.
# Run from ZFL/: bash scripts/run_rq7_seeds.sh
export PYTHONIOENCODING=utf-8

analyse() {  # seed, run suffix
  (cd ../GRAD-RL && python scripts/07_live_analysis.py --config swat --live ../../../ZFL/results/chain_M_seed$1$2/live \
    --out ../../../ZFL/results/live_analysis_M_seed$1$2.json) > logs/rq7_analysis_s$1$2.log 2>&1
}

one() {
  s=$1
  python scripts/06_l3_chain.py --seed $s --stage prepare > logs/rq7_prepare_s$s.log 2>&1 || return 1
  python scripts/06_l3_chain.py --seed $s --stage live > logs/rq7_live_s$s.log 2>&1 || return 1
  analyse $s ""
  python scripts/07_chain_compare.py --seed $s > logs/rq7_compare_s$s.log 2>&1 || return 1
  m=$(python -c "import json;print(json.load(open('results/chain_compare_seed$s.json'))['matched']['m_star'])")
  python scripts/06_l3_chain.py --seed $s --stage live --k1-mult $m > logs/rq7_live_s${s}_m$m.log 2>&1 || return 1
  analyse $s "_m$(python -c "print(f'{$m:g}')")"
  echo "seed $s done, m_star $m"
}

one 43 &
one 44 &
wait
echo done
