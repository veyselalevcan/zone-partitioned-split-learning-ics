"""Aggregate B0/B1/B2 over seeds and test them (DESIGN.md 5.3-5.5, gate G2).

For every operating point (default threshold, 0.5 / 1 / 2 FA/h) and attack subset
(all 36, cross-zone documented / measured / either, intra-zone = not either):
  - detected attacks per seed, mean +- sd
  - McNemar exact, B1 vs B0 and B2 vs B0, per seed and pooled over seeds (discordant pairs summed)
  - bootstrap 95 % CI over attacks of the per-attack detection difference (seed-averaged)
Localisation: zone accuracy per variant (bootstrap CI of B1 - B0 over attacks detected by both).

Usage:  python scripts/02_baseline_stats.py [--tag _smoke]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402

POINTS = ["default", "at_0.5", "at_1.0", "at_2.0"]
VARIANTS = ["B0", "B1", "B2", "B1-mean", "B2-mean"]


def detected(r: dict, point: str) -> set[int]:
    if point == "default":
        return {p["attack"] for p in r["per_attack"] if p["detected"]}
    return set(r[point]["detected_ids"])


def mcnemar(ref: np.ndarray, new: np.ndarray) -> dict:
    a, b = int((ref & ~new).sum()), int((~ref & new).sum())
    return {"ref_only": a, "new_only": b, "p": float(binomtest(b, a + b, 0.5).pvalue) if a + b else 1.0}


def boot_ci(diff: np.ndarray, n: int = 10000, seed: int = 0) -> list[float]:
    rng = np.random.default_rng(seed)
    s = diff[rng.integers(0, len(diff), (n, len(diff)))].sum(1)
    return [float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))]


def main(tag: str) -> None:
    runs = {int(f.stem.split("seed")[1]): json.loads(f.read_text())
            for f in sorted((ZFL_ROOT / "results").glob(f"baselines{tag}_seed*.json"))}
    if not runs:
        raise SystemExit("no results")
    lab = pd.read_csv(ZFL_ROOT.parent / "labels" / "cross_stage_2015.csv").set_index("id")
    ids = sorted(p["attack"] for p in next(iter(runs.values()))["variants"]["B0"]["per_attack"])
    either = lab.doc_cross_zone | lab.measured_cross_zone
    subsets = {"all": ids,
               "cross_doc": [i for i in ids if lab.loc[i, "doc_cross_zone"]],
               "cross_measured": [i for i in ids if lab.loc[i, "measured_cross_zone"]],
               "cross_either": [i for i in ids if either.loc[i]],
               "intra": [i for i in ids if not either.loc[i]]}
    seeds = sorted(runs)
    out = {"seeds": seeds, "subsets": {k: len(v) for k, v in subsets.items()}, "points": {}}
    lines = [f"Seeds {seeds}. Detected attacks (K1 + invariants), mean ± sd over seeds; "
             "McNemar pooled over seeds (ref_only / new_only, p).", ""]
    for pt in POINTS:
        out["points"][pt] = {}
        cmp = VARIANTS[1:]
        lines += [f"### {pt}", "", "| subset (n) | " + " | ".join(VARIANTS) + " | "
                  + " | ".join(f"{v} vs B0" for v in cmp) + " | " + " | ".join(f"{v}−B0 CI" for v in cmp) + " |",
                  "|---" * (1 + len(VARIANTS) + 2 * len(cmp)) + "|"]
        for sname, sids in subsets.items():
            if not sids:
                continue
            D = {v: np.array([[i in detected(runs[s]["variants"][v], pt) for i in sids] for s in seeds]) for v in VARIANTS}
            row = {v: {"mean": float(D[v].sum(1).mean()), "sd": float(D[v].sum(1).std()),
                       "per_seed": D[v].sum(1).tolist()} for v in VARIANTS}
            for v in cmp:
                per_seed = [mcnemar(D["B0"][k], D[v][k]) for k in range(len(seeds))]
                pooled = mcnemar(D["B0"].ravel(), D[v].ravel())
                diff = D[v].mean(0) - D["B0"].mean(0)
                row[f"{v}_vs_B0"] = {"per_seed": per_seed, "pooled": pooled, "diff": float(diff.sum()),
                                     "ci95": boot_ci(diff),
                                     "lost_ids": [i for i, x in zip(sids, D["B0"].any(0) & ~D[v].any(0)) if x],
                                     "gained_ids": [i for i, x in zip(sids, ~D["B0"].any(0) & D[v].any(0)) if x]}
            out["points"][pt][sname] = row

            def cell(v):
                return f"{row[v]['mean']:.1f} ± {row[v]['sd']:.1f}"

            def test(v):
                p = row[f"{v}_vs_B0"]["pooled"]
                return f"{p['ref_only']}/{p['new_only']}, p={p['p']:.3f}"

            def ci(v):
                c = row[f"{v}_vs_B0"]
                return f"{c['diff']:+.1f} [{c['ci95'][0]:+.1f}, {c['ci95'][1]:+.1f}]"
            lines.append(f"| {sname} ({len(sids)}) | " + " | ".join(cell(v) for v in VARIANTS) + " | "
                         + " | ".join(test(v) for v in cmp) + " | " + " | ".join(ci(v) for v in cmp) + " |")
        lines.append("")

    # operating statistics and localisation
    lines += ["### Operating statistics (default threshold)", "",
              "| variant | FA/h | window FPR | median MTTD s | zone acc. | asset acc. | m @1 FA/h |",
              "|---|---|---|---|---|---|---|"]
    out["operating"] = {}
    for v in VARIANTS:
        rs = [runs[s]["variants"][v] for s in seeds]
        o = {k: [r[k] for r in rs] for k in ("fa_per_hour", "window_fpr", "median_mttd_s", "zone_accuracy", "asset_accuracy")}
        o["m_at_1"] = [r["at_1.0"]["m"] for r in rs]
        out["operating"][v] = o

        def f(x, d=2):
            x = [y for y in x if y is not None]
            return f"{np.mean(x):.{d}f} ± {np.std(x):.{d}f}" if x else "–"
        lines.append(f"| {v} | {f(o['fa_per_hour'])} | {f(o['window_fpr'], 4)} | {f(o['median_mttd_s'], 0)} | "
                     f"{f(o['zone_accuracy'])} | {f(o['asset_accuracy'])} | {f(o['m_at_1'])} |")
    # zone localisation on attacks where both have a K1 alarm
    zl = {}
    for v in VARIANTS[1:]:
        d = []
        for s in seeds:
            a = {p["attack"]: p["zone_correct"] for p in runs[s]["variants"]["B0"]["per_attack"]}
            b = {p["attack"]: p["zone_correct"] for p in runs[s]["variants"][v]["per_attack"]}
            d += [float(b[i]) - float(a[i]) for i in ids if a[i] is not None and b[i] is not None]
        d = np.array(d)
        zl[v] = {"n_pairs": len(d), "mean_diff": float(d.mean()) if len(d) else None,
                 "ci95": [x / len(d) for x in boot_ci(d)] if len(d) else None}
    out["zone_localisation_vs_B0"] = zl
    lines += ["", f"Zone localisation vs B0 (paired, attacks with a K1 alarm in both): {json.dumps(zl)}"]

    (ZFL_ROOT / "results" / f"baselines{tag}_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (ZFL_ROOT / "results" / f"baselines{tag}_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="")
    main(ap.parse_args().tag)
