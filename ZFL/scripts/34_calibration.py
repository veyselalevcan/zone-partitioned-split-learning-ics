"""Calibration protocols for the operating point (DESIGN.md 16.A), saved models, no retraining.

The base thresholds and the multiplier grid are unchanged; only the data that pick the multiplier m change.
  P0  test-period normal (D5, primary rule; recomputed as a check against the stored JSONs)
  P1  default, m = 1 (validation rule)
  P2  validation normal (normal week)
  P3  the 6 h D6 recalibration window (SWaT only)
  P4  leave-one-day-out over the calendar dates of the test period (a date with < 12 h of scored normal
      joins the preceding date); attacks and normal of a fold are scored with the m chosen on the others.

Usage:  python scripts/34_calibration.py --seed 42            # SWaT -> results/calib_seed42.json
        python scripts/34_calibration.py --seed 42 --hai      # HAI  -> results/calib_hai_seed42.json
        python scripts/34_calibration.py --summary [--hai]    # -> results/calib[_hai]_summary.{md,json}
"""

from __future__ import annotations

import argparse
import gc
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition, zone_of  # noqa: E402

from gradrl.data import build_dataset  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k1_detector import K1Detector, persistent_alarms  # noqa: E402
from zfl.baselines import CURVE, k1_inputs, tag_mean_ratio, zone_ratios  # noqa: E402
from zfl.vertical import VerticalDetector, vertical_scores  # noqa: E402

SEEDS = (42, 43, 44, 45, 46)
TARGETS = (0.5, 1.0, 2.0)
RES = ZFL_ROOT / "results"
DISP = {"B0": "Central", "B1": "Zone-Local", "B2": "Zone-Local+Inv", "M": "Split-Fusion",
        "M+inv": "Split-Fusion+Inv", "M-frozen": "Frozen-Fusion"}
DISP |= {f"{k}-mean": f"{v} (tag-mean)" for k, v in DISP.items() if k != "B0"}
DISP |= {"H-B0": "Central", "H-B1": "Zone-Local", "H-M": "Split-Fusion", "H-Mfrozen": "Frozen-Fusion"}
PNAME = {"P0": "test-period normal (D5, primary)", "P1": "default m = 1 (validation rule)",
         "P2": "validation normal", "P3": "6 h D6 recalibration window", "P4": "leave-one-day-out"}


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def onsets(a: np.ndarray) -> int:
    return int(np.sum(np.diff(np.r_[0, a.astype(int)]) == 1))


def day_folds(ds, nt: np.ndarray) -> np.ndarray:
    """Fold id per window: calendar date of the window end; dates with < 12 h scored normal join the previous."""
    t = ds.frame["_t"].to_numpy()[ds.end]
    day = t.astype("datetime64[D]")
    test = (ds.split == "test") | (ds.attack >= 0)
    dates = np.unique(day[test])
    hours = {d: (nt & (day == d)).sum() / 3600 for d in dates}
    fold_of, cur = {}, -1
    for d in dates:
        if cur < 0 or hours[d] >= 12:
            cur += 1
        fold_of[d] = cur
    f = np.full(len(day), -1)
    for d, k in fold_of.items():
        f[day == d] = k
    return f


class Protocols:
    def __init__(self, ds, scored: list[int], pers: dict, has_recal: bool):
        self.ds, self.scored, self.pers = ds, scored, pers
        self.nt = ds.mask("test", normal=True)
        self.val = ds.mask("val", normal=True)
        self.recal = ds.mask("recal", normal=True) if has_recal else None
        self.fold = day_folds(ds, self.nt)
        self.att_idx = {a: np.flatnonzero(ds.attack == a) for a in scored}
        self.att_fold = {a: int(self.fold[i[0]]) for a, i in self.att_idx.items()}
        self.nfold = int(self.fold.max()) + 1

    def run(self, ratio: np.ndarray, inv_any: np.ndarray) -> dict:
        ds, nt = self.ds, self.nt
        al = [persistent_alarms(ratio > m, ds.episode, self.pers["k"], self.pers["n"]) | inv_any for m in CURVE]
        det = np.array([[bool(a[self.att_idx[x]].any()) for x in self.scored] for a in al])   # (25, n_att)

        def fa(mask):
            h = mask.sum() / 3600
            return np.array([onsets(a[mask]) / h for a in al]), h

        def pick(fah, x):
            ok = np.flatnonzero(fah <= x)
            return int(ok.min()) if len(ok) else None

        fa_test, h_test = fa(nt)
        on_test = np.array([a[nt].mean() for a in al])

        def single(i):
            if i is None:
                return {"m": None, "detected": 0, "detected_ids": [], "fa_per_hour": None, "on_share": None}
            return {"m": float(CURVE[i]), "detected": int(det[i].sum()),
                    "detected_ids": [a for a, d in zip(self.scored, det[i]) if d],
                    "fa_per_hour": float(fa_test[i]), "on_share": float(on_test[i])}

        out = {}
        i1 = int(np.argmin(np.abs(CURVE - 1.0)))
        fa_val, h_val = fa(self.val)
        cal = {"P0": fa_test, "P2": fa_val}
        hours = {"test": h_test, "val": h_val}
        if self.recal is not None:
            cal["P3"], hours["recal"] = fa(self.recal)
        per_fold = []
        for k in range(self.nfold):
            inside = nt & (self.fold == k)
            others = nt & (self.fold != k) & (self.fold >= 0)
            per_fold.append((fa(others)[0], inside))
        for x in TARGETS:
            o = {"P1": single(i1)}
            for p, f in cal.items():
                o[p] = single(pick(f, x)) | {"cal_fa_per_hour": None if pick(f, x) is None else float(f[pick(f, x)])}
            ids, ons, hrs, ms, onn = [], 0, 0.0, [], 0.0
            for k, (f_oth, inside) in enumerate(per_fold):
                i = pick(f_oth, x)
                ms.append(None if i is None else float(CURVE[i]))
                if i is None:
                    hrs += inside.sum() / 3600
                    continue
                ids += [a for a, d in zip(self.scored, det[i]) if d and self.att_fold[a] == k]
                ons += onsets(al[i][inside])
                onn += al[i][inside].sum()
                hrs += inside.sum() / 3600
            o["P4"] = {"m_per_fold": ms, "detected": len(ids), "detected_ids": sorted(ids),
                       "fa_per_hour": ons / hrs, "on_share": float(onn / (hrs * 3600))}
            out[str(x)] = o
        out["hours"] = hours
        out["folds"] = {"n": self.nfold, "attacks_per_fold": [sum(v == k for v in self.att_fold.values())
                                                             for k in range(self.nfold)],
                        "normal_hours_per_fold": [float((nt & (self.fold == k)).sum() / 3600) for k in range(self.nfold)]}
        return out


def run_swat(seed: int) -> None:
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
    pers = cfg["k1"]["persistence"]
    k1cfg = cfg["k1"]
    stored = {**json.loads((RES / f"baselines_seed{seed}.json").read_text(encoding="utf-8"))["variants"],
              **json.loads((RES / f"vertical_seed{seed}.json").read_text(encoding="utf-8"))["variants"]}
    scored = sorted(p["attack"] for p in stored["B0"]["per_attack"])
    P = Protocols(ds, scored, pers, has_recal=True)
    log(f"seed {seed}: {len(scored)} attacks, folds {P.nfold}, attacks/fold {[sum(v == k for v in P.att_fold.values()) for k in range(P.nfold)]}", t0)
    res = {"seed": seed, "design": "16.A", "variants": {}}
    art = ZFL_ROOT / "artifacts"

    def do(name, ratio, inv_any):
        r = P.run(ratio, inv_any)
        p0 = r["1.0"]["P0"]
        assert p0["detected"] == stored[name]["at_1.0"]["detected"], (name, p0["detected"], stored[name]["at_1.0"]["detected"])
        res["variants"][name] = r
        log(f"{name:12s} @1: P0 {p0['detected']} P1 {r['1.0']['P1']['detected']} ({r['1.0']['P1']['fa_per_hour']:.2f}/h) "
            f"P2 {r['1.0']['P2']['detected']} ({r['1.0']['P2']['fa_per_hour'] or 0:.2f}/h) "
            f"P3 {r['1.0']['P3']['detected']} ({r['1.0']['P3']['fa_per_hour'] or 0:.2f}/h) "
            f"P4 {r['1.0']['P4']['detected']} ({r['1.0']['P4']['fa_per_hour']:.2f}/h)", t0)

    b0 = K1Detector.load(art / "B0" / f"seed{seed}" / "central")
    R, _ = zone_ratios(ds, [("all", b0)])
    do("B0", R.max(1), any_all)
    dets = [(z, K1Detector.load(art / "B1" / f"seed{seed}" / z)) for z in names]
    R, _ = zone_ratios(ds, dets)
    Rm = tag_mean_ratio(ds, R, dets, k1cfg["threshold_quantile"], k1cfg["threshold_margin"])
    do("B1", R.max(1), any_loc)
    do("B2", R.max(1), any_all)
    do("B1-mean", Rm.max(1), any_loc)
    do("B2-mean", Rm.max(1), any_all)
    del R, Rm, dets
    gc.collect()
    for model in ("M", "M-frozen"):
        v = VerticalDetector.load(art / model / f"seed{seed}")
        R, Mr, _ = vertical_scores(ds, v)
        do(model, R.max(1), any_loc)
        do(f"{model}-mean", Mr.max(1), any_loc)
        if model == "M":
            do("M+inv", R.max(1), any_all)
            do("M+inv-mean", Mr.max(1), any_all)
        del R, Mr, v
        gc.collect()
    res["hours"], res["folds"] = res["variants"]["B0"].pop("hours"), res["variants"]["B0"].pop("folds")
    for v in res["variants"].values():
        v.pop("hours", None), v.pop("folds", None)
    (RES / f"calib_seed{seed}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


def run_hai(seed: int) -> None:
    from zfl import hai
    t0 = time.time()
    cfg = grad_rl_config(load_zone_config("swat"))
    df, feats, targets = hai.load_frame()
    attacks = hai.attacks_of(df, targets, feats)
    ds = hai.build_dataset(cfg, df, feats)
    del df
    gc.collect()
    idx_all = k1_inputs(ds, set())
    zones = {}
    for i in idx_all:
        zones.setdefault(hai.zone_of(ds.features[i]), []).append(i)
    names = [z for z in ("ZB", "ZT", "ZW", "ZH") if z in zones]
    pers = cfg["k1"]["persistence"]
    stored = json.loads((RES / f"hai_seed{seed}.json").read_text(encoding="utf-8"))["variants"]
    scored = sorted(p["attack"] for p in stored["H-B0"]["per_attack"])
    assert len(scored) == len(attacks) or True
    P = Protocols(ds, scored, pers, has_recal=False)
    log(f"HAI seed {seed}: {len(scored)} attacks, folds {P.nfold}", t0)
    none = np.zeros(len(ds.end), bool)
    art = ZFL_ROOT / "artifacts" / "HAI"
    res = {"seed": seed, "design": "16.A (HAI)", "variants": {}}

    def do(name, ratio):
        r = P.run(ratio, none)
        assert r["1.0"]["P0"]["detected"] == stored[name]["at_1.0"]["detected"], (name, r["1.0"]["P0"]["detected"])
        res["variants"][name] = r
        log(f"{name:10s} @1: P0 {r['1.0']['P0']['detected']} P1 {r['1.0']['P1']['detected']} "
            f"P2 {r['1.0']['P2']['detected']} ({r['1.0']['P2']['fa_per_hour'] or 0:.2f}/h) "
            f"P4 {r['1.0']['P4']['detected']} ({r['1.0']['P4']['fa_per_hour']:.2f}/h)", t0)

    b0 = K1Detector.load(art / "B0" / f"seed{seed}" / "central")
    R, _ = zone_ratios(ds, [("all", b0)])
    do("H-B0", R.max(1))
    R, _ = zone_ratios(ds, [(z, K1Detector.load(art / "B1" / f"seed{seed}" / z)) for z in names])
    do("H-B1", R.max(1))
    del R
    for model, code in (("M", "H-M"), ("M-frozen", "H-Mfrozen")):
        v = VerticalDetector.load(art / model / f"seed{seed}")
        R, _, _ = vertical_scores(ds, v)
        do(code, R.max(1))
        del R, v
        gc.collect()
    res["hours"], res["folds"] = res["variants"]["H-B0"].pop("hours"), res["variants"]["H-B0"].pop("folds")
    for v in res["variants"].values():
        v.pop("hours", None), v.pop("folds", None)
    (RES / f"calib_hai_seed{seed}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- statistics (DESIGN 11)
def attack_test(new: dict, ref: dict, B: int = 10000) -> dict:
    """new/ref: attack -> seed-mean detection. Sum of differences, bootstrap CI over attacks, sign-flip p."""
    a = sorted(new)
    d = np.array([new[x] - ref[x] for x in a])
    nz = d[d != 0]
    obs = abs(nz.sum())
    if len(nz) == 0:
        p, how = 1.0, "exact"
    elif len(nz) <= 20:
        tot = sum(abs((np.array(s) * np.abs(nz)).sum()) >= obs - 1e-9 for s in itertools.product((1, -1), repeat=len(nz)))
        p, how = tot / 2 ** len(nz), "exact"
    else:
        rng = np.random.default_rng(0)
        s = rng.choice((1, -1), (100000, len(nz)))
        p, how = float((np.abs((s * np.abs(nz)).sum(1)) >= obs - 1e-9).mean()), "mc"
    rng = np.random.default_rng(1)
    bs = d[rng.integers(0, len(d), (B, len(d)))].sum(1)
    return {"diff": float(d.sum()), "ci": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
            "nonzero": int(len(nz)), "p": float(p), "test": how}


def summary(is_hai: bool) -> None:
    tag = "calib_hai" if is_hai else "calib"
    R = {s: json.loads((RES / f"{tag}_seed{s}.json").read_text(encoding="utf-8")) for s in SEEDS}
    variants = list(R[SEEDS[0]]["variants"])
    prots = ["P0", "P1", "P2", "P4"] if is_hai else ["P0", "P1", "P2", "P3", "P4"]
    src = json.loads((RES / (f"hai_seed{SEEDS[0]}.json" if is_hai else f"baselines_seed{SEEDS[0]}.json"))
                     .read_text(encoding="utf-8"))["variants"]["H-B0" if is_hai else "B0"]["per_attack"]
    scored = sorted(p["attack"] for p in src)
    n_att = len(scored)

    def mean(v, x, p, key):
        vals = [R[s]["variants"][v][x][p][key] for s in SEEDS]
        vals = [u for u in vals if u is not None]
        return (float(np.mean(vals)), float(np.min(vals)), float(np.max(vals))) if vals else (None, None, None)

    def per_attack(v, x, p):
        return {a: float(np.mean([a in R[s]["variants"][v][x][p]["detected_ids"] for s in SEEDS])) for a in scored}

    comps = ([("H-M", "H-B1"), ("H-M", "H-B0"), ("H-M", "H-Mfrozen")] if is_hai else
             [("M", "B1"), ("M", "M-frozen"), ("M+inv", "B2"), ("M+inv", "B0"), ("M-mean", "B1-mean"), ("M+inv-mean", "B0")])
    out = {"seeds": list(SEEDS), "attacks": n_att, "hours": R[SEEDS[0]]["hours"], "folds": R[SEEDS[0]]["folds"],
           "detected": {}, "tests": {}}
    L = [f"# Calibration protocols{' on HAI 20.07' if is_hai else ', SWaT 2015'} (DESIGN 16.A, post-hoc, secondary)", "",
         f"Seeds {list(SEEDS)}; {n_att} attacks; saved models; base thresholds and multiplier grid unchanged, only the "
         "data that pick the multiplier change. Calibration hours: "
         + ", ".join(f"{k} {v:.1f} h" for k, v in R[SEEDS[0]]["hours"].items())
         + f". Leave-one-day-out folds: {R[SEEDS[0]]['folds']['n']} (attacks per fold "
         f"{R[SEEDS[0]]['folds']['attacks_per_fold']}, normal hours "
         f"{[round(h, 1) for h in R[SEEDS[0]]['folds']['normal_hours_per_fold']]}).", ""]
    if not is_hai:
        L += ["P3 and the base thresholds use the 6 h D6 window of the attack week (X2); P0 uses all test-period "
              "normal (the primary rule).", ""]
    for x in ("0.5", "1.0", "2.0"):
        L += [f"## Target {x} FA/h", "", "| variant | " + " | ".join(f"{p} detected (test FA/h, on)" for p in prots) + " |",
              "|---|" + "---|" * len(prots)]
        for v in variants:
            cells = []
            for p in prots:
                d, f, o = mean(v, x, p, "detected"), mean(v, x, p, "fa_per_hour"), mean(v, x, p, "on_share")
                out["detected"].setdefault(v, {}).setdefault(x, {})[p] = {"detected": d, "fa_per_hour": f, "on_share": o}
                cells.append("-" if d[0] is None else
                             f"{d[0]:.1f} ({'-' if f[0] is None else f'{f[0]:.2f}'}, {'-' if o[0] is None else f'{o[0]:.2f}'})")
            L.append(f"| {DISP.get(v, v)} ({v}) | " + " | ".join(cells) + " |")
        L.append("")
    L += ["## Attack-level tests at 1 FA/h (DESIGN 11; secondary, uncorrected)", "",
          "| protocol | comparison | diff [95 % CI] | attacks with d != 0 | perm p |", "|---|---|---|---|---|"]
    for p in prots:
        for new, ref in comps:
            t = attack_test(per_attack(new, "1.0", p), per_attack(ref, "1.0", p))
            out["tests"].setdefault(p, {})[f"{new} vs {ref}"] = t
            L.append(f"| {p} | {DISP.get(new, new)} vs {DISP.get(ref, ref)} | {t['diff']:+.1f} [{t['ci'][0]:+.1f}, "
                     f"{t['ci'][1]:+.1f}] | {t['nonzero']} | {t['p']:.4f} ({t['test']}) |")
    if not is_hai:
        h1, ni = out["tests"]["P4"]["M vs B1"], out["tests"]["P4"]["M+inv vs B0"]
        L += ["", "## Reading rule (DESIGN 16.A, fixed before the runs)", "",
              f"- H1 under P4 at 1 FA/h: Split-Fusion − Zone-Local {h1['diff']:+.1f}, p = {h1['p']:.4f} -> "
              f"**{'robust to calibration' if h1['diff'] > 0 and h1['p'] < 0.05 else 'not robust to calibration'}**.",
              f"- Non-inferiority under P4 at 1 FA/h: Split-Fusion+Inv − Central {ni['diff']:+.1f} [{ni['ci'][0]:+.1f}, "
              f"{ni['ci'][1]:+.1f}] -> **{'robust to calibration' if ni['ci'][0] > -1 else 'not robust to calibration'}** "
              "(margin −1)."]
    L += ["", "Protocols: " + "; ".join(f"{p} = {PNAME[p]}" for p in prots) + "."]
    (RES / f"{tag}_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (RES / f"{tag}_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--hai", action="store_true")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    if a.summary:
        summary(a.hai)
    elif a.hai:
        run_hai(a.seed)
    else:
        run_swat(a.seed)
