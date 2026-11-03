"""Phase 6b: zone models on the A12 and CISS 2019 attack campaigns, local vs FedAvg (DESIGN.md D11, section 6).

Each campaign is a site with little normal data (normal rule of zfl/extra.py). Per site and fold:
  local   zone LSTM-AEs trained on the site's own normal (85 % train / 15 % val, chronological)
  fed     FedAvg of the site with A10 and A11 (zfl/horizontal.py, Phase 6 settings)
both with the site's own scaler, invariants (B2 rule) fitted on the site's train normal, threshold
calibrated on its val normal (D5), no maintenance (no recalibration window at these sites).
Scored at the site's own default threshold (D11): attack detected if a persistent K1 alarm or an
invariant flag falls inside its window; false alarms per hour on the fold's test normal.
  A12   train/val = normal rows (2.5 h); the last 15 % of them is held out as test normal
  CISS  2 folds by days: train/val on the normal rows of 27+28 Aug, test on 29+30 Aug, and back
Attacks flagged not visible (labels/extra_attacks.csv) are reported, not scored as misses.

Results: ZFL/results/extra_eval_seed<s>.json

Usage:  python scripts/14_extra_eval.py --seed 42
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config  # noqa: E402

from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k1_detector import K1Detector, persistent_alarms  # noqa: E402

from zfl.extra import load_campaign, normal_mask  # noqa: E402
from zfl.horizontal import site_scaler, train_federated  # noqa: E402
from zfl.sites import load_site  # noqa: E402

FL = {"max_rounds": 25, "local_epochs": 1, "patience": 4, "grad_clip": 1.5}
VAL_FRAC = 0.15


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def windows(Xs, ends, T):
    return Xs[ends[:, None] + np.arange(-T + 1, 1)[None, :]]


def fit_invariants(inv: InvariantSet, X_train, X_val) -> None:
    """InvariantSet.fit per invariant; one that cannot be fitted (e.g. its actuator never runs in this
    site's normal data) stays disabled."""
    full = inv.inv
    for d in full:
        inv.inv = [d]
        try:
            inv.fit(X_train, X_val)
        except (IndexError, ValueError):
            inv.enabled[d["id"]] = False
    inv.inv = full


def main(seed: int) -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    # feature order and zone inputs as in Phases 2-6, read from saved artifacts (the 2015 dataset
    # itself is not needed here and does not fit next to the campaigns in memory)
    T, stride, sc_cfg, pers = int(cfg["window"]["length"]), int(cfg["window"]["train_stride"]), cfg["scaler"],         cfg["k1"]["persistence"]
    feats = json.loads((ZFL_ROOT / "artifacts" / "L3" / "seed42" / "features.json").read_text())
    zones = {z: json.loads((ZFL_ROOT / "artifacts" / "B1" / "seed42" / z / "k1_meta.json").read_text())["feature_idx"]
             for z in zcfg["zones"]}
    zk1 = {**cfg["k1"], **zcfg["zone_k1"], "seed": seed}
    inv_path = cfg.resolve(cfg["invariants"])
    lab = pd.read_csv(ZFL_ROOT.parent / "labels" / "extra_attacks.csv")

    others = []
    for name in ("A10", "A11"):
        s = load_site(name, feats)
        sc = site_scaler(s.X[s.split == "train"], sc_cfg)
        Xs = sc.transform(s.X)
        others.append((name, windows(Xs, s.ends(T, "train")[::stride], T), windows(Xs, s.ends(T, "val")[::stride], T)))

    out_path = ZFL_ROOT / "results" / f"extra_eval_seed{seed}.json"
    res = {"seed": seed, "fl": FL, "runs": {}}
    for camp in ("A12", "CISS"):
        c = load_campaign(camp, feats)
        nm = normal_mask(c)
        gap = np.r_[True, np.diff(c.t).astype("timedelta64[s]").astype(int) > 5] | np.r_[True, c.day[1:] != c.day[:-1]]
        block = np.cumsum(gap)
        e_all = np.arange(T - 1, len(c.X))
        e_all = e_all[block[e_all] == block[e_all - T + 1]]
        if camp == "A12":
            nrm = e_all[nm[e_all]]
            folds = {"A12": (nrm[: int(len(nrm) * (1 - VAL_FRAC))], e_all)}
            test_normal = {"A12": nrm[int(len(nrm) * (1 - VAL_FRAC)):]}
        else:
            d = c.day[e_all]
            folds = {"CISS_f1": (e_all[np.isin(d, [0, 1]) & nm[e_all]], e_all[np.isin(d, [2, 3])]),
                     "CISS_f2": (e_all[np.isin(d, [2, 3]) & nm[e_all]], e_all[np.isin(d, [0, 1])])}
            test_normal = {k: v[1][nm[v[1]]] for k, v in folds.items()}
        L = lab[lab["campaign"] == camp].set_index("id")
        for fold, (fit_e, test_e) in folds.items():
            cut = int(len(fit_e) * (1 - VAL_FRAC))
            tr, va = fit_e[:cut], fit_e[cut:]
            sc = site_scaler(c.X[tr], sc_cfg)
            Xs = sc.transform(c.X)
            inv = InvariantSet(inv_path, feats)
            fit_invariants(inv, c.X[tr], c.X[va])
            inv_any = inv.evaluate(c.X).any(1)
            trw, vaw = windows(Xs, tr[::stride], T), windows(Xs, va[::stride], T)
            calw = windows(Xs, va, T)
            ev = np.unique(np.concatenate([test_e, test_normal[fold]])) if camp == "A12" else test_e
            evw = windows(Xs, ev, T)
            for var in ("local", "fed"):
                ratio = np.zeros(len(ev))
                info = {}
                for z, idx in zones.items():
                    torch.manual_seed(seed)
                    k1 = K1Detector(len(feats), dict(zk1), idx)
                    if var == "local":
                        k1.fit(trw, vaw, verbose=False)
                        info[z] = {"epochs": len(k1.history["val"])}
                    else:
                        cl = [(camp, trw[..., idx], vaw[..., idx])] + [(n, a[..., idx], b[..., idx]) for n, a, b in others]
                        info[z] = {"rounds": len(train_federated(k1, cl, FL, seed)[0])}
                    k1.calibrate(calw)
                    ratio = np.maximum(ratio, k1.score(evw)[0] / k1.threshold)
                k1_al = persistent_alarms(ratio > 1.0, block[ev], pers["k"], pers["n"])
                alarm = k1_al | inv_any[ev]
                tn = np.isin(ev, test_normal[fold])
                hours = tn.sum() / 3600
                fa = int(np.sum(np.diff(np.r_[0, alarm[tn].astype(int)]) == 1))
                per = []
                for a in c.attacks:
                    m = (c.t[ev] >= np.datetime64(a["start"])) & (c.t[ev] <= np.datetime64(a["end"]))
                    if not m.any():
                        continue
                    per.append({"id": a["id"], "visible": bool(L.loc[a["id"], "visible"]),
                                "detected": bool(alarm[m].any()), "k1_detected": bool(k1_al[m].any()),
                                "inv_detected": bool(inv_any[ev][m].any()), "max_ratio": float(ratio[m].max())})
                vis = [p for p in per if p["visible"]]
                r = {"attacks": len(per), "visible": len(vis), "detected_visible": int(sum(p["detected"] for p in vis)),
                     "detected_not_visible": int(sum(p["detected"] for p in per if not p["visible"])),
                     "test_normal_hours": round(float(hours), 2), "false_alarms": fa,
                     "fa_per_hour": fa / hours if hours else None, "window_fpr": float(alarm[tn].mean()) if tn.any() else None,
                     "per_attack": per, "train_info": info, "invariants_enabled": int(sum(inv.enabled.values())), "train_windows": len(tr), "val_windows": len(va)}
                res["runs"][f"{var}-{fold}"] = r
                out_path.write_text(json.dumps(res, indent=1, default=str))
                log(f"{var}-{fold}: visible detected {r['detected_visible']}/{r['visible']} "
                    f"(not visible {r['detected_not_visible']}/{len(per) - len(vis)}), FA/h "
                    f"{r['fa_per_hour'] if r['fa_per_hour'] is None else round(r['fa_per_hour'], 2)} "
                    f"on {r['test_normal_hours']} h", t0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    main(ap.parse_args().seed)
