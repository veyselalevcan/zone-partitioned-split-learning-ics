#!/usr/bin/env bash
# Phase 5 (RQ4, RQ5): D8, D9, D10 on M+inv for seeds 42-44, one seed at a time.
# Run from ZFL/: bash scripts/run_phase5.sh
export PYTHONIOENCODING=utf-8
for s in 42 43 44; do
  python scripts/08_resilience.py --seed $s > logs/p5_s$s.log 2>&1 || echo "seed $s failed"
done
echo done
