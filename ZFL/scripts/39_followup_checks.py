"""Follow-up checks of open points in the results (DESIGN.md 16.H; post-hoc, exploratory).

1. Tag-mean contrasts from the stored calib JSONs (M+inv-mean vs B2-mean, B2-mean vs B0).
2. eTaPR of the tag-mean variants at their P0 multipliers (saved models, no retraining).
3. Campaign drift (descriptive): standardised mean shift of the detector tags, A10 / A11 vs 2015 training.

Usage:  python scripts/39_followup_checks.py --seed 42     # -> results/followup_etapr_seed42.json
        python scripts/39_followup_checks.py --drift       # -> results/followup_drift.json
        python scripts/39_followup_checks.py --summary     # -> results/followup_summary.{md,json}
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cal = _load("calib34", "34_calibration.py")
et = _load("etapr26", "26_etapr.py")

from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition, zone_of  # noqa: E402
from gradrl.data import build_dataset  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k1_detector import K1Detector, persistent_alarms  # noqa: E402
from zfl.baselines import k1_inputs, tag_mean_ratio, zone_ratios  # noqa: E402
from zfl.vertical import VerticalDetector, vertical_scores  # noqa: E402

RES = ZFL_ROOT / "results"
SEEDS = (42, 43, 44, 45, 46)
POINTS = ("0.5", "1.0", "2.0")
MEAN_VARIANTS = ("B1-mean", "B2-mean", "M-mean", "M+inv-mean", "M-frozen-mean")
DISP = {"B0": "Central", "B1-mean": "Zone-Local (tag-mean)", "B2-mean": "Zone-Local+Inv (tag-mean)",
        "M-mean": "Split-Fusion (tag-mean)", "M+inv-mean": "Split-Fusion+Inv (tag-mean)",
        "M-frozen-mean": "Frozen-Fusion (tag-mean)"}


def run_etapr(seed: int) -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    names = list(partition([ds.features[i] for i in idx_all], zcfg))
    zone_of_f = {f: zone_of(f, zcfg) for f in ds.features}
    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    inv.fit(ds.X[(rs == "train") & (rc == "Normal")], ds.X[(rs == "val") & (rc == "Normal")])
    local = []
    for d in inv.inv:
        tags = d.get("actuators", []) + [d[k] for k in ("flow", "level", "actuator", "sensor") if d.get(k)] \
            + d.get("inflow", []) + d.get("outflow", [])
        local.append(len({zone_of_f[t] for t in tags}) == 1)
    local = np.array(local)
    flags = inv.evaluate(ds.X)[ds.end]
    any_all, any_loc = flags.any(1), flags[:, local].any(1)
    pers, k1cfg = cfg["k1"]["persistence"], cfg["k1"]

    calib = json.loads((RES / f"calib_seed{seed}.json").read_text(encoding="utf-8"))["variants"]
    stored = json.loads((RES / f"baselines_seed{seed}.json").read_text(encoding="utf-8"))["variants"]
    scored = sorted(p["attack"] for p in stored["B0"]["per_attack"])
    seq = ((ds.split == "test") & (ds.attack < 0)) | np.isin(ds.attack, scored)
    pos, ep = ds.end[seq], ds.episode[seq]
    att = ds.attack[seq]
    brk = np.r_[True, (np.diff(pos) != 1) | (ep[1:] != ep[:-1])]
    A = np.concatenate([et.runs(att == a, pos, brk) for a in scored])
    A = A[np.argsort(A[:, 0])]
    res = {"seed": seed, "design": "16.H", "variants": {}}

    def score(name: str, ratio: np.ndarray, inv_any: np.ndarray) -> None:
        res["variants"][name] = {}
        for x in POINTS:
            p0 = calib[name][x]["P0"]
            if p0["m"] is None:
                res["variants"][name][x] = None
                continue
            alarm = persistent_alarms(ratio > p0["m"], ds.episode, pers["k"], pers["n"]) | inv_any
            check = sum(bool(alarm[ds.attack == a].any()) for a in scored)
            assert check == p0["detected"], (name, x, check, p0["detected"])
            res["variants"][name][x] = {"m": p0["m"], "detected": check, **et.etapr(A, et.runs(alarm[seq], pos, brk))}
        r = res["variants"][name]["1.0"]
        print(f"[{time.time() - t0:5.0f}s] {name}: 1 FA/h eTaF1 {r['eTaF1']:.3f} (detected {r['detected']})", flush=True)

    art = ZFL_ROOT / "artifacts"
    dets = [(z, K1Detector.load(art / "B1" / f"seed{seed}" / z)) for z in names]
    R, _ = zone_ratios(ds, dets)
    Rm = tag_mean_ratio(ds, R, dets, k1cfg["threshold_quantile"], k1cfg["threshold_margin"])
    score("B1-mean", Rm.max(1), any_loc)
    score("B2-mean", Rm.max(1), any_all)
    del R, Rm, dets
    for model in ("M", "M-frozen"):
        v = VerticalDetector.load(art / model / f"seed{seed}")
        _, Mr, _ = vertical_scores(ds, v)
        score(f"{model}-mean", Mr.max(1), any_loc)
        if model == "M":
            score("M+inv-mean", Mr.max(1), any_all)
        del Mr, v
    (RES / f"followup_etapr_seed{seed}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


def run_drift() -> None:
    from zfl.sites import load_site
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    idx = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    feats = [ds.features[i] for i in idx]
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    ref = ds.X[(rs == "train") & (rc == "Normal")][:, idx]
    mu, sd = ref.mean(0), ref.std(0)
    sd = np.where(sd > 1e-9, sd, np.nan)
    out = {"design": "16.H", "tags": feats, "sites": {}}

    def shift(X: np.ndarray) -> dict:
        s = np.abs(X.mean(0) - mu) / sd
        ok = ~np.isnan(s)
        return {"per_tag": [None if np.isnan(v) else float(v) for v in s],
                "median": float(np.median(s[ok])), "n_gt1": int((s[ok] > 1).sum()), "n_tags": int(ok.sum())}

    out["sites"]["2015 test-period normal"] = shift(ds.X[(rs == "test") & (rc == "Normal")][:, idx])
    for name in ("A10", "A11"):
        s = load_site(name, ds.features)
        out["sites"][name] = shift(s.X[s.split == "train"][:, idx])
    for k, v in out["sites"].items():
        print(f"{k}: median shift {v['median']:.2f} sd, {v['n_gt1']} of {v['n_tags']} tags > 1 sd", flush=True)
    (RES / "followup_drift.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def summary() -> None:
    C = {s: json.loads((RES / f"calib_seed{s}.json").read_text(encoding="utf-8"))["variants"] for s in SEEDS}
    stored = json.loads((RES / "baselines_seed42.json").read_text(encoding="utf-8"))["variants"]
    scored = sorted(p["attack"] for p in stored["B0"]["per_attack"])

    def per_attack(v, x, p):
        return {a: float(np.mean([a in C[s][v][x][p]["detected_ids"] for s in SEEDS])) for a in scored}

    out = {"design": "16.H", "tests": {}, "etapr": {}, "paired_etaf1": {}}
    L = ["# Follow-up checks (DESIGN 16.H; post-hoc, exploratory)", "",
         "## 1. Tag-mean contrasts (attack-level, uncorrected)", "",
         "| FA/h | protocol | comparison | difference [95% CI] | p |", "|---|---|---|---|---|"]
    for x in POINTS:
        for p in ("P0", "P4"):
            for new, ref in (("M+inv-mean", "B2-mean"), ("B2-mean", "B0"), ("M-mean", "B1-mean"), ("M+inv-mean", "B0")):
                t = cal.attack_test(per_attack(new, x, p), per_attack(ref, x, p))
                out["tests"].setdefault(x, {}).setdefault(p, {})[f"{new} vs {ref}"] = t
                L.append(f"| {x} | {p} | {DISP[new]} - {DISP[ref]} | {t['diff']:+.1f} [{t['ci'][0]:+.1f}, {t['ci'][1]:+.1f}] | {t['p']:.3f} |")
    files = [RES / f"followup_etapr_seed{s}.json" for s in SEEDS]
    if all(f.exists() for f in files):
        E = [json.loads(f.read_text(encoding="utf-8"))["variants"] for f in files]
        L += ["", "## 2. eTaPR of the tag-mean variants at P0 (mean over 5 seeds)", "",
              "| variant | FA/h | detected | eTaR | eTaP | eTaF1 |", "|---|---|---|---|---|---|"]
        for v in MEAN_VARIANTS:
            for x in POINTS:
                rows = [e[v][x] for e in E if e[v][x] is not None]
                g = {k: float(np.mean([r[k] for r in rows])) for k in ("detected", "eTaR", "eTaP", "eTaF1")}
                out["etapr"].setdefault(v, {})[x] = g
                L.append(f"| {DISP[v]} | {x} | {g['detected']:.1f} | {g['eTaR']:.3f} | {g['eTaP']:.3f} | {g['eTaF1']:.3f} |")
        L += ["", "| comparison (eTaF1) | FA/h | per-seed diff | mean | seeds new > ref |", "|---|---|---|---|---|"]
        for new, ref in (("M-mean", "B1-mean"), ("M+inv-mean", "B2-mean")):
            for x in POINTS:
                dd = [e[new][x]["eTaF1"] - e[ref][x]["eTaF1"] for e in E]
                out["paired_etaf1"].setdefault(f"{new} vs {ref}", {})[x] = {"diffs": dd, "mean": float(np.mean(dd))}
                L.append(f"| {DISP[new]} - {DISP[ref]} | {x} | {', '.join(f'{d:+.3f}' for d in dd)} | {np.mean(dd):+.3f} | "
                         f"{sum(d > 0 for d in dd)}/5 |")
    dr = RES / "followup_drift.json"
    if dr.exists():
        D = json.loads(dr.read_text(encoding="utf-8"))
        out["drift"] = {k: {"median": v["median"], "n_gt1": v["n_gt1"], "n_tags": v["n_tags"]} for k, v in D["sites"].items()}
        L += ["", "## 3. Campaign drift (descriptive)", "",
              "Standardised mean shift |mean - mean_2015train| / sd_2015train over the detector tags.", "",
              "| data | median shift (sd) | tags > 1 sd |", "|---|---|---|"]
        for k, v in D["sites"].items():
            L.append(f"| {k} | {v['median']:.2f} | {v['n_gt1']} of {v['n_tags']} |")
    (RES / "followup_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (RES / "followup_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--drift", action="store_true")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    if a.summary:
        summary()
    elif a.drift:
        run_drift()
    else:
        run_etapr(a.seed if a.seed is not None else 42)
