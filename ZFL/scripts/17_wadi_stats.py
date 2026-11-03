"""WADI case study summary over seeds (DESIGN.md D11, WADI protocol; 05_vertical_stats rules).

Detected of 14 attacks per variant and point (mean ± sd), M vs B1 and M vs B0 (and the -mean pairs) with
pooled McNemar and bootstrap CI, operating statistics, H1 (reframed) criteria descriptively, and the
per-attack table with the measured impact zones.  Output: ZFL/results/wadi_summary.{json,md}

Usage:  python scripts/17_wadi_stats.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402

_spec = importlib.util.spec_from_file_location("bstats", Path(__file__).with_name("02_baseline_stats.py"))
bstats = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bstats)
detected, mcnemar, boot_ci, POINTS = bstats.detected, bstats.mcnemar, bstats.boot_ci, bstats.POINTS

VARIANTS = ["B0", "B1", "B1-mean", "M", "M-mean"]
PAIRS = [("B1", "M"), ("B0", "M"), ("B1-mean", "M-mean"), ("B0", "M-mean")]


def main() -> None:
    runs = {int(f.stem.split("seed")[1]): json.loads(f.read_text())["variants"]
            for f in sorted((ZFL_ROOT / "results").glob("wadi_seed*.json"))}
    seeds = sorted(s for s in runs if all(v in runs[s] for v in VARIANTS))
    lab = pd.read_csv(ZFL_ROOT.parent / "labels" / "wadi_attacks.csv").set_index("id")
    ids = sorted(lab.index)
    D = {(v, pt): np.array([[i in detected(runs[s][v], pt) for i in ids] for s in seeds]) for v in VARIANTS for pt in POINTS}
    out = {"seeds": seeds, "variants": {}, "pairs": {}}
    L = [f"# WADI vertical case study (seeds {seeds})", "",
         f"14 attacks ({int(lab.visible.sum())} with measured impact, {int(lab.cross_zone.sum())} cross-zone); "
         "no invariants. Detected, mean ± sd over seeds.", "",
         "| variant | default | 0.5 FA/h | 1 FA/h | 2 FA/h | FA/h (default) | window FPR | zone acc. |", "|---|---|---|---|---|---|---|---|"]
    for v in VARIANTS:
        rr = [runs[s][v] for s in seeds]
        m = {pt: (float(D[v, pt].sum(1).mean()), float(D[v, pt].sum(1).std())) for pt in POINTS}

        def f(k, d=2):
            x = [r[k] for r in rr if r[k] is not None]
            return f"{np.mean(x):.{d}f} ± {np.std(x):.{d}f}" if x else "–"
        out["variants"][v] = {pt: list(m[pt]) for pt in POINTS}
        L.append(f"| {v} | " + " | ".join(f"{m[pt][0]:.1f} ± {m[pt][1]:.1f}" for pt in POINTS)
                 + f" | {f('fa_per_hour')} | {f('window_fpr', 4)} | {f('zone_accuracy')} |")
    L += ["", "### Pairs (new − ref; bootstrap 95 % CI; pooled McNemar ref-only / new-only, p)", "",
          "| ref → new | point | difference | McNemar |", "|---|---|---|---|"]
    for ref, new in PAIRS:
        for pt in POINTS:
            a, b = D[ref, pt], D[new, pt]
            diff = b.mean(0) - a.mean(0)
            t = {"diff": float(diff.sum()), "ci95": boot_ci(diff), "pooled": mcnemar(a.ravel(), b.ravel())}
            out["pairs"][f"{new}_vs_{ref}_{pt}"] = t
            p = t["pooled"]
            L.append(f"| {ref} → {new} | {pt} | {t['diff']:+.1f} [{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] | "
                     f"{p['ref_only']}/{p['new_only']}, p={p['p']:.3f} |")
    L += ["", "### Per attack at 1 FA/h (detected in how many seeds)", "",
          "| id | minutes | impact zones | " + " | ".join(VARIANTS) + " |", "|---|---|---|" + "---|" * len(VARIANTS)]
    for j, i in enumerate(ids):
        r = lab.loc[i]
        z = r.impact_zones if isinstance(r.impact_zones, str) else "none"
        L.append(f"| {i}{' (cross)' if r.cross_zone else ''} | {r.minutes} | {z} | "
                 + " | ".join(str(int(D[v, 'at_1.0'][:, j].sum())) for v in VARIANTS) + " |")
    (ZFL_ROOT / "results" / "wadi_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (ZFL_ROOT / "results" / "wadi_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L).encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
