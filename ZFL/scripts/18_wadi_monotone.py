"""Post-hoc (added after the WADI results, not in the fixed protocol): operating points restricted to the
monotone branch of each curve, i.e. multipliers m >= the m with the highest FA/h. Below that m the
alarms merge into near-permanent alarm, FA/h (alarm onsets) falls while the threshold falls, and an
attack counts as detected only because the alarm is on everywhere (same effect as Phase 6b CISS).
Writes results/wadi_monotone.md."""

import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

RES = Path(__file__).resolve().parents[1] / "results"
SEEDS, TARGETS = (42, 43, 44), (0.5, 1.0, 2.0)
VARIANTS = ("B0", "B1", "B1-mean", "M", "M-mean")
PAIRS = (("B1", "M"), ("B0", "M"), ("B1-mean", "M-mean"), ("B0", "M-mean"))


def point(curve, target):
    peak = max(range(len(curve)), key=lambda i: curve[i]["fa_per_hour"])
    ok = [c for c in curve[peak:] if c["fa_per_hour"] <= target]
    best = max(ok, key=lambda c: (len(c["detected_ids"]), -c["m"]))
    return best, curve[peak]["m"]


ids, peaks = {}, {}
for s in SEEDS:
    d = json.load(open(RES / f"wadi_seed{s}.json"))["variants"]
    for v in VARIANTS:
        for t in TARGETS:
            p, pk = point(d[v]["curve"], t)
            ids[s, v, t] = set(p["detected_ids"])
            peaks[s, v] = pk

out = ["# WADI: monotone-branch operating points (post-hoc sensitivity, seeds 42-44)", "",
       "Only multipliers at or above the FA/h peak of each curve; detected of 14, mean ± sd over seeds.", "",
       "| variant | FA/h peak at m (per seed) | 0.5 FA/h | 1 FA/h | 2 FA/h |", "|---|---|---|---|---|"]
for v in VARIANTS:
    cells = [f"{np.mean([len(ids[s, v, t]) for s in SEEDS]):.1f} ± {np.std([len(ids[s, v, t]) for s in SEEDS]):.1f}"
             for t in TARGETS]
    out.append(f"| {v} | {', '.join(f'{peaks[s, v]:.2f}' for s in SEEDS)} | " + " | ".join(cells) + " |")
out += ["", "| ref -> new | point | new - ref (mean) | pooled McNemar ref-only / new-only, p |", "|---|---|---|---|"]
for a, b in PAIRS:
    for t in TARGETS:
        ro = sum(len(ids[s, a, t] - ids[s, b, t]) for s in SEEDS)
        no = sum(len(ids[s, b, t] - ids[s, a, t]) for s in SEEDS)
        diff = np.mean([len(ids[s, b, t]) - len(ids[s, a, t]) for s in SEEDS])
        p = binomtest(no, ro + no).pvalue if ro + no else 1.0
        out.append(f"| {a} -> {b} | {t} FA/h | {diff:+.1f} | {ro}/{no}, p={p:.3f} |")
(RES / "wadi_monotone.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out).encode("ascii", "replace").decode())
