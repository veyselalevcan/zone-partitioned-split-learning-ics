"""HAI 20.07: zone outage, embedding inversion and eTaPR of the saved models (DESIGN.md 15.A5, 15.A6).

Saved models of scripts/30_hai.py, no retraining, no tuning, descriptive only (no H3/H4/H5 on HAI).
  outage    each zone of H-M offline: its embedding is the learned missing token, its s_z, c_z columns
            are removed, thresholds recalibrated on validation normal (HAI has no recalibration window);
            detection at 1 FA/h vs the full H-M. "Evidence only in z" as in scripts/08_resilience.py.
  inversion MLP (64, 64) from h_z to zone z's scaled tags at the last step, trained on 100 % / 10 % of the
            train-normal windows (stride 5), scored on every 10th test-period window; R^2 per zone; k = 0.
  etapr     eTaPR (theta_p 0.5, theta_r 0.1, delta 0, as scripts/26_etapr.py) of H-B0, H-B1, H-M, H-Mfrozen
            at the stored 0.5 / 1 / 2 FA/h multipliers of results/hai_seed<s>.json.

Usage:  python scripts/33_hai_extra.py --seed 42     # -> results/hai_extra_seed42.json
        python scripts/33_hai_extra.py --summary     # -> results/hai_extra_summary.{md,json}
"""

from __future__ import annotations

import argparse
import gc
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.metrics import r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config  # noqa: E402

from zfl import hai  # noqa: E402
from gradrl.k1_detector import K1Detector, persistent_alarms  # noqa: E402
from zfl.baselines import evaluate, k1_inputs, zone_ratios  # noqa: E402
from zfl.vertical import VerticalDetector, vertical_scores  # noqa: E402

_spec = importlib.util.spec_from_file_location("etapr26", Path(__file__).with_name("26_etapr.py"))
_et = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_et)
etapr, runs = _et.etapr, _et.runs

SEEDS = (42, 43, 44, 45, 46)
RULES = ("at", "mono")          # primary rule and monotone-branch rule (DESIGN 8.2, 15.D)
POINTS = tuple(f"{r}_{x}" for r in RULES for x in ("0.5", "1.0", "2.0"))
RES = ZFL_ROOT / "results"
DISP = {"H-B0": "Central", "H-B1": "Zone-Local", "H-M": "Split-Fusion", "H-Mfrozen": "Frozen-Fusion"}
ZDISP = {"ZB": "boiler (P1)", "ZT": "turbine (P2)", "ZW": "water treatment (P3)", "ZH": "HIL simulator (P4)"}


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def run(seed: int) -> None:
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
    Z = len(names)
    zone_of_f = {f: hai.zone_of(f) for f in ds.features}
    pers = cfg["k1"]["persistence"]
    noflags = np.zeros((len(ds.end), 0), bool)
    art = ZFL_ROOT / "artifacts" / "HAI"
    stored = json.loads((RES / f"hai_seed{seed}.json").read_text(encoding="utf-8"))["variants"]
    out = {"seed": seed, "design": "15.A5-A6", "zones": names}
    out_path = RES / f"hai_extra_seed{seed}.json"

    def ev(R, top):
        return evaluate(ds, R, top, names + names, noflags, zone_of_f, {}, attacks, pers)

    def at_m(res, m):
        return set(next(c for c in res["curve"] if abs(c["m"] - m) < 1e-9)["detected_ids"])

    # ---------------------------------------------------------------- outage (D8 on HAI)
    mdir = art / "M" / f"seed{seed}"
    v0 = VerticalDetector.load(mdir)
    R0, _, top0 = vertical_scores(ds, v0)
    full = ev(R0, top0)
    m1 = {r: full[f"{r}_1.0"]["m"] for r in RULES}
    full1 = {r: set(full[f"{r}_1.0"]["detected_ids"]) for r in RULES}
    for r in RULES:
        assert len(full1[r]) == stored["H-M"][f"{r}_1.0"]["detected"], (r, len(full1[r]))
    out["full"] = {r: {"m_1fa": m1[r], "detected_1fa": sorted(full1[r]), "on_share": full[f"{r}_1.0"]["on_share"]}
                   for r in RULES}
    log("full H-M: " + ", ".join(f"{r} {len(full1[r])} at 1 FA/h (m {m1[r]:.3f})" for r in RULES), t0)
    cal = np.flatnonzero(ds.mask("val", normal=True))
    res = {r: {} for r in RULES}
    for zi, z in enumerate(names):
        Rr = R0.copy()
        Rr[:, [zi, Z + zi]] = 0.0
        er = ev(Rr, top0)
        del Rr
        v = VerticalDetector.load(mdir)
        v.absent = (zi,)
        v.calibrate(ds.windows(cal))
        Rz, _, topz = vertical_scores(ds, v)
        Rz[:, [zi, Z + zi]] = 0.0
        dg = ev(Rz, topz)
        del Rz, v
        for r in RULES:
            only = full1[r] - at_m(er, m1[r])
            d1 = set(dg[f"{r}_1.0"]["detected_ids"])
            lost, gained = full1[r] - d1, d1 - full1[r]
            hit = [a for a in sorted(lost) if z in targets[a]]
            res[r][z] = {"detected_1fa": len(d1), "m_1fa": dg[f"{r}_1.0"]["m"], "on_share": dg[f"{r}_1.0"]["on_share"],
                         "lost": sorted(lost), "gained": sorted(gained), "lost_targeting_zone": hit,
                         "evidence_only_in_zone": sorted(only), "lost_not_explained": sorted(lost - only),
                         "detected_0.5": dg[f"{r}_0.5"]["detected"], "detected_2.0": dg[f"{r}_2.0"]["detected"]}
            log(f"outage {z} [{r}]: {len(d1)} at 1 FA/h, lost {sorted(lost)} (target {hit}), gained {sorted(gained)}, "
                f"only-in-zone {sorted(only)}", t0)
        gc.collect()
    out["outage"] = res
    out_path.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")

    # ---------------------------------------------------------------- inversion (D10, k = 0)
    stride = int(cfg["window"]["train_stride"])
    trn = np.flatnonzero(ds.mask("train", normal=True))[::stride]
    te = np.flatnonzero(ds.split == "test")[::10]

    def emb(idx):
        parts = [v0.embeddings(w) for _, w in ds.chunks(idx)]
        return [np.concatenate([p[z] for p in parts]) for z in range(Z)]
    Htr, Hte = emb(trn), emb(te)
    rng = np.random.default_rng(seed)
    sub = rng.choice(len(trn), len(trn) // 10, replace=False)
    inv = {"train_windows": int(len(trn)), "eval_windows": int(len(te)), "r2": {}}
    for zi, z in enumerate(names):
        ytr, yte = ds.Xs[ds.end[trn]][:, zones[z]], ds.Xs[ds.end[te]][:, zones[z]]
        inv["r2"][z] = {}
        for frac, sel in (("100%", np.arange(len(trn))), ("10%", sub)):
            mlp = make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 64), early_stopping=True,
                                                               max_iter=200, random_state=seed))
            mlp.fit(Htr[zi][sel], ytr[sel])
            r = r2_score(yte, mlp.predict(Hte[zi]), multioutput="raw_values")
            inv["r2"][z][frac] = {"mean": float(np.clip(r, 0, None).mean()), "mean_unclipped": float(r.mean()),
                                  "per_tag": dict(zip([ds.features[i] for i in zones[z]], map(float, r)))}
        log(f"inversion {z}: R2 100% {inv['r2'][z]['100%']['mean']:.3f}, 10% {inv['r2'][z]['10%']['mean']:.3f}", t0)
    out["inversion"] = inv
    del Htr, Hte
    out_path.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")

    # ---------------------------------------------------------------- eTaPR (13.1 on HAI)
    scored = sorted(a["id"] for a in attacks if (ds.attack == a["id"]).any())
    seq = ds.split == "test"                     # test-period normal (grace excluded) and all attack windows
    pos, ep, att = ds.end[seq], ds.episode[seq], ds.attack[seq]
    brk = np.r_[True, (np.diff(pos) != 1) | (ep[1:] != ep[:-1])]
    A = np.concatenate([runs(att == a, pos, brk) for a in scored])
    A = A[np.argsort(A[:, 0])]
    et = {"theta_p": _et.THETA_P, "theta_r": _et.THETA_R, "delta": _et.DELTA, "n_anomaly_ranges": int(len(A)),
          "variants": {}}

    def score(name, ratio):
        et["variants"][name] = {}
        for pt in POINTS:
            m = stored[name][pt]["m"]
            if m is None:
                et["variants"][name][pt] = None
                continue
            alarm = persistent_alarms(ratio > m, ds.episode, pers["k"], pers["n"])
            check = sum(bool(alarm[ds.attack == a].any()) for a in scored)
            assert check == stored[name][pt]["detected"], (name, pt, check, stored[name][pt]["detected"])
            et["variants"][name][pt] = {"m": m, "detected_stored": check, **etapr(A, runs(alarm[seq], pos, brk))}
        for pt in ("at_1.0", "mono_1.0"):
            r1 = et["variants"][name][pt]
            if r1:
                log(f"eTaPR {name} {pt}: eTaR {r1['eTaR']:.3f} eTaP {r1['eTaP']:.3f} eTaF1 {r1['eTaF1']:.3f}", t0)

    score("H-M", R0.max(1))
    del R0
    for model, code in (("M-frozen", "H-Mfrozen"),):
        R, _, _ = vertical_scores(ds, VerticalDetector.load(art / model / f"seed{seed}"))
        score(code, R.max(1))
        del R
    R, _ = zone_ratios(ds, [("all", K1Detector.load(art / "B0" / f"seed{seed}" / "central"))])
    score("H-B0", R.max(1))
    R, _ = zone_ratios(ds, [(z, K1Detector.load(art / "B1" / f"seed{seed}" / z)) for z in names])
    score("H-B1", R.max(1))
    out["etapr"] = et
    out_path.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    log(f"saved {out_path.name}", t0)


def summary() -> None:
    D = {s: json.loads((RES / f"hai_extra_seed{s}.json").read_text(encoding="utf-8")) for s in SEEDS}
    names = D[SEEDS[0]]["zones"]
    js = {"outage": {}, "inversion": {}, "etapr": {}, "etapr_paired": {}}
    L = ["# HAI 20.07: zone outage, inversion and eTaPR (DESIGN 15.A5-A6 and 15.D, post-hoc, descriptive)", "",
         f"Seeds {list(SEEDS)}; saved models; 38 attacks; no H3/H4/H5 criterion on HAI. Rules: at = primary "
         "(most sensitive multiplier with <= x FA/h), mono = monotone branch (DESIGN 8.2, 15.D).", ""]
    for rule in RULES:
        full = [len(D[s]["full"][rule]["detected_1fa"]) for s in SEEDS]
        fon = [D[s]["full"][rule]["on_share"] for s in SEEDS]
        L += [f"## Zone outage, {rule} rule (Split-Fusion, thresholds recalibrated on validation normal; full model "
              f"{np.mean(full):.1f} at 1 FA/h, on_share {np.mean(fon):.3f})", "",
              "| zone offline | detected @0.5 / 1 / 2 FA/h | on_share @1 | lost @1 (mean) | lost attacks (union) "
              "| lost that target the zone | evidence only in zone (mean) | gained @1 (mean) |",
              "|---|---|---|---|---|---|---|---|"]
        for z in names:
            o = [D[s]["outage"][rule][z] for s in SEEDS]
            g = {k: float(np.mean([x[k] for x in o])) for k in ("detected_0.5", "detected_1fa", "detected_2.0")}
            on = float(np.mean([x["on_share"] for x in o]))
            lost = [len(x["lost"]) for x in o]
            union = sorted(set().union(*[x["lost"] for x in o]))
            tz = sorted(set().union(*[x["lost_targeting_zone"] for x in o]))
            only = float(np.mean([len(x["evidence_only_in_zone"]) for x in o]))
            gain = float(np.mean([len(x["gained"]) for x in o]))
            js["outage"].setdefault(rule, {})[z] = {**g, "on_share": on, "lost_mean": float(np.mean(lost)),
                                                    "lost_max": int(max(lost)), "lost_union": union,
                                                    "lost_targeting_zone_union": tz, "only_in_zone_mean": only,
                                                    "gained_mean": gain}
            L.append(f"| {z} {ZDISP[z]} | {g['detected_0.5']:.1f} / {g['detected_1fa']:.1f} / {g['detected_2.0']:.1f} "
                     f"| {on:.3f} | {np.mean(lost):.1f} (max {max(lost)}) | {', '.join(map(str, union)) or '-'} "
                     f"| {', '.join(map(str, tz)) or '-'} | {only:.1f} | {gain:.1f} |")
        L.append("")
    L += ["## Embedding inversion (Split-Fusion, MLP attacker on h_z, R^2 on test-period windows, k = 0)", "",
          "Zone mean of per-tag R^2 clipped at 0 (15.D); unclipped mean in brackets.", "",
          "| zone | tags | R^2 100 % train (mean, min-max) | R^2 10 % train (mean) |", "|---|---|---|---|"]
    for z in names:
        r = [D[s]["inversion"]["r2"][z]["100%"]["mean"] for s in SEEDS]
        ru = [D[s]["inversion"]["r2"][z]["100%"]["mean_unclipped"] for s in SEEDS]
        r10 = [D[s]["inversion"]["r2"][z]["10%"]["mean"] for s in SEEDS]
        nt = len(D[SEEDS[0]]["inversion"]["r2"][z]["100%"]["per_tag"])
        js["inversion"][z] = {"r2_100": float(np.mean(r)), "r2_100_min": min(r), "r2_100_max": max(r),
                              "r2_100_unclipped": float(np.mean(ru)), "r2_10": float(np.mean(r10)), "tags": nt}
        L.append(f"| {z} {ZDISP[z]} | {nt} | {np.mean(r):.3f} ({min(r):.3f}-{max(r):.3f}) [{np.mean(ru):.3g}] "
                 f"| {np.mean(r10):.3f} |")
    L += ["", "## eTaPR (theta_p 0.5, theta_r 0.1, delta 0; stored operating points)", ""]
    pairs = (("H-M", "H-B1"), ("H-M", "H-B0"), ("H-M", "H-Mfrozen"))
    for pt in POINTS:
        rule, x = pt.split("_")
        L += [f"### {x} FA/h, {rule} rule", "", "| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | predictions |",
              "|---|---|---|---|---|---|---|"]
        for v in DISP:
            rows = [D[s]["etapr"]["variants"][v][pt] for s in SEEDS if D[s]["etapr"]["variants"][v][pt]]
            if not rows:
                continue
            g ={k: float(np.mean([r[k] for r in rows])) for k in ("eTaR", "eTaP", "eTaF1", "nP")}
            f1 = [r["eTaF1"] for r in rows]
            js["etapr"].setdefault(pt, {})[v] = g | {"eTaF1_min": min(f1), "eTaF1_max": max(f1), "n_seeds": len(rows)}
            L.append(f"| {DISP[v]} | {v} | {g['eTaR']:.3f} | {g['eTaP']:.3f} | {g['eTaF1']:.3f} "
                     f"| {min(f1):.3f}-{max(f1):.3f} | {g['nP']:.0f} |")
        L += ["", "| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |", "|---|---|---|---|"]
        for new, ref in pairs:
            dd = [D[s]["etapr"]["variants"][new][pt]["eTaF1"] - D[s]["etapr"]["variants"][ref][pt]["eTaF1"]
                  for s in SEEDS if D[s]["etapr"]["variants"][new][pt] and D[s]["etapr"]["variants"][ref][pt]]
            js["etapr_paired"].setdefault(pt, {})[f"{new} vs {ref}"] = {"diffs": dd, "mean": float(np.mean(dd)),
                                                                       "n_pos": int(sum(x > 0 for x in dd))}
            L.append(f"| {DISP[new]} vs {DISP[ref]} | {', '.join(f'{x:+.3f}' for x in dd)} | {np.mean(dd):+.3f} "
                     f"| {sum(x > 0 for x in dd)}/{len(dd)} |")
        L.append("")
    (RES / "hai_extra_summary.json").write_text(json.dumps(js, indent=1), encoding="utf-8")
    (RES / "hai_extra_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    summary() if a.summary else run(a.seed)
