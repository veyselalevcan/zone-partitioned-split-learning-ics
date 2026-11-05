"""Phase 8.3 summary (DESIGN 10): every FL configuration vs local-only training, per 2015 data level.

Input: results/phase8_fl_compact.json (20_fl_compact.py). Same statistics as 12_horizontal_stats.py
(pooled McNemar over seeds, bootstrap CI of the summed per-attack difference), only on seeds that have
both runs. Output: results/phase8_fl_summary.{json,md}

Usage:  python scripts/21_fl_ablation_stats.py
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
mcnemar, boot_ci = bstats.mcnemar, bstats.boot_ci

LEVELS = ["4", "16"]
POINTS = ["at_0.5", "at_1.0", "at_2.0", "mono_1.0"]
ATTACKS = 36


def variants(data: dict) -> list[tuple[str, str, str]]:
    """(label, file tag, key prefix) of every federated configuration present."""
    out = [("C0", "C0", "fed"), ("C1", "C1", "fedC1"), ("C1@25", "C1", "fedC1@25"), ("C1@50", "C1", "fedC1@50")]
    out += [(c, c, f"fed{c}") for c in ("C2", "C3", "C4", "C5")]
    out += [(f"{c}-fedper", f"{c}per", "fedper" if c == "C0" else f"fedper{c}") for c in
            ("C0", "C1", "C2", "C3", "C4", "C5")]
    return [v for v in out if v[1] in data]


def runs(data: dict, tag: str, key: str) -> dict[str, dict]:
    return {s: d[key] for s, d in data.get(tag, {}).items() if key in d}


def main() -> None:
    data = json.loads((ZFL_ROOT / "results" / "phase8_fl_compact.json").read_text())
    ids = next(iter(data["L"].values()))["local-4"]["attacks"]
    assert len(ids) == ATTACKS
    out = {"tests": {}, "ops": {}, "convergence": {}}
    L = ["# Phase 8.3: FL ablation vs local-only training (SWaT 2015 site + A10 + A11)", "",
         "Detected of 36 attacks (zone max ratio + 9 invariants), mean ± sd over seeds; config − local: "
         "difference [bootstrap 95 % CI], pooled McNemar (local-only / config-only, p). "
         "mono_1.0 = monotone-branch rule (DESIGN 8.2).", ""]
    for lev in LEVELS:
        loc = runs(data, "L", f"local-{lev}")
        L += [f"## 2015 normal data: {lev} h", "",
              "| config | seeds | point | local | config | config − local | McNemar |", "|---|---|---|---|---|---|---|"]
        for lab, tag, pre in variants(data):
            new = runs(data, tag, f"{pre}-{lev}")
            seeds = sorted(set(new) & set(loc))
            if not seeds:
                continue
            for pt in POINTS:
                if not all(pt in loc[s]["ids"] and pt in new[s]["ids"] for s in seeds):
                    continue
                D = {k: np.array([[i in r[s]["ids"][pt] for i in ids] for s in seeds]) for k, r in
                     (("ref", loc), ("new", new))}
                diff = D["new"].mean(0) - D["ref"].mean(0)
                t = {"seeds": seeds, "local": float(D["ref"].sum(1).mean()), "local_sd": float(D["ref"].sum(1).std()),
                     "cfg": float(D["new"].sum(1).mean()), "cfg_sd": float(D["new"].sum(1).std()),
                     "diff": float(diff.sum()), "ci95": boot_ci(diff), "pooled": mcnemar(D["ref"].ravel(), D["new"].ravel())}
                out["tests"].setdefault(lev, {}).setdefault(lab, {})[pt] = t
                p = t["pooled"]
                L.append(f"| {lab} | {len(seeds)} | {pt} | {t['local']:.1f} ± {t['local_sd']:.1f} | "
                         f"{t['cfg']:.1f} ± {t['cfg_sd']:.1f} | {t['diff']:+.1f} [{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] | "
                         f"{p['ref_only']}/{p['new_only']}, p={p['p']:.3f} |")
        L += ["", "| run | FA/h (default) | window FPR | zone acc. | on-share @1 FA/h | FL rounds | "
                  "2015-site val loss (C* criterion) |", "|---|---|---|---|---|---|---|"]
        for lab, tag, pre in [("local", "L", "local")] + variants(data):
            rr = list(runs(data, tag, f"{pre}-{lev}").values())
            if not rr:
                continue

            def f(get, d=2):
                x = [v for v in map(get, rr) if v is not None]
                return (f"{np.mean(x):.{d}f} ± {np.std(x):.{d}f}", float(np.mean(x))) if x else ("–", None)
            cols = {"fa_h": f(lambda r: r["fa_per_hour"]), "fpr": f(lambda r: r["window_fpr"], 4),
                    "zone_acc": f(lambda r: r["zone_accuracy"]), "on_share": f(lambda r: r.get("on_share_1.0"), 3),
                    "rounds": f(lambda r: r["rounds"], 1),
                    "site_val": f(lambda r: r.get("sel_site_val"), 5)}
            out["ops"].setdefault(lev, {})[lab] = {k: v[1] for k, v in cols.items()}
            L.append(f"| {lab}-{lev} | " + " | ".join(v[0] for v in cols.values()) + " |")
        hs = [r["history"]["site_val_2015"] for r in runs(data, "C1", f"fedC1-{lev}").values() if r["history"]]
        if hs:
            n = max(map(len, hs))
            curve = np.mean([h + [h[-1]] * (n - len(h)) for h in hs], 0)
            pts = [r for r in (1, 5, 10, 25, 50, 75, 100) if r <= n]
            out["convergence"][lev] = curve.tolist()
            L += ["", f"C1 convergence ({len(hs)} seeds): mean 2015-site validation loss at round "
                  + ", ".join(f"{r}: {curve[r - 1]:.5f}" for r in pts), ""]
    (ZFL_ROOT / "results" / "phase8_fl_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (ZFL_ROOT / "results" / "phase8_fl_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
