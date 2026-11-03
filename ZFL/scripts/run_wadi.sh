#!/usr/bin/env bash
# WADI vertical case study (DESIGN D11 WADI protocol): seeds 42-44, one at a time (memory).
# Run from ZFL/: bash scripts/run_wadi.sh
export PYTHONIOENCODING=utf-8
for s in 42 43 44; do
  python scripts/16_wadi_vertical.py --seed $s > logs/w_s$s.log 2>&1 || echo "seed $s failed"
done
python scripts/17_wadi_stats.py > logs/w_stats.log 2>&1
echo done
