#!/usr/bin/env bash
# Phase 6 (RQ6): horizontal FedAvg, levels full/16 h/4 h, seeds 42-44, one at a time
# (3 in parallel ran out of memory). Seed 42 level 4 was the smoke run (kept).
# Run from ZFL/: bash scripts/run_phase6.sh
export PYTHONIOENCODING=utf-8
python scripts/11_horizontal.py --seed 42 --levels full,16 > logs/h_s42.log 2>&1 || echo "seed 42 failed"
for s in 43 44; do
  python scripts/11_horizontal.py --seed $s > logs/h_s$s.log 2>&1 || echo "seed $s failed"
done
echo done
