#!/usr/bin/env bash
# RQ7 option B, part 2: PPO retrained on M-based episodes (3 seeds, own folders), live runs, analyses.
# Run from ZFL/ after the matched live run with the v2.1 policy (run_rq7_matched.sh, first part).
export PYTHONIOENCODING=utf-8
M=1.7
for k in 42 43 44; do
  python scripts/06_l3_chain.py --seed 42 --stage k4 --k1-mult $M --ppo $k > logs/rq7_k4_s$k.log 2>&1 &
done
wait
for k in 42 43 44; do
  python scripts/06_l3_chain.py --seed 42 --stage live --k1-mult $M --ppo $k > logs/rq7_live_ppo$k.log 2>&1 &
done
wait
cd ../GRAD-RL
for run in m$M m${M}_ppo42 m${M}_ppo43 m${M}_ppo44; do
  python scripts/07_live_analysis.py --config swat --live ../../../ZFL/results/chain_M_seed42_$run/live \
    --out ../../../ZFL/results/live_analysis_M_seed42_$run.json > ../ZFL/logs/rq7_analysis_$run.log 2>&1
done
echo done
