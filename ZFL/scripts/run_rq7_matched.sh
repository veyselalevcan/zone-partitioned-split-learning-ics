#!/usr/bin/env bash
# RQ7 option B, part 1 (2026-10-30): evidence and live run of the M+inv chain at the matched K1
# multiplier with the v2.1 PPO. Part 2 (PPO retrained, 3 seeds): run_rq7_ppo.sh.
# Run from ZFL/: bash scripts/run_rq7_matched.sh
set -e
export PYTHONIOENCODING=utf-8
M=1.7
python scripts/06_l3_chain.py --seed 42 --stage evidence --k1-mult $M > logs/rq7_evidence.log 2>&1
python scripts/06_l3_chain.py --seed 42 --stage live --k1-mult $M > logs/rq7_live_v21.log 2>&1
