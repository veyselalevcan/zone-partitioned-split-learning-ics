"""M / M+inv / M-frozen against B0 and B1 over seeds (DESIGN.md 5.4, 5.5 reframed H1, gate G3).

Each vertical variant is compared with B0 and with the B1 variant of the same aggregation
(max: B1, tag-mean: B1-mean). Same statistics as 02_baseline_stats.py.

Usage:  python scripts/05_vertical_stats.py [--tag _smoke]
"""

from __future__ import annotations

import argparse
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

VERTICAL = ["M", "M+inv", "M-frozen", "M-mean", "M+inv-mean", "M-frozen-mean"]


def ref_b1(v: str) -> str:
    return "B1-mean" if v.endswith("-mean") else "B1"


def main(tag: str) -> None:
    runs = {}
    for f in sorted((ZFL_ROOT / "results").glob(f"vertical{tag}_seed*.json")):
        s = int(f.stem.split("seed")[1])
        b = ZFL_ROOT / "results" / f"baselines{tag}_seed{s}.json"
        if b.exists():
            runs[s] = {**json.loads(b.read_text(encoding="utf-8"))["variants"],
                       **json.loads(f.read_text(encoding="utf-8"))["variants"]}
    if not runs:
        raise SystemExit("no results")
    seeds = sorted(runs)
    lab = pd.read_csv(ZFL_ROOT.parent / "labels" / "cross_stage_2015.csv").set_index("id")
    ids = sorted(p["attack"] for p in runs[seeds[0]]["B0"]["per_attack"])
    either = lab.doc_cross_zone | lab.measured_cross_zone
    subsets = {"all": ids,
               "cross_doc": [i for i in ids if lab.loc[i, "doc_cross_zone"]],
               "cross_either": [i for i in ids if either.loc[i]],
               "intra": [i for i in ids if not either.loc[i]]}
    shown = ["B0", "B1", "B1-mean", "B2"] + VERTICAL
    out = {"seeds": seeds, "points": {}}
    lines = [f"Seeds {seeds}. Detected attacks (K1 + invariants), mean ± sd. Tests: pooled McNemar "
             "(ref_only / new_only, p) and bootstrap 95 % CI of the difference.", ""]
    for pt in POINTS:
        out["points"][pt] = {}
        lines += [f"### {pt}", "", "| subset (n) | " + " | ".join(shown) + " |", "|---" * (len(shown) + 1) + "|"]
        tests = []
        for sname, sids in subsets.items():
            D = {v: np.array([[i in detected(runs[s][v], pt) for i in sids] for s in seeds]) for v in shown}
            row = {v: {"mean": float(D[v].sum(1).mean()), "sd": float(D[v].sum(1).std())} for v in shown}
            for v in VERTICAL:
                for ref in ("B0", ref_b1(v)):
                    diff = D[v].mean(0) - D[ref].mean(0)
                    t = {"pooled": mcnemar(D[ref].ravel(), D[v].ravel()), "diff": float(diff.sum()),
                         "ci95": boot_ci(diff),
                         "lost_ids": [i for i, x in zip(sids, D[ref].any(0) & ~D[v].any(0)) if x],
                         "gained_ids": [i for i, x in zip(sids, ~D[ref].any(0) & D[v].any(0)) if x]}
                    row[f"{v}_vs_{ref}"] = t
                    p = t["pooled"]
                    tests.append(f"| {sname} | {v} vs {ref} | {t['diff']:+.1f} [{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] "
                                 f"| {p['ref_only']}/{p['new_only']}, p={p['p']:.3f} |")
            out["points"][pt][sname] = row
            lines.append(f"| {sname} ({len(sids)}) | " + " | ".join(f"{row[v]['mean']:.1f} ± {row[v]['sd']:.1f}"
                                                               for v in shown) + " |")
        lines += ["", "| subset | comparison | difference [CI] | McNemar |", "|---|---|---|---|", *tests, ""]

    lines += ["### Operating statistics (default threshold)", "",
              "| variant | FA/h | window FPR | median MTTD s | zone acc. | asset acc. |", "|---|---|---|---|---|---|"]
    out["operating"] = {}
    for v in shown:
        o = {k: [runs[s][v][k] for s in seeds] for k in ("fa_per_hour", "window_fpr", "median_mttd_s",
                                                       "zone_accuracy", "asset_accuracy")}
        out["operating"][v] = o

        def f(x, d=2):
            x = [y for y in x if y is not None]
            return f"{np.mean(x):.{d}f} ± {np.std(x):.{d}f}" if x else "–"
        lines.append(f"| {v} | {f(o['fa_per_hour'])} | {f(o['window_fpr'], 4)} | {f(o['median_mttd_s'], 0)} | "
                     f"{f(o['zone_accuracy'])} | {f(o['asset_accuracy'])} |")

    # zone localisation, paired over attacks with a K1 alarm in both (H1 reframed, H2)
    lines += ["", "### Zone localisation, paired", "", "| comparison | pairs | mean difference [CI] |", "|---|---|---|"]
    out["zone_localisation"] = {}
    for v in VERTICAL:
        for ref in ("B0", ref_b1(v)):
            d = []
            for s in seeds:
                a = {p["attack"]: p["zone_correct"] for p in runs[s][ref]["per_attack"]}
                b = {p["attack"]: p["zone_correct"] for p in runs[s][v]["per_attack"]}
                d += [float(b[i]) - float(a[i]) for i in ids if a[i] is not None and b[i] is not None]
            d = np.array(d)
            ci = [x / len(d) for x in boot_ci(d)] if len(d) else [None, None]
            out["zone_localisation"][f"{v}_vs_{ref}"] = {"n": len(d), "mean": float(d.mean()) if len(d) else None, "ci95": ci}
            if len(d):
                lines.append(f"| {v} vs {ref} | {len(d)} | {d.mean():+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}] |")

    # reframed H1 check (DESIGN 5.5), per aggregation
    lines += ["", "### Reframed H1 (DESIGN 5.5)", ""]
    for v in ("M", "M-mean"):
        r = out["points"]["at_1.0"]["all"]
        vb1, vb0 = r[f"{v}_vs_{ref_b1(v)}"], r[f"{v}_vs_B0"]
        loc = out["zone_localisation"][f"{v}_vs_{ref_b1(v)}"]
        ok = [vb1["diff"] >= 3 and vb1["pooled"]["p"] < 0.05, vb0["diff"] >= -1,
              loc["ci95"][0] is not None and loc["ci95"][0] > 0]
        lines.append(f"- {v}: M−B1 at 1 FA/h {vb1['diff']:+.1f} (p={vb1['pooled']['p']:.3f}) → {ok[0]}; "
                     f"M−B0 {vb0['diff']:+.1f} → {ok[1]}; localisation vs B1 CI low {loc['ci95'][0]} → {ok[2]}; "
                     f"**H1 {'met' if all(ok) else 'not met'}**")
        out[f"H1_{v}"] = ok

    (ZFL_ROOT / "results" / f"vertical{tag}_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (ZFL_ROOT / "results" / f"vertical{tag}_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="")
    main(ap.parse_args().tag)
