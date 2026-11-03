"""Phase 6 / RQ6 summary over seeds: FedAvg and FedPer vs local per 2015 data level (DESIGN D11 protocols).

Same statistics as 05_vertical_stats.py (pooled McNemar over seeds, bootstrap CI of the summed
difference over attacks). Output: ZFL/results/horizontal_summary.{json,md}

Usage:  python scripts/12_horizontal_stats.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402

_spec = importlib.util.spec_from_file_location("bstats", Path(__file__).with_name("02_baseline_stats.py"))
bstats = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bstats)
detected, mcnemar, boot_ci, POINTS = bstats.detected, bstats.mcnemar, bstats.boot_ci, bstats.POINTS

LEVELS = ["full", "16", "4"]
COMPARISONS = [("local", "fed"), ("local", "fedper"), ("fed", "fedper")]
NAME = {"local": "local", "fed": "FedAvg", "fedper": "FedPer"}


def main() -> None:
    runs = {int(f.stem.split("seed")[1]): json.loads(f.read_text())["variants"]
            for f in sorted((ZFL_ROOT / "results").glob("horizontal_seed*.json"))}
    seeds = sorted(runs)
    ids = sorted(p["attack"] for p in runs[seeds[0]]["local-4"]["per_attack"])
    out = {"seeds": seeds, "levels": {}}
    L = [f"# Phase 6 / RQ6: per-zone FedAvg (2015 + A10 + A11) vs 2015 alone (seeds {seeds})", "",
         "Detected of 36 attacks (zone max ratio + 9 invariants), mean ± sd over seeds; FedAvg − local: "
         "difference [bootstrap 95 % CI], pooled McNemar (local-only / fed-only, p).", "",
         "| 2015 normal data | point | local | FedAvg | FedAvg − local | McNemar |", "|---|---|---|---|---|---|"]
    for ref, new in COMPARISONS:
        key = "levels" if (ref, new) == ("local", "fed") else f"{new}_vs_{ref}"
        out.setdefault(key, {})
        if key != "levels":
            L += ["", f"### {NAME[new]} vs {NAME[ref]}", "",
                  f"| 2015 normal data | point | {NAME[ref]} | {NAME[new]} | {NAME[new]} − {NAME[ref]} | McNemar |",
                  "|---|---|---|---|---|---|"]
        for lev in LEVELS:
            lv = [s for s in seeds if f"{ref}-{lev}" in runs[s] and f"{new}-{lev}" in runs[s]]
            if not lv:
                continue
            out[key][lev] = {"seeds": lv}
            for pt in POINTS:
                D = {v: np.array([[i in detected(runs[s][f"{v}-{lev}"], pt) for i in ids] for s in lv])
                     for v in (ref, new)}
                diff = D[new].mean(0) - D[ref].mean(0)
                t = {"ref": float(D[ref].sum(1).mean()), "ref_sd": float(D[ref].sum(1).std()),
                     "new": float(D[new].sum(1).mean()), "new_sd": float(D[new].sum(1).std()),
                     "diff": float(diff.sum()), "ci95": boot_ci(diff), "pooled": mcnemar(D[ref].ravel(), D[new].ravel())}
                if key == "levels":
                    t = {"local": t["ref"], "local_sd": t["ref_sd"], "fed": t["new"], "fed_sd": t["new_sd"],
                         **{k: t[k] for k in ("diff", "ci95", "pooled")}}
                out[key][lev][pt] = t
                p = t["pooled"]
                r0, r1 = (t["local"], t["fed"]) if key == "levels" else (t["ref"], t["new"])
                s0, s1 = (t["local_sd"], t["fed_sd"]) if key == "levels" else (t["ref_sd"], t["new_sd"])
                L.append(f"| {lev}{' h' if lev != 'full' else ''} | {pt} | {r0:.1f} ± {s0:.1f} | "
                         f"{r1:.1f} ± {s1:.1f} | {t['diff']:+.1f} [{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] | "
                         f"{p['ref_only']}/{p['new_only']}, p={p['p']:.3f} |")
    L += ["", "### Operating statistics (default threshold)", "",
          "| variant | FA/h | window FPR | median MTTD s | zone acc. | FL rounds (mean over zones) |",
          "|---|---|---|---|---|---|"]
    for lev in out["levels"]:
        for v in NAME:
            rr = [runs[s][f"{v}-{lev}"] for s in out["levels"][lev]["seeds"] if f"{v}-{lev}" in runs[s]]
            if not rr:
                continue

            def f(k, d=2):
                x = [r[k] for r in rr if r[k] is not None]
                return f"{np.mean(x):.{d}f} ± {np.std(x):.{d}f}" if x else "–"
            rounds = "–" if v == "local" else f"{np.mean([i['rounds'] for r in rr for i in r['train_info'].values()]):.1f}"
            L.append(f"| {v}-{lev} | {f('fa_per_hour')} | {f('window_fpr', 4)} | {f('median_mttd_s', 0)} | "
                     f"{f('zone_accuracy')} | {rounds} |")
    (ZFL_ROOT / "results" / "horizontal_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (ZFL_ROOT / "results" / "horizontal_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
