#!/usr/bin/env bash
# FedPer (DESIGN D11 FedPer protocol): variant fedper, levels 4/16/full, seeds 42-44, one at a time.
# Adds fedper-* keys to results/horizontal_seed<s>.json (local/fed kept; copies in results/bak_phase6).
# Run from ZFL/: bash scripts/run_fedper.sh
export PYTHONIOENCODING=utf-8
for s in 42 43 44; do
  python scripts/11_horizontal.py --seed $s --levels 4,16,full --variants fedper > logs/fp_s$s.log 2>&1 || echo "seed $s failed"
done
echo done
