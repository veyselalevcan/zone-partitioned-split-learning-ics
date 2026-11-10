"""Attack-level tests (DESIGN.md 11): the attack, not the seed x attack pair, is the unit.

Reads the existing baselines*/vertical* seed files; trains and evaluates nothing.

Usage:  python scripts/23_attack_level_stats.py
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402

_spec = importlib.util.spec_from_file_location("bstats", Path(__file__).with_name("02_baseline_stats.py"))
bstats = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bstats)
detected, mcnemar, boot_ci = bstats.detected, bstats.mcnemar, bstats.boot_ci

POINTS = ["at_0.5", "at_1.0", "at_2.0"]
PAIRS = [("M", "B1"), ("M", "B0"), ("M+inv", "B0"), ("M+inv", "B2"), ("B1", "B0"), ("B2", "B0")]
NI_MARGIN = -1.0  # DESIGN 5.5: M+inv >= B0 - 1 at 1 FA/h


def signflip_p(d: np.ndarray, n_mc: int = 200_000, seed: int = 0) -> tuple[float, str]:
    nz = d[d != 0]
    if len(nz) == 0:
        return 1.0, "exact"
    obs = abs(nz.sum())
    if len(nz) <= 20:
        signs = np.array(list(itertools.product((-1.0, 1.0), repeat=len(nz))))
        return float((np.abs(signs @ nz) >= obs - 1e-12).mean()), "exact"
    rng = np.random.default_rng(seed)
    signs = rng.choice((-1.0, 1.0), size=(n_mc, len(nz)))
    return float(((np.abs(signs @ nz) >= obs - 1e-12).sum() + 1) / (n_mc + 1)), "mc"


def load(tag: str) -> dict:
    runs = {}
    for f in sorted((ZFL_ROOT / "results").glob(f"vertical{tag}_seed*.json")):
        s = int(f.stem.split("seed")[1])
        b = ZFL_ROOT / "results" / f"baselines{tag}_seed{s}.json"
        if b.exists():
            runs[s] = {**json.loads(b.read_text(encoding="utf-8"))["variants"],
                       **json.loads(f.read_text(encoding="utf-8"))["variants"]}
    return runs


def analyse(tag: str) -> dict:
    runs = load(tag)
    seeds = sorted(runs)
    ids = sorted(p["attack"] for p in runs[seeds[0]]["B0"]["per_attack"])
    out = {"seeds": seeds, "n_attacks": len(ids), "tests": []}
    for pt in POINTS:
        D = {v: np.array([[i in detected(runs[s][v], pt) for i in ids] for s in seeds])
             for v in {x for p in PAIRS for x in p}}
        for new, ref in PAIRS:
            d = D[new].mean(0) - D[ref].mean(0)
            p_perm, kind = signflip_p(d)
            maj_new, maj_ref = D[new].mean(0) >= 0.5, D[ref].mean(0) >= 0.5
            a, b = int((maj_ref & ~maj_new).sum()), int((~maj_ref & maj_new).sum())
            out["tests"].append({
                "point": pt, "new": new, "ref": ref, "diff": float(d.sum()), "ci95": boot_ci(d),
                "n_nonzero": int((d != 0).sum()), "perm_p": p_perm, "perm_kind": kind,
                "majority": {"ref_only": a, "new_only": b,
                             "p": float(binomtest(b, a + b, 0.5).pvalue) if a + b else 1.0},
                "pooled": mcnemar(D[ref].ravel(), D[new].ravel())})
    return out


FL_RUNS = {"C0": "fed", "C1": "fedC1", "C1@25": "fedC1@25", "C1@50": "fedC1@50", "C2": "fedC2", "C3": "fedC3",
           "C4 (C*)": "fedC4", "C5": "fedC5", "C*-fedper": "fedperC4"}
FL_SRC = {"C1@25": "C1", "C1@50": "C1", "C4 (C*)": "C4", "C*-fedper": "C4per"}


def test_row(new: np.ndarray, ref: np.ndarray) -> dict:
    d = new.mean(0) - ref.mean(0)
    p_perm, kind = signflip_p(d)
    mn, mr = new.mean(0) >= 0.5, ref.mean(0) >= 0.5
    a, b = int((mr & ~mn).sum()), int((~mr & mn).sum())
    return {"diff": float(d.sum()), "ci95": boot_ci(d), "n_nonzero": int((d != 0).sum()),
            "perm_p": p_perm, "perm_kind": kind,
            "majority": {"ref_only": a, "new_only": b, "p": float(binomtest(b, a + b, 0.5).pvalue) if a + b else 1.0},
            "pooled": mcnemar(ref.ravel(), new.ravel())}


def analyse_fl() -> dict | None:
    f = ZFL_ROOT / "results" / "phase8_fl_compact.json"
    if not f.exists():
        return None
    c = json.loads(f.read_text(encoding="utf-8"))
    seeds = sorted(c["L"])
    out = {"seeds": seeds, "tests": []}
    for lvl in ("4", "16"):
        ids = c["L"][seeds[0]][f"local-{lvl}"]["attacks"]
        for pt in POINTS:
            ref = np.array([[i in c["L"][s][f"local-{lvl}"]["ids"][pt] for i in ids] for s in seeds])
            for name, run in FL_RUNS.items():
                src = c[FL_SRC.get(name, name)]
                new = np.array([[i in src[s][f"{run}-{lvl}"]["ids"][pt] for i in ids] for s in seeds])
                out["tests"].append({"level_h": lvl, "point": pt, "config": name, **test_row(new, ref)})
    return out


def holm(ps: dict[str, float]) -> dict[str, float]:
    order = sorted(ps, key=ps.get)
    adj, run = {}, 0.0
    for k, name in enumerate(order):
        run = max(run, min(1.0, (len(order) - k) * ps[name]))
        adj[name] = run
    return adj


def main() -> None:
    res = {"d8": analyse(""), "d16": analyse("_d16")}
    fl = analyse_fl()
    lines = ["# Attack-level tests (DESIGN 11), SWaT 2015", "",
             "Unit = attack (36). diff = sum over attacks of the per-attack mean difference over seeds.",
             "perm = two-sided sign-flip permutation test; majority = McNemar on attacks detected in at",
             "least half of the seeds; pooled = the seed x attack McNemar of 5.4 (for comparison).", ""]
    for key, r in res.items():
        lines += [f"## {key}, seeds {r['seeds']}", "",
                  "| point | comparison | diff [95 % CI] | attacks with d != 0 | perm p | majority (ref/new, p) | pooled (ref/new, p) |",
                  "|---|---|---|---|---|---|---|"]
        for t in r["tests"]:
            lines.append(
                f"| {t['point'][3:]} FA/h | {t['new']} vs {t['ref']} | {t['diff']:+.1f} "
                f"[{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] | {t['n_nonzero']} | {t['perm_p']:.4f} ({t['perm_kind']}) | "
                f"{t['majority']['ref_only']}/{t['majority']['new_only']}, {t['majority']['p']:.3f} | "
                f"{t['pooled']['ref_only']}/{t['pooled']['new_only']}, {t['pooled']['p']:.4f} |")
        lines.append("")
    d8 = {(t["point"], t["new"], t["ref"]): t for t in res["d8"]["tests"]}
    h1, ni = d8[("at_1.0", "M", "B1")], d8[("at_1.0", "M+inv", "B0")]
    res["confirmatory"] = {"H1_M_vs_B1_perm_p": h1["perm_p"],
                           "noninferiority_Minv_vs_B0": {"ci_low": ni["ci95"][0], "margin": NI_MARGIN,
                                                         "holds": ni["ci95"][0] > NI_MARGIN}}
    if fl:
        res["fl"] = fl
        lines += [f"## Horizontal FL: config vs local (Colab runs), seeds {fl['seeds']}", "",
                  "| level | point | config | diff [95 % CI] | attacks with d != 0 | perm p | majority (local/cfg, p) | pooled (local/cfg, p) |",
                  "|---|---|---|---|---|---|---|---|"]
        for t in fl["tests"]:
            lines.append(
                f"| {t['level_h']} h | {t['point'][3:]} FA/h | {t['config']} | {t['diff']:+.1f} "
                f"[{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] | {t['n_nonzero']} | {t['perm_p']:.4f} | "
                f"{t['majority']['ref_only']}/{t['majority']['new_only']}, {t['majority']['p']:.3f} | "
                f"{t['pooled']['ref_only']}/{t['pooled']['new_only']}, {t['pooled']['p']:.4f} |")
        lines.append("")
        cs = {t["level_h"]: t for t in fl["tests"] if t["config"] == "C4 (C*)" and t["point"] == "at_1.0"}
        raw = {"H1: M vs B1": h1["perm_p"], "RQ6: C* vs local, 4 h": cs["4"]["perm_p"],
               "RQ6: C* vs local, 16 h": cs["16"]["perm_p"]}
        adj = holm(raw)
        res["confirmatory"]["holm"] = {k: {"perm_p": raw[k], "holm_p": adj[k]} for k in raw}
    lines += ["## Confirmatory items", "",
              f"- H1 (M vs B1 at 1 FA/h): diff {h1['diff']:+.1f}, permutation p = {h1['perm_p']:.4f}, "
              f"majority p = {h1['majority']['p']:.3f}, pooled p = {h1['pooled']['p']:.4f}.",
              f"- Non-inferiority (M+inv vs B0 at 1 FA/h, margin {NI_MARGIN:+.0f}): CI low {ni['ci95'][0]:+.1f} "
              f"-> {'holds' if ni['ci95'][0] > NI_MARGIN else 'does not hold'}."]
    if fl:
        lines += ["- Holm over the three confirmatory tests (permutation p -> adjusted): "
                  + "; ".join(f"{k}: {v['perm_p']:.4f} -> {v['holm_p']:.4f}"
                              for k, v in res["confirmatory"]["holm"].items()) + "."]
    else:
        lines += ["- Holm correction pending: `phase8_fl_compact.json` not found."]
    lines.append("")
    (ZFL_ROOT / "results" / "attack_level_stats.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (ZFL_ROOT / "results" / "attack_level_stats.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
