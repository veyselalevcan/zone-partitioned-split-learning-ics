#!/usr/bin/env bash
# Phase 6b: A12 / CISS 2019 evaluation, seeds 42-44 one at a time. Run from ZFL/.
export PYTHONIOENCODING=utf-8
for s in 42 43 44; do
  python scripts/14_extra_eval.py --seed $s > logs/x_s$s.log 2>&1 || echo "seed $s failed"
done
echo done
